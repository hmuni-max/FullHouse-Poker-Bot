"""Vary only the bluff probabilities of the strongest validation attack."""

import numpy as np

from cfr.holdem import ROOT
from eval.catch import FULL, LABELS
from eval.catch_probe import CFG, winners
from eval.live_ladder import summarise
from eval.predictive import simulate


def opponents() -> list:
    with np.load(ROOT / "catch-agents.npz") as data:
        i = int(data["validation"].max(axis=1).argmax())
    _, kind, seed, base = winners(CFG["stress"])[i]
    specs = []
    for factor in CFG["multipliers"]:
        theta = base.copy()
        # Scale the feedback term as well as the baseline frequencies.
        theta[12:15] *= factor
        theta[18] *= factor
        specs.append((f"{factor:.2f}x", kind, seed, theta))
    return specs


if __name__ == "__main__":
    specs = opponents()
    y = np.array([simulate(spec, FULL, 0, CFG["stress_pairs"])[0] for spec in specs])
    summarise("catch-stress", y, [s[0] for s in specs], LABELS)
    print((ROOT / "catch-stress.csv").read_text())
