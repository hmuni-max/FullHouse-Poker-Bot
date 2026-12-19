"""Independent replication, frozen-bot responses, and schedule stress tests."""

import argparse

import numpy as np

from cfr.holdem import ROOT
from eval.cycle import FULL, LABELS
from eval.cycle_dev import selection
from eval.cycle_probe import CFG, evaluate
from eval.live import CYCLE
from eval.live_ladder import N
from eval.shift_probe import control
from eval.shift_probe import winners as prior


def holdout() -> list:
    with np.load(ROOT / "cycle-response.npz") as data:
        return [
            (f"v13-response-{i}", CYCLE, CFG["unseen"], t)
            for i, t in enumerate(data["agents"])
        ]


def stress() -> list:
    """Change cycle length and the residual bluff rate independently."""
    with np.load(ROOT / "cycle-agents.npz") as f:
        best = int(f["validation"].max(1).argmax())
        base = f["agents"][best]
    specs = []
    for period in CFG["periods"]:
        for rate in CFG["stress_bluffs"]:
            t = base.copy()
            t[25:27] = period, rate
            specs.append((f"{period} pairs / {rate:.0%}", CYCLE, CFG["stress"], t))
    return specs


def controls():
    """Matched single-switch opponents without the early targeted bluffs."""
    return [control(spec) for spec in prior(CFG["attacks"])]


def opponents():
    return selection("replication")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", choices=("replication", "stress", "unseen", "control"))
    key = parser.parse_args().panel
    specs = {
        "control": controls,
        "replication": opponents,
        "stress": stress,
        "unseen": holdout,
    }[key]()
    evaluate(
        specs, FULL, CFG["stress_pairs"] if key == "stress" else N, key, LABELS[:2]
    )
