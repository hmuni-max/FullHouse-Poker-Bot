"""Run an independent repeat, fresh V14 searches, and mechanism controls."""

import argparse

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_dev import FULL, LABELS, evaluate, selection
from eval.ambush_probe import CFG, control, winners
from eval.live_ladder import N


def opponents() -> list:
    """Recheck both groups of attackers trained directly against V13."""
    return selection("replication")[: 2 * len(CFG["search"]["initial"])]


def holdout() -> list:
    return winners(CFG["unseen"], "response")


def stress() -> list:
    """Perturb the validation winner's raise size and switching schedule."""
    with np.load(ROOT / "ambush-agents.npz") as f:
        best = int(f["validation"].max(1).argmax())
    _, k, seed, base = winners(CFG["stress"])[best]
    specs = []
    for factor in CFG["stress_sizes"]:
        for jitter in CFG["stress_jitter"]:
            t = base.copy()
            t[28] = jitter
            t[34] *= factor
            specs.append((f"Raise x{factor:.2f} / jitter {jitter:.0%}", k, seed, t))
    return specs


def controls(index: int) -> list:
    return [control(spec, index) for spec in winners(CFG["attacks"])]


def panels() -> dict:
    return {
        "unseen": holdout(),
        "replication": opponents(),
        "shown": controls(35),
        "untargeted": controls(34),
        "stress": stress(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    suites = panels()
    parser.add_argument("panel", choices=tuple(suites), nargs="?")
    choice = parser.parse_args().panel
    for key, specs in suites.items():
        if choice and choice != key:
            continue
        print(key, flush=True)
        evaluate(
            specs,
            FULL,
            CFG["stress_pairs"] if key == "stress" else N,
            key,
            LABELS[:2],
            workers=CFG["secondary_workers"],
        )
