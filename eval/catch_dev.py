"""Pilot the bluff catcher on separate deal streams from final evaluation."""

from eval.catch import FULL, LABELS
from eval.catch_probe import CFG, evaluate, winners
from eval.guard import panels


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
            if name in previous
        )
    return specs


if __name__ == "__main__":
    evaluate(selection(), FULL, CFG["dev_pairs"], "catch-dev", LABELS[:2])
