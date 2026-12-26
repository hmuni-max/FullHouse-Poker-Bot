"""External sampling with synchronous independent blocks of regret updates."""

import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from numba import njit

from abstraction.cards import F, K, actions, bucket, feature, pre
from cfr.core import choose, policy, update
from engine import INITIAL, STACK, State, deal, draw, jit, limits, payoff, step
from settings import C

T = C["train"]
O = tuple(T["odds"])
P = tuple(T["pot"])
CAP = T["act_cap"]
WIDTH = len(F) + 3
ROWS = (169 + 3 * K) * 2 * (CAP + 1) * (len(O) + 2) * (len(P) + 1)
ROOT = Path(__file__).resolve().parents[1]


@jit
def key(s: State, b: int) -> int:
    cost, _ = limits(s)
    high = max(s[0], s[1])
    odds = cost / (2 * high)
    z = int(cost > 0)
    for v in O:
        z += int(odds > v)
    # Merge sizes through pot-odds and stack bins while retaining actual legality.
    size = 0
    for v in P:
        size += int(high > v)
    idx = b if not s[3] else 169 + (s[3] - 1) * K + b
    return (((idx * 2 + s[2]) * (CAP + 1) + min(CAP, s[4])) * (len(O) + 2) + z) * (
        len(P) + 1
    ) + size


@jit
def classify(d, p, r, centers):
    if not r:
        return pre(d[p * 2], d[p * 2 + 1])
    return bucket(feature(d, p, r), centers[r - 1])


@njit
def visit(s, d, t, reg, avg, it, centers, ids, fixed):
    p, r = s[2], s[3]
    if r == 4:
        return payoff(s, d) * (1 - 2 * t)
    if ids[p, r] < 0:
        ids[p, r] = classify(d, p, r, centers)
    idx = key(s, ids[p, r])
    xs = actions(s)
    if p != t:
        w = policy(fixed[idx] if len(fixed) else reg[idx], xs)
        avg[idx] += it * w
        return visit(step(s, xs[choose(w)], STACK)[0], d, t, reg, avg, it, centers, ids, fixed)
    w = policy(reg[idx], xs)
    v = np.zeros(WIDTH)
    for j in range(WIDTH):
        if xs[j] != -2:
            v[j] = visit(step(s, xs[j], STACK)[0], d, t, reg, avg, it, centers, ids, fixed)
    return update(reg[idx], w, v, xs)


@njit
def block(seed, n, start, reg, centers, fixed):
    np.random.seed(seed)
    avg = np.zeros_like(reg)
    for i in range(n):
        for t in range(2):
            visit(
                INITIAL,
                draw(),
                t,
                reg,
                avg,
                start + i + 1,
                centers,
                np.full((2, 4), -1),
                fixed,
            )
    return reg, avg


def worker(args: tuple) -> tuple:
    return block(*args)


@jit
def probe(n, seed, avg, br, centers):
    gains = np.zeros(n)
    for i in range(n):
        d = deal(seed + i)
        for seat in range(2):
            s = INITIAL
            ids = np.full((2, 4), -1)
            while s[3] < 4:
                p, r = s[2], s[3]
                if ids[p, r] < 0:
                    ids[p, r] = classify(d, p, r, centers)
                xs = actions(s)
                idx = key(s, ids[p, r])
                w = policy(br[idx] if p == seat else avg[idx], xs)
                s, _ = step(s, xs[choose(w)], STACK)
            gains[i] += payoff(s, d) * (1 - 2 * seat) / 2
    return gains


def train(resume: bool = False) -> None:
    centers = np.load(ROOT / "cards.npz")["centers"]
    reg = np.zeros((ROWS, WIDTH))
    avg = reg.copy()
    start = 0
    path = ROOT / "blueprint.npz"
    if resume:
        with np.load(path) as f:
            reg, avg, start = f["reg"], f["avg"], int(f["epoch"])
    n, w = T["batch"], T["workers"]
    with ProcessPoolExecutor(w) as pool:
        for e in range(start, T["epochs"]):
            now = time.perf_counter()
            tasks = [
                (C["seed"] + e * w + j, n, e * n, reg, centers, np.empty((0, WIDTH)))
                for j in range(w)
            ]
            results = list(pool.map(worker, tasks))
            reg = np.mean([x for x, y in results], axis=0)
            avg += sum(y for x, y in results)
            tmp = path.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, reg=reg, avg=avg, epoch=e + 1)
            tmp.replace(path)
            print(
                "iterations",
                (e + 1) * n * w,
                "rows",
                (avg.sum(1) > 0).sum(),
                "seconds",
                time.perf_counter() - now,
                flush=True,
            )


def evaluate(path: Path) -> None:
    from eval.match import report

    avg = np.load(path)["avg"]
    centers = np.load(ROOT / "cards.npz")["centers"]
    # This older diagnostic uses final responder regrets. The other output
    # averages the fixed strategy in the legacy traversal.
    br, _ = block(C["seed"] + 1000, T["response"], 0, np.zeros_like(avg), centers, avg)
    print(
        "response bb/100",
        report(probe(T["probe"], C["seed"] + 2000000, avg, br, centers)),
    )


if __name__ == "__main__":
    import sys

    if "--probe" not in sys.argv:
        train("--resume" in sys.argv)
    evaluate(ROOT / "blueprint.npz")
