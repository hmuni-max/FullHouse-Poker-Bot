"""External-sampling CFR+ on public betting lines, with a compact legacy prior."""

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numba import njit

from abstraction.cards import K, actions
from cfr.core import choose, policy, update
from cfr.holdem import ROOT, ROWS, WIDTH, classify, key
from engine import INITIAL, STACK, State, draw, jit, payoff, step
from settings import C

H = C["history"]
START = (0, 0, 0, 0)
PRE = ROWS // (169 + 3 * K) * 169
POST = ROWS - PRE
SIZE = 2 * PRE + 30 * POST
PATH = ROOT / "history.npz"


@jit
def advance(s: State, h: tuple, x: int, child: State) -> tuple:
    """Preflop pot type, previous street aggressor, current raises and aggressor."""
    pre, last, n, actor = h
    if x > 0:
        actor = s[2] + 1
        n = min(2, n + 1)
    if child[3] != s[3]:
        if s[3] == 0:
            pre = actor + 2 * int(n >= 2)
        return pre, actor, 0, 0
    return pre, last, n, actor


@jit
def index(s: State, h: tuple, b: int) -> int:
    old = key(s, b)
    pre, last, n, _ = h
    if not s[3]:
        return old + PRE * int(n >= 2)
    return 2 * PRE + old - PRE + POST * ((pre * 3 + last) * 2 + int(n >= 2))


@jit
def from_line(s, a):
    r = s[3]
    if not r:
        return (0, 0, min(2, int(a[0, 0])), int(a[0, 1]))
    return (
        int(a[0, 1]) + 2 * int(a[0, 0] >= 2),
        int(a[r - 1, 1]),
        min(2, int(a[r, 0])),
        int(a[r, 1]),
    )


def expand(old: np.ndarray) -> np.ndarray:
    """Lift the old average into every subdivision, normalizing each row."""
    norm = old / np.maximum(1.0, old.sum(1, keepdims=True))
    return np.vstack([norm[:PRE]] * 2 + [norm[PRE:]] * 30)


@njit
def walk(s, h, d, t, reg, avg, it, centers, ids, fixed, reach):
    p, r = s[2], s[3]
    if r == 4:
        return payoff(s, d) * (1 - 2 * t)
    if ids[p, r] < 0:
        ids[p, r] = classify(d, p, r, centers)
    idx = index(s, h, ids[p, r])
    xs = actions(s)
    if p != t:
        w = policy(fixed[idx] if len(fixed) else reg[idx], xs)
        if not len(fixed):
            avg[idx] += it * w
        x = xs[choose(w)]
        child, _ = step(s, x, STACK)
        return walk(
            child,
            advance(s, h, x, child),
            d,
            t,
            reg,
            avg,
            it,
            centers,
            ids,
            fixed,
            reach,
        )
    w = policy(reg[idx], xs)
    if len(fixed):
        avg[idx] += it * reach * w
    v = np.zeros(WIDTH)
    for j in range(WIDTH):
        x = xs[j]
        if x != -2:
            child, _ = step(s, x, STACK)
            v[j] = walk(
                child,
                advance(s, h, x, child),
                d,
                t,
                reg,
                avg,
                it,
                centers,
                ids,
                fixed,
                reach * w[j],
            )
    return update(reg[idx], w, v, xs)


@njit
def block(seed, n, start, reg, centers, fixed):
    np.random.seed(seed)
    avg = np.zeros_like(reg)
    for i in range(n):
        for t in range(2):
            walk(
                INITIAL,
                START,
                draw(),
                t,
                reg,
                avg,
                i + start + 1,
                centers,
                np.full((2, 4), -1),
                fixed,
                1.0,
            )
    return reg, avg


def worker(args: tuple) -> tuple:
    return block(*args)


def train(resume: bool = False) -> None:
    centers = np.load(ROOT / "cards.npz")["centers"]
    prior = expand(np.load(ROOT / "blueprint.npz")["avg"])
    reg = H["warm_regret"] * prior
    raw = np.zeros_like(reg)
    start = 0
    if resume:
        with np.load(PATH) as f:
            reg, raw, start = f["reg"], f["raw"], int(f["epoch"])
    w, n = H["workers"], H["batch"]
    with ProcessPoolExecutor(w) as pool:
        for e in range(start, H["epochs"]):
            t = time.perf_counter()
            jobs = [
                (H["seed"] + e * w + j, n, e * n, reg, centers, np.empty((0, WIDTH)))
                for j in range(w)
            ]
            results = list(pool.map(worker, jobs))
            reg = np.mean([r for r, _ in results], axis=0)
            raw += sum(a for _, a in results)
            avg = raw + prior * H["prior_visits"] * ((e + 1) * n + 1) / 2
            tmp = PATH.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, avg=avg, raw=raw, reg=reg, epoch=e + 1)
            tmp.replace(PATH)
            print(
                (e + 1) * n * w,
                "iterations",
                np.count_nonzero(raw.sum(1)),
                "visited rows",
                round(time.perf_counter() - t, 1),
                "seconds",
                flush=True,
            )


if __name__ == "__main__":
    train("--resume" in sys.argv)
