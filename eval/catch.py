"""Matched full ladder and all historical and V10-trained adversaries."""

from eval.catch_probe import CFG, winners
from eval.guard import panels as previous
from eval.live import CATCH, GUARD
from eval.predictive import run

LABELS = ("v10", "v11", "blueprint", "solve")
FULL = (GUARD, CATCH)


def panels() -> dict:
    suites = {}
    for key, (opponents, _, n) in previous().items():
        lineup = [
            (name, k, CFG[key] + (i * n if key == "ladder" else 0), theta)
            for i, (name, k, _, theta) in enumerate(opponents)
        ]
        if key == "attacks":
            lineup = winners(CFG[key]) + lineup
        suites[key] = lineup, FULL + (2, 3) if key == "ladder" else FULL, n
    return suites


if __name__ == "__main__":
    run(panels(), "catch", LABELS, CFG["workers"])
