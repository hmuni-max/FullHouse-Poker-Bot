"""TAG sensitivity to independently sampled calibration and scoring deals."""

import csv

import numpy as np

from engine import deal, jit
from eval.compare import ROOT, E, assets, hand, play
from eval.match import report
from settings import C

R = C["sensitivity"]


@jit
def trial(seed, pilot_seed, n, pilot, avg, c, eq, bands, table):
    stats = np.zeros((4, 2))
    for i in range(pilot):
        play(deal(pilot_seed + i), i % 2, 3, 1, avg, c, eq, stats, True)
    scores = np.empty((2, n))
    for i in range(n):
        for j, m in enumerate((2, 4)):
            d = deal(seed + i)
            scores[j, i] = sum_pair(d, m, avg, c, eq, bands, table, stats)
    return scores, stats


@jit
def sum_pair(d, m, avg, c, eq, bands, table, stats):
    return (
        hand(d, 0, 3, m, avg, c, eq, bands, table, stats)
        + hand(d, 1, 3, m, avg, c, eq, bands, table, stats)
    ) / 2


if __name__ == "__main__":
    with open(ROOT / "sensitivity.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("trial", "pilot_pfr", "strategy", "bb100", "low95", "high95"))
        for i in range(R["trials"]):
            x, s = trial(
                R["seed"] + i * R["pairs"],
                R["pilot_seed"] + i * E["pilot"],
                R["pairs"],
                E["pilot"],
                *assets(),
            )
            for label, y in zip(
                ("full", "previous", "difference"), (x[0], x[1], x[0] - x[1])
            ):
                row = (i + 1, s[1, 0] / s[1, 1], label, *report(y))
                writer.writerow(row)
                print(row)
