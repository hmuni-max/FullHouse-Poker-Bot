"""Isolate the V10 overbet adjustment on the primary attacks' exact deal stream."""

import numpy as np

from cfr.holdem import ROOT
from eval.catch_probe import CFG, winners
from eval.live import EP, WIDE, rollout
from eval.live_ladder import N, summarise
from eval.match import report
from eval.predictive import assets


def measure():
    """Score V9 alone without loading the other versions' results."""
    specs = winners(CFG["attacks"])
    out = np.empty((len(specs), N))
    for i, (name, k, seed, theta) in enumerate(specs):
        out[i] = rollout(k, WIDE, seed, N, -1, theta, *assets())[0]
        print(name, report(out[i].reshape(-1, EP).mean(axis=1)), flush=True)
    return out


def combine(v9: np.ndarray):
    """Pair with the saved V10 scores, keeping each 500-pair session intact."""
    specs = winners(CFG["attacks"])
    with np.load(ROOT / "catch-attacks.npz") as test:
        v10 = test["scores"][: len(specs), 0]
    summarise(
        "catch-ablation",
        np.stack((v9, v10), axis=1),
        [s[0] for s in specs],
        ("v9", "v10"),
    )


if __name__ == "__main__":
    combine(measure())
