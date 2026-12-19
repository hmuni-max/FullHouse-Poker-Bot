"""Matched full ladder and all historical and V11-trained adversaries."""

from eval.catch import panels as previous
from eval.live import CATCH, SHIFT
from eval.predictive import run
from eval.shift_probe import CFG, winners

LABELS = ("v11", "v12", "blueprint", "solve")
FULL = (CATCH, SHIFT)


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
    run(panels(), "shift", LABELS, CFG["workers"])
