"""Replay development scores and count responses to postflop overbets."""

import csv
from unittest.mock import patch

import numpy as np

from bots import sizing
from bots.commitment import MID, POT_HIGH, UP, profile
from bots.guard import support
from cfr.holdem import ROOT
from engine import STACK, deal, limits, step
from eval.guard import FULL, LABELS
from eval.guard_probe import CFG, winners
from eval.live import EP, leg
from eval.predictive import assets


def replay(spec: tuple, mode: int, expected: np.ndarray, observe=None) -> tuple:
    """Count decisions via the Python leg using the same compiled policy kernels."""
    _, kind, start, theta = spec
    counts = np.zeros(4, dtype=int)
    stats = np.zeros((4, 2))
    public = np.zeros((4, 4))
    hist = profile()
    signal = sizing.empty(True)
    args = assets()

    def move(state, x):
        if state[2] == seat and state[3]:
            cost, lo = limits(state)
            paid = state[seat]
            if (
                lo
                and MID <= cost / (STACK - paid) <= UP
                and cost / (2 * paid) >= POT_HIGH
            ):
                if observe is not None:
                    observe(pair % EP, x, hist)
                counts[0 if x < 0 else 1 if not x else 2] += 1
                counts[3] += int(support(hist) > 0)
        return step(state, x, STACK)

    with patch("eval.live.step", move):
        for pair, expected_score in enumerate(expected):
            if not pair % EP:
                public[:] = 0
                stats[:] = 0
                hist[:] = 0
                signal[:] = 0
            d = deal(start + pair)
            delta, sizes, changes = np.zeros_like(stats), profile(), sizing.empty(True)
            events = np.zeros((4, 4))
            total = 0.0
            for seat in (0, 1):
                total += (
                    leg.py_func(
                        d,
                        seat,
                        kind,
                        mode,
                        *args,
                        stats,
                        hist,
                        public,
                        -1,
                        delta,
                        events,
                        sizes,
                        theta,
                        (pair % EP) / EP,
                        signal,
                        changes,
                    )
                    / 2
                )
            if total != expected_score:
                raise ValueError(f"Score mismatch at pair {pair}")
            public += events
            stats += delta
            hist += sizes
            signal += changes
    return (*counts, round(100 * counts[0] / max(1, counts[:3].sum()), 2))


def run():
    with np.load(ROOT / "guard-agents.npz") as training:
        hits = np.flatnonzero(training["validation"].max(axis=1) > 0)
    specs = winners(CFG["dev"])
    with np.load(ROOT / "guard-dev.npz") as f:
        scores = f["scores"]
    rows = []
    for i in hits:
        for j, mode in enumerate(FULL):
            rows.append((specs[i][0], LABELS[j], *replay(specs[i], mode, scores[i, j])))
            print(rows[-1], flush=True)
    with (ROOT / "guard-decisions.csv").open("w", newline="") as f:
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
