"""Paired v1 vs v2 ladder with identical pilot statistics and new deals."""

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from abstraction.cards import actions
from bots.base import baseline
from bots.ranges import line, track
from bots.v3 import decide, use_legacy
from cfr.core import choose
from cfr.holdem import ROOT, classify
from engine import INITIAL, STACK, deal, jit, payoff, step
from eval.ladder import NAMES, E, play
from eval.match import report
from settings import C

P = C["comparison"]
LABELS = ("blueprint", "range", "deep", "full", "previous")
MODES = (0, 3, 1, 2, 4)


@jit
def hand(d, seat, k, m, avg, c, eq, bands, table, stats):
    if m == 4 or m == 0 or (m == 2 and use_legacy(stats)):
        return play(d, seat, k, 0 if m == 0 else 2, avg, c, eq, stats, False)
    s = INITIAL
    a = line()
    ids = np.full(4, -1)
    while s[3] < 4:
        p, r = s[2], s[3]
        if p == seat:
            if ids[r] < 0:
                ids[r] = classify(d, p, r, c)
            w = decide(s, d, a, ids[r], avg, c, eq, bands, table, stats, m)
            x = actions(s)[choose(w)]
        else:
            x = baseline(s, d, k)
        track(a, s, x, seat)
        s, _ = step(s, x, STACK)
    return payoff(s, d) * (1 - 2 * seat)


@jit
def simulate(n, seed, pilot, pilot_seed, k, avg, c, eq, bands, table):
    stats = np.zeros((4, 2))
    for i in range(pilot):
        play(deal(pilot_seed + i), i % 2, k, 1, avg, c, eq, stats, True)
    out = np.empty((len(MODES), n))
    for i in range(n):
        for j, m in enumerate(MODES):
            d = deal(seed + i)
            out[j, i] = (
                hand(d, 0, k, m, avg, c, eq, bands, table, stats)
                + hand(d, 1, k, m, avg, c, eq, bands, table, stats)
            ) / 2
    return out, stats


def assets() -> tuple:
    cards = np.load(ROOT / "cards.npz")
    f = np.load(ROOT / "matchups.npz")
    return (
        np.load(ROOT / "blueprint.npz")["avg"],
        cards["centers"],
        cards["eq"],
        f["bands"],
        f["table"],
    )


def rows(k: int, x: np.ndarray) -> list:
    labels = LABELS + ("range-blueprint", "deep-range", "full-deep", "full-previous")
    return [
        (NAMES[k], label, *report(y))
        for label, y in zip(
            labels, (*x, x[1] - x[0], x[2] - x[1], x[3] - x[2], x[3] - x[4])
        )
    ]


def run(k: int, dev: bool = False) -> tuple:
    t = time.perf_counter()
    x, stats = simulate(
        P["dev_pairs"] if dev else E["pairs"],
        P["dev_seed"] if dev else P["seed"],
        E["pilot"],
        P["dev_pilot"] if dev else P["pilot_seed"],
        k,
        *assets(),
    )
    print(rows(k, x), stats.tolist(), round(time.perf_counter() - t, 2), flush=True)
    return x, stats


def chunk(task: tuple) -> tuple:
    """Split work across seeds. Repeated pilots are identical in each chunk."""
    k, start, n = task
    x, stats = simulate(n, P["seed"] + start, E["pilot"], P["pilot_seed"], k, *assets())
    print(NAMES[k], start, n, report(x[3]), flush=True)
    return k, start, x, stats


def ladder() -> list:
    w = E["workers"]
    tasks = []
    result = [(np.empty((len(MODES), E["pairs"])), np.zeros((4, 2))) for _ in NAMES]
    for k in (1, 4, 3, 0, 2):
        for j in range(w):
            start = E["pairs"] * j // w
            tasks.append((k, start, E["pairs"] * (j + 1) // w - start))
    with ProcessPoolExecutor(w) as pool:
        for k, start, x, stats in pool.map(chunk, tasks):
            target, pilot = result[k]
            target[:, start : start + x.shape[1]] = x
            if start:
                np.testing.assert_array_equal(stats, pilot)
            else:
                pilot[:] = stats
    return result


if __name__ == "__main__":
    if "--dev" in sys.argv:
        run(3, True)
    else:
        res = ladder()
        with open(ROOT / "comparison.csv", "w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(("opponent", "strategy", "bb100", "low95", "high95"))
            for k, (x, _) in enumerate(res):
                writer.writerows(rows(k, x))
        np.savez_compressed(
            ROOT / "comparison.npz",
            scores=[x for x, _ in res],
            stats=[s for _, s in res],
        )
