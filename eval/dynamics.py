"""Within-session changes, paired by independent episode."""

import csv

import numpy as np

from eval.generalise import EP, LABELS, OPP, ROOT
from eval.match import report


def analyse() -> None:
    scores = np.load(ROOT / "generalisation.npz")["scores"]
    span = EP // 5
    with open(ROOT / "dynamics.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("opponent", "variant", "window", "bb100", "low95", "high95"))
        for k in (5, 6):
            for m in (0, 1, 3, 4):
                y = scores[k, m].reshape(-1, EP)
                first = y[:, :span].mean(1)
                last = y[:, -span:].mean(1)
                for name, x in (
                    ("first fifth", first),
                    ("last fifth", last),
                    ("late minus early", last - first),
                ):
                    writer.writerow((OPP[k], LABELS[m], name, *report(x)))


if __name__ == "__main__":
    analyse()
