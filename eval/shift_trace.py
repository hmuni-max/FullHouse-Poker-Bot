"""Audit development decisions in the central overbet band, by phase."""

import csv

import numpy as np

from bots.shift import retention
from cfr.holdem import ROOT
from eval.guard_trace import replay
from eval.live import EP
from eval.shift import FULL, LABELS
from eval.shift_probe import CFG, winners


def trace(spec: tuple, mode: int, scores: np.ndarray) -> np.ndarray:
    """Count responses using only the profile available before each decision."""
    counts = np.zeros((2, 5), dtype=int)

    def observe(index, action, hist):
        row = counts[int(index / EP >= spec[3][15])]
        row[0 if action < 0 else 1 if action == 0 else 2] += 1
        keep = retention(hist)
        row[3] += int(keep < 1)
        row[4] += int(keep == 0)

    replay(spec, mode, scores, observe)
    return counts


def run():
    with np.load(ROOT / "shift-dev.npz") as f:
        scores = f["scores"]
    rows = []
    for i, spec in enumerate(winners(CFG["dev"])):
        for j, mode in enumerate(FULL):
            counts = trace(spec, mode, scores[i, j])
            for phase, row in zip(("early", "late"), counts, strict=True):
                pct = round(100 * row[0] / max(1, row[:3].sum()), 2)
                rows.append((spec[0], LABELS[j], phase, *row, pct))
    with (ROOT / "shift-decisions.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            (
                "opponent",
                "policy",
                "phase",
                "fold",
                "call",
                "raise",
                "reduced",
                "fully_suppressed",
                "fold_percent",
            )
        )
        writer.writerows(rows)
    print((ROOT / "shift-decisions.csv").read_text())


if __name__ == "__main__":
    run()
