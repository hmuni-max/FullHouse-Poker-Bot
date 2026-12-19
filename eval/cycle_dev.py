"""Compare the combined response and an ablation without small probes."""

import sys

from eval.cycle import FULL, LABELS, panels
from eval.cycle_probe import CFG, evaluate
from eval.live import REACTIVE


def selection(key="dev"):
    return [
        (name, k, CFG[key], theta)
        for name, k, _, theta in panels()["attacks"][0]
        if name.startswith(("v12-response-", "v11-response-", "v10-response-"))
    ]


if __name__ == "__main__":
    if "--check" in sys.argv:
        evaluate(selection("check"), FULL, CFG["check_pairs"], "check", LABELS[:2])
    else:
        evaluate(
            selection(),
            (*FULL, REACTIVE),
            CFG["dev_pairs"],
            "dev",
            (*LABELS[:2], "no-probe"),
        )
