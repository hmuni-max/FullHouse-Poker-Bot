"""V15 full comparison against V14c, with the historical opponent bank."""

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_main import panels as previous
from eval.ambush_more import holdout
from eval.counter14 import opponents
from eval.live import AMBUSH, FINAL, RESILIENT
from eval.predictive import run
from settings import C

CFG = C["resilience"]
FULL = (FINAL, RESILIENT)
LABELS = ("v14c", "v15", "blueprint", "solve")


def attackers(seed: int, source: str = "agents") -> list:
    version = {"agents": "v14c", "response": "v15", "balance": "v15b"}[source]
    with np.load(ROOT / f"resilience-{source}.npz") as data:
        return [
            (f"{version}-response-{i}", AMBUSH, seed, t)
            for i, t in enumerate(data["agents"])
        ]


def bank(key: str) -> list:
    """The public attack bank includes both rounds of V14 challengers."""
    seed = CFG[key]
    saved = opponents("unseen") + holdout() + previous()["attacks"][0]
    return attackers(seed) + [(name, k, seed, t) for name, k, _, t in saved]


def panels() -> dict:
    out = {}
    for key, (specs, _, n) in previous().items():
        if key == "attacks":
            specs = bank(key)
        else:
            specs = [
                (name, k, CFG[key] + (i * n if key == "ladder" else 0), t)
                for i, (name, k, _, t) in enumerate(specs)
            ]
        out[key] = (specs, FULL + (2, 3) if key == "ladder" else FULL, n)
    return out


if __name__ == "__main__":
    run(panels(), "resilience", LABELS, CFG["workers"])
