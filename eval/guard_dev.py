"""Evaluate a candidate on development pairs before freezing it."""

from eval.guard_probe import CFG, evaluate, winners
from eval.live import GUARD, WIDE
from eval.wide import panels


def selection():
    specs = winners(CFG["dev"])
    for opponents, _, _ in panels().values():
        for name, k, _, theta in opponents:
            if name in (
                "random",
                "near-all-in",
                "variable-0",
                "TAG",
                "v7-response-1",
                "v8-response-3",
                "variable-2",
                "35.0%",
                "always-raise",
                "raise",
            ):
                specs.append((name, k, CFG["dev"], theta))
    return specs


if __name__ == "__main__":
    evaluate(selection(), (WIDE, GUARD), CFG["dev_pairs"], "guard-dev", ("v9", "v10"))
