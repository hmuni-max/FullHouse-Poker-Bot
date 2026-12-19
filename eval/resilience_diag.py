"""Isolate the earlier regression and quantify attempts to bypass the safeguards."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from bots.guard import MIN_OPENINGS, RARE
from bots.probing import N
from eval.counter14 import opponents
from eval.live import COUNTER, EP, FINAL, PROBE, RESIZE, RESPOND, rollout
from eval.live_ladder import summarise
from eval.predictive import assets, simulate
from eval.resilience import CFG, ROOT, attackers


def focus(seed: int) -> tuple:
    name, k, _, t = opponents("unseen")[4]
    return name, k, seed, t


def control(spec: tuple, keys: tuple) -> tuple:
    name, k, s, t = spec
    copy = t.copy()
    for i in keys:
        copy[i] = 0.0
    return name, k, s, copy


def evaluate(spec: tuple):
    name, k, seed, t = spec
    args = assets()
    n = CFG["diagnostic_pairs"]
    records = []
    primary = []
    for i in range(0, n, EP):
        x, _, h, _ = rollout(k, FINAL, seed + i, EP, -1, t, *args)
        primary.extend(x)
        a, b = h[0, :, N : N + 3]
        pre = h[0]
        records.append(
            np.r_[
                a,
                b,
                h[1:, 0, 6].sum() < MIN_OPENINGS,
                pre[:, 6].sum() > RARE * max(1.0, pre[:, 1].sum()),
                pre[1, 1],
                pre[1, 0],
            ]
        )
    x = np.sum(records, 0)
    row = (
        name,
        *[
            round(x[i] / max(1.0, x[j]), 5)
            for i, j in [(1, 0), (2, 0), (4, 3), (5, 3), (8, 9)]
        ],
        x[6] / len(records),
        x[7] / len(records),
    )
    if len(t) == 38:
        y = simulate(spec, (PROBE, RESIZE, RESPOND, COUNTER), 0, n)[0]
        return row, np.vstack((y[0], primary, y[1:]))
    comparison = [
        simulate(control(spec, indices), (FINAL,), 0, n)[0]
        for indices in ((38, 39), (38,), (39,), (41, 44))
    ]
    return row, np.vstack((comparison[0], primary, *comparison[1:]))


if __name__ == "__main__":
    seed = CFG["diagnosis"]
    specs = [focus(seed)] + attackers(seed)
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        results = list(pool.map(evaluate, specs))
    with (ROOT / "resilience-behavior.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            (
                "opponent",
                "small_raise",
                "small_fold",
                "larger_raise",
                "larger_fold",
                "pre_reraise",
                "few_large_openings",
                "frequent_pre_overbets",
            )
        )
        writer.writerows(r[0] for r in results)
    summarise(
        "resilience-focus",
        results[0][1][None],
        [specs[0][0]],
        ("v13", "v14c", "resize", "v14", "v14b"),
    )
    summarise(
        "resilience-diagnostic",
        np.stack([x[1] for x in results[1:]]),
        [s[0] for s in specs[1:]],
        ("no-bypass", "v14c", "no-cap", "no-pre", "no-trap-or-jitter"),
    )
