"""Matched full ladder and all historical and V9-trained adversaries."""

from eval.guard_probe import CFG, winners
from eval.live import GUARD, WIDE
from eval.predictive import run
from eval.wide import panels as previous

LABELS = ("v9", "v10", "blueprint", "solve")
FULL = (WIDE, GUARD)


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
    run(panels(), "guard", LABELS, CFG["workers"])
