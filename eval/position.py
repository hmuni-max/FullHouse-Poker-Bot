"""Replay both full policies by seat against TAG and verify pair reconstruction."""

import csv

import numpy as np

from cfr.holdem import ROOT
from engine import deal, jit
from eval.compare import P, assets, hand
from eval.match import report


@jit
def split(seed, n, avg, c, eq, bands, table, stats):
    x = np.empty((2, 2, n))
    for i in range(n):
        for j, mode in enumerate((2, 4)):
            d = deal(seed + i)
            for seat in range(2):
                x[j, seat, i] = hand(d, seat, 3, mode, avg, c, eq, bands, table, stats)
    return x


if __name__ == "__main__":
    data = np.load(ROOT / "comparison.npz")
    scores = data["scores"][3, 3:5]
    x = split(P["seed"], scores.shape[1], *assets(), data["stats"][3])
    np.testing.assert_array_equal(x.mean(axis=1), scores)
    with open(ROOT / "position.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("seat", "strategy", "bb100", "low95", "high95"))
        for seat, label in enumerate(("button", "big blind")):
            for name, y in zip(
                ("full", "previous", "difference"),
                (x[0, seat], x[1, seat], x[0, seat] - x[1, seat]),
            ):
                print(label, name, report(y))
                writer.writerow((label, name, *report(y)))
