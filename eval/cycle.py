"""Matched V12/V13 comparison over the complete opponent bank and ladder."""

from eval.cycle_probe import CFG, winners
from eval.live import PROBE, SHIFT
from eval.predictive import run
from eval.shift import panels as previous

LABELS = ("v12", "v13", "blueprint", "solve")
FULL = (SHIFT, PROBE)


def panels() -> dict:
    suites = {}
    for key, (specs, _, n) in previous().items():
        lineup = [
            (name, k, CFG[key] + (i * n if key == "ladder" else 0), theta)
            for i, (name, k, _, theta) in enumerate(specs)
        ]
        if key == "attacks":
            lineup = winners(CFG[key]) + lineup
        suites[key] = lineup, FULL + (2, 3) if key == "ladder" else FULL, n
    return suites


if __name__ == "__main__":
    run(panels(), "cycle", LABELS, CFG["workers"])
