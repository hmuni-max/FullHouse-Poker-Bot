"""Matched duplicate deals, frozen pilot model, paired ablation intervals."""

import csv
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from abstraction.cards import actions
from bots.base import baseline
from bots.legacy import IT, WORLDS, resolve, worlds
from bots.model import adjust, record
from cfr.core import choose, policy
from cfr.holdem import ROOT, classify, key
from engine import INITIAL, STACK, deal, jit, limits, payoff, step
from eval.match import report
from settings import C

E = C["evaluation"]
NAMES = ("random", "call", "raise", "TAG", "equity")


@jit
def play(d, seat, k, mode, avg, centers, eq, stats, learn):
    s = INITIAL
    seen = np.zeros(4, np.int64)
    raiser = -1
    cbet = False
    ids = np.full(4, -1)
    while s[3] < 4:
        p, r = s[2], s[3]
        if p == seat:
            if ids[r] < 0:
                ids[r] = classify(d, p, r, centers)
            xs = actions(s)
            w = policy(avg[key(s, ids[r])], xs)
            if mode and r:
                w = resolve(s, w, avg, worlds(s, d, centers, WORLDS), IT)
            if mode == 2:
                w = adjust(w, s, d, eq, stats, raiser)
            x = xs[choose(w)]
        else:
            x = baseline(s, d, k)
            if learn:
                record(stats, seen, s, x, cbet)
        if not r and x > 0:
            raiser = p
        cbet = r == 1 and p == raiser and not limits(s)[0] and x > 0
        s, _ = step(s, x, STACK)
    return payoff(s, d) * (1 - 2 * seat)


@jit
def simulate(n, seed, pilot, pilot_seed, k, avg, centers, eq):
    stats = np.zeros((4, 2))
    for i in range(pilot):
        play(deal(pilot_seed + i), i % 2, k, 1, avg, centers, eq, stats, True)
    out = np.empty((3, n))
    for i in range(n):
        for m in range(3):
            d = deal(seed + i)
            out[m, i] = (
                play(d, 0, k, m, avg, centers, eq, stats, False)
                + play(d, 1, k, m, avg, centers, eq, stats, False)
            ) / 2
    return out, stats


def run(k: int) -> tuple:
    f = np.load(ROOT / "cards.npz")
    avg = np.load(ROOT / "blueprint.npz")["avg"]
    now = time.perf_counter()
    x, stats = simulate(
        E["pairs"],
        E["seed"],
        E["pilot"],
        E["pilot_seed"],
        k,
        avg,
        f["centers"],
        f["eq"],
    )
    rows = [
        (NAMES[k], label, *report(y))
        for label, y in zip(
            ("blueprint", "solve", "model", "solve-base", "model-solve"),
            (*x, x[1] - x[0], x[2] - x[1]),
        )
    ]
    print(rows, stats.tolist(), "seconds", time.perf_counter() - now, flush=True)
    return rows, stats, x


if __name__ == "__main__":
    with ProcessPoolExecutor(E["workers"]) as pool:
        res = list(pool.map(run, range(5)))
    with open(ROOT / "results.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("opponent", "strategy", "bb100", "low95", "high95"))
        for rows, _, _ in res:
            writer.writerows(rows)
    np.savez_compressed(
        ROOT / "scores.npz", stats=[r[1] for r in res], scores=[r[2] for r in res]
    )
