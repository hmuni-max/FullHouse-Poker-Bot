"""Replay decisions, measure small bet responses and audit optional reveals."""

import csv
from unittest.mock import patch

import numpy as np

from bots import sizing
from bots.commitment import profile
from cfr.holdem import ROOT
from engine import STACK, deal, step
from eval import ambush
from eval.ambush_probe import CFG, winners
from eval.live import EP, PROBE, leg, params


def trace(spec: tuple, mode: int, expected: np.ndarray) -> np.ndarray:
    """Use the same compiled strategies with a Python observer at public actions."""
    _, kind, start, theta = spec
    args = params()
    totals = np.zeros(10, dtype=int)
    stats = np.zeros((4, 2))
    hist = profile()
    public = np.zeros((4, 4))
    signal = sizing.empty(True)

    def move(state, x):
        nonlocal first
        if state[2] != seat and ambush.small(state):
            totals[0] += 1
            totals[1 if x < 0 else 2 if x == 0 else 3] += 1
            if x > 0:
                high = max(state[0], state[1])
                totals[4] += int((x - high) / (STACK - high) < 0.12)
        if state[3] == 3 and x > 0:
            first = state[2]
        return step(state, x, STACK)

    def reveal(state, hero, net, shown_first, coin, prob):
        assert first == shown_first
        hide = original(state, hero, net, shown_first, coin, prob)
        if not state[6]:
            totals[5] += 1
            totals[6] += int(state[0] == STACK)
            totals[7] += int(net > 0 and first == hero and state[0] < STACK)
            totals[8] += int(hide)
        else:
            totals[9] += 1
        return hide

    original = ambush.muck
    with patch("eval.live.step", move), patch("eval.live.ambush.muck", reveal):
        for i, target in enumerate(expected):
            if not i % EP:
                for array in (stats, hist, public, signal):
                    array[:] = 0.0
            d = deal(start + i)
            delta = np.zeros_like(stats)
            events = np.zeros_like(public)
            sizes = profile()
            change = sizing.empty(True)
            result = 0.0
            for seat in range(2):
                first = 1
                result += (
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
                        (i % EP) / EP,
                        signal,
                        change,
                        start + i - i % EP,
                    )
                    / 2
                )
            if target != result:
                raise ValueError(f"score mismatch at pair {i}")
            stats += delta
            hist += sizes
            public += events
            signal += change
    return totals


def run():
    specs = winners(CFG["diagnostic"])
    with np.load(ROOT / "ambush-diagnostic.npz") as data:
        x = data["scores"][:, 1, : CFG["audit_pairs"]]
    rows = []
    for spec, y in zip(specs, x, strict=True):
        rows.append((spec[0], *trace(spec, PROBE, y)))
        print(rows[-1], flush=True)
    with (ROOT / "ambush-trace.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(
            (
                "opponent",
                "small_bets",
                "fold",
                "call",
                "raise",
                "raise_below_12pct",
                "showdowns",
                "all_ins",
                "eligible",
                "mucked",
                "folded_hands",
            )
        )
        w.writerows(rows)


if __name__ == "__main__":
    run()
