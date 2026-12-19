"""Independent replication for all six new attackers and priority regressions."""

import numpy as np

from cfr.holdem import ROOT
from eval.catch import FULL, LABELS, panels
from eval.catch_probe import CFG
from eval.live_ladder import N, summarise
from eval.predictive import simulate


def opponents():
    priority = [
        "v9-response-2",
        "v9-response-5",
        "v7-response-1",
        "variable-0",
        "v8-response-3",
    ]
    return [
        (name, k, CFG["replication"], theta)
        for name, k, _, theta in panels()["attacks"][0]
        if name.startswith("v10-response-") or name in priority
    ]


if __name__ == "__main__":
    specs = opponents()
    y = np.array([simulate(spec, FULL, 0, N)[0] for spec in specs])
    summarise("catch-replication", y, [row[0] for row in specs], LABELS)
    print((ROOT / "catch-replication.csv").read_text())
