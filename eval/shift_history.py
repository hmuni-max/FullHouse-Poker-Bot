"""Paired control for the downstream effect of the bluffing phase."""

import numpy as np

from cfr.holdem import ROOT
from eval.live_ladder import N, summarise
from eval.shift import FULL, LABELS
from eval.shift_probe import CFG, history, phases, winners


def measure() -> np.ndarray:
    data = []
    for spec in winners(CFG["attacks"]):
        pair = history(spec, FULL, N)
        print(spec[0], pair.mean(axis=1) * 100, flush=True)
        data.append(pair)
    return np.array(data)


def combine(quiet: np.ndarray):
    specs = winners(CFG["attacks"])
    summarise("shift-control", quiet, [s[0] for s in specs], LABELS)
    with np.load(ROOT / "shift-attacks.npz") as data:
        x = data["scores"][: len(specs), :2]
    diff = x - quiet
    scores = np.stack(
        (
            x[:, 0],
            x[:, 1],
            x[:, 1] - x[:, 0],
            quiet[:, 0],
            quiet[:, 1],
            diff[:, 0],
            diff[:, 1],
            diff[:, 1] - diff[:, 0],
        ),
        axis=1,
    )
    phases(
        "history",
        specs,
        scores,
        (
            "v11",
            "v12",
            "gain",
            "quiet-v11",
            "quiet-v12",
            "effect-v11",
            "effect-v12",
            "effect-change",
        ),
    )


if __name__ == "__main__":
    combine(measure())
