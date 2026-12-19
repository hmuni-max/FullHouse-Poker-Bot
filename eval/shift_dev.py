"""Pilot the sequential rule on a separate seed block."""

from eval.catch import panels
from eval.catch_probe import evaluate
from eval.shift import FULL, LABELS
from eval.shift_probe import CFG, winners


def selection():
    specs = winners(CFG["dev"])
    previous = {
        "v9-response-2",
        "v9-response-5",
        "v7-response-1",
        "v8-response-3",
        "variable-0",
        "random",
        "near-all-in",
        "blocker",
        "35.0%",
    }
    for lineup, _, _ in panels().values():
        specs.extend(
            (name, k, CFG["dev"], theta)
            for name, k, _, theta in lineup
            if name in previous or name.startswith("v10-response-")
        )
    return specs


if __name__ == "__main__":
    evaluate(selection(), FULL, CFG["dev_pairs"], "shift-dev", LABELS[:2])
