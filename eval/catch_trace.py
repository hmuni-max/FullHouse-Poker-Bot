"""Audit folds, calls and raises against the six adaptive bluffing policies."""

import csv

import numpy as np

from cfr.holdem import ROOT
from eval.catch import FULL, LABELS
from eval.catch_probe import CFG, winners
from eval.guard_trace import replay


def run():
    specs = winners(CFG["dev"])
    with np.load(ROOT / "catch-dev.npz") as f:
        scores = f["scores"]
    rows = []
    for i, spec in enumerate(specs):
        for j, mode in enumerate(FULL):
            rows.append((spec[0], LABELS[j], *replay(spec, mode, scores[i, j])))
            print(rows[-1], flush=True)
    with (ROOT / "catch-decisions.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            (
                "opponent",
                "policy",
                "fold",
                "call",
                "raise",
                "positive_support",
                "fold_percent",
            )
        )
        writer.writerows(rows)


if __name__ == "__main__":
    run()
