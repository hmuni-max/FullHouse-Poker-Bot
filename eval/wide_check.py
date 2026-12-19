"""Replicate the two priority attacks and strongest V8 validation policy."""

import numpy as np

from bots.wide import CFG
from cfr.holdem import ROOT
from eval.live import VARIABLE
from eval.live_ladder import N, summarise
from eval.predictive import simulate
from eval.wide import FULL, LABELS, PRIORITY, panels


def opponents():
    attacks = panels()["attacks"][0]
    seed = CFG["replication"]
    chosen = [
        (label, k, seed, theta) for label, k, _, theta in attacks if label in PRIORITY
    ]
    with np.load(ROOT / "wide-agents.npz") as fits:
        i = int(fits["validation"].max(axis=1).argmax())
        winner = fits["agents"][i]
        if not any(np.array_equal(winner, x[-1]) for x in chosen):
            chosen.append((f"v8-response-{i}", VARIABLE, seed, winner))
    return chosen


if __name__ == "__main__":
    specs = opponents()
    scores = np.array([simulate(spec, FULL, 0, N)[0] for spec in specs])
    summarise("wide-replication", scores, [s[0] for s in specs], LABELS)
    print((ROOT / "wide-replication.csv").read_text())
