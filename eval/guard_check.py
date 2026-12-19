"""Independent replication for validation threats and priority regressions."""

import numpy as np

from cfr.holdem import ROOT
from eval.guard import FULL, LABELS, panels
from eval.guard_probe import CFG
from eval.live_ladder import N, summarise
from eval.predictive import simulate


def opponents():
    with np.load(ROOT / "guard-agents.npz") as data:
        profitable = np.flatnonzero(data["validation"].max(axis=1) > 0)
    priority = ["v9-response-" + str(i) for i in profitable] + [
        "v7-response-1",
        "variable-0",
        "v8-response-3",
    ]
    return [
        (name, k, CFG["replication"], theta)
        for name, k, _, theta in panels()["attacks"][0]
        if name in priority
    ]


if __name__ == "__main__":
    specs = opponents()
    y = np.array([simulate(spec, FULL, 0, N)[0] for spec in specs])
    summarise("guard-replication", y, [row[0] for row in specs], LABELS)
    print((ROOT / "guard-replication.csv").read_text())
