"""Isolate the V9 wide adjustment on the primary attacks' exact deal stream."""

import numpy as np

from cfr.holdem import ROOT
from eval.guard_probe import CFG, winners
from eval.live import EP, PRESSURE, rollout
from eval.live_ladder import N, summarise
from eval.match import report
from eval.predictive import assets


def measure():
    """Score V8 alone without loading the other versions' results."""
    specs = winners(CFG["attacks"])
    out = np.empty((len(specs), N))
    for i, (name, k, seed, theta) in enumerate(specs):
        out[i] = rollout(k, PRESSURE, seed, N, -1, theta, *assets())[0]
        print(name, report(out[i].reshape(-1, EP).mean(axis=1)), flush=True)
    return out


def combine(v8: np.ndarray):
    """Pair with the saved V9 scores, keeping each 500-pair session intact."""
    specs = winners(CFG["attacks"])
    with np.load(ROOT / "guard-attacks.npz") as test:
        v9 = test["scores"][: len(specs), 0]
    summarise(
        "guard-ablation",
        np.stack((v8, v9), axis=1),
        [s[0] for s in specs],
        ("v8", "v9"),
    )


if __name__ == "__main__":
    combine(measure())
