"""Matched retests for the follow-up counter-raise policy."""

import sys

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_dev import evaluate
from eval.ambush_more import holdout
from eval.ambush_probe import CFG, winners
from eval.live import AMBUSH, COUNTER, PROBE, RESPOND
from eval.live_ladder import N

CONF = CFG["counter"]
LABELS = ("v13", "v14b", "v14")
MODES = (PROBE, COUNTER, RESPOND)


def opponents(key: str) -> list:
    seed = CONF[key]
    if key in ("check", "confirmation"):
        return winners(seed) + [(n, k, seed, t) for n, k, _, t in holdout()]
    with np.load(ROOT / "ambush-counter.npz") as f:
        rows = [
            (f"counter-response-{i}", AMBUSH, seed, t)
            for i, t in enumerate(f["agents"])
        ]
        if key == "followup":
            return [rows[f["validation"].max(1).argmax()]]
        return rows


if __name__ == "__main__":
    for key in sys.argv[1:]:
        n = CONF["check_pairs"] if key == "check" else N
        evaluate(
            opponents(key),
            MODES if key == "check" else MODES[:2],
            n,
            "counter-" + key,
            LABELS,
            workers=CONF["workers"],
        )
