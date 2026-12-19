"""Independent deals for variable-0 and the best V7 validation response."""

import numpy as np

from bots.pressure import CFG
from cfr.holdem import ROOT
from eval.live import VARIABLE
from eval.live_ladder import N, summarise
from eval.predictive import simulate
from eval.pressure import FULL, LABELS


def opponents():
    seed = CFG["replication"]
    original = np.load(ROOT / "commit-agents.npz")["agents"][0]
    out = [("variable-0", VARIABLE, seed, original)]
    with np.load(ROOT / "pressure-agents.npz") as data:
        i = int(data["validation"].max(axis=1).argmax())
        best = data["agents"][i]
        if not np.array_equal(original, best):
            out.append((f"v7-response-{i}", VARIABLE, seed, best))
    return out


if __name__ == "__main__":
    specs = opponents()
    x = np.array([simulate(spec, FULL, 0, N)[0] for spec in specs])
    summarise("pressure-replication", x, [s[0] for s in specs], LABELS)
    print((ROOT / "pressure-replication.csv").read_text())
