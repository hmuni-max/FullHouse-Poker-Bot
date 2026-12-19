"""Independent replication for the highest validation return in sizing search."""

import numpy as np

from bots.commitment import CFG
from cfr.holdem import ROOT
from eval.commitment import FULL, LABELS, simulate
from eval.live import EP, VARIABLE
from eval.live_ladder import summarise


def selection():
    with np.load(ROOT / "commit-agents.npz") as data:
        best = int(data["validation"].max(axis=1).argmax())
        return f"variable-{best}", VARIABLE, CFG["replication"], data["agents"][best]


if __name__ == "__main__":
    count = CFG["replication_pairs"]
    if count % EP:
        raise ValueError("replication must use complete sessions")
    spec = selection()
    scores = np.array([simulate(spec, mode, 0, count) for mode in FULL])
    summarise("commit-replication", scores[None], [spec[0]], LABELS)
    print((ROOT / "commit-replication.csv").read_text())
