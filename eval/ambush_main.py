"""Matched comparisons on fresh streams against the ladder and attack bank."""

from eval.ambush_dev import FULL, LABELS
from eval.ambush_probe import CFG, winners
from eval.cycle import panels as previous
from eval.cycle_more import holdout
from eval.predictive import run


def panels() -> dict:
    suites = {}
    for key, (specs, _, n) in previous().items():
        if key == "attacks":
            specs = winners(CFG[key]) + holdout() + specs
        lineup = [
            (name, k, CFG[key] + (i * n if key == "ladder" else 0), theta)
            for i, (name, k, _, theta) in enumerate(specs)
        ]
        suites[key] = lineup, FULL + (2, 3) if key == "ladder" else FULL, n
    return suites


if __name__ == "__main__":
    run(panels(), "ambush", LABELS, CFG["workers"])
