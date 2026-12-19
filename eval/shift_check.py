"""Independent replication for all switchers and V11's main prior challenges."""

import numpy as np

from cfr.holdem import ROOT
from eval.live_ladder import N, summarise
from eval.predictive import simulate
from eval.shift import FULL, LABELS, panels
from eval.shift_probe import CFG


def opponents():
    return [
        (name, k, CFG["replication"], theta)
        for name, k, _, theta in panels()["attacks"][0]
        if name.startswith(("v11-response-", "v10-response-"))
    ]


if __name__ == "__main__":
    specs = opponents()
    scores = []
    for spec in specs:
        y = simulate(spec, FULL, 0, N)[0]
        print(spec[0], y.mean(axis=1) * 100, flush=True)
        scores.append(y)
    summarise("shift-replication", np.array(scores), [s[0] for s in specs], LABELS)
    print((ROOT / "shift-replication.csv").read_text())
