"""Fresh-deal evaluations of within-match opening changes and V17."""

import sys

import numpy as np

from cfr.holdem import ROOT
from cfr.mixing import CFG
from eval.balance import play
from eval.live import AMBUSH, CONTEXT, RELATIVE
from eval.live_ladder import N, summarise
from eval.opening import group as prior
from eval.opening import target, trained

LABELS = ("v16", "v17", "blueprint", "solve")
LIVE = (CONTEXT, RELATIVE)


def mix_agents(second: bool = False) -> list:
    version = "v17" if second else "v16"
    file = "mix-response.npz" if second else "mix-agents.npz"
    with np.load(ROOT / file) as f:
        return [(f"mix-{version}-{i}", AMBUSH, 0, t) for i, t in enumerate(f["agents"])]


def group(key: str) -> tuple:
    """Each panel has its own stream. Only opponents inside a panel share cards."""
    n = N
    if key in ("ladder", "sweep", "controls", "sizes"):
        specs, n = prior(key)
    elif key == "holdout":
        specs, n = [trained(True)[2]], CFG["holdout_pairs"]
    elif key == "history":
        specs = prior("regression")[0]
    elif key == "prior":
        specs = trained(True) + trained()
    elif key in ("attacks", "direct"):
        specs = mix_agents(key == "direct")
    else:
        specs = [trained(True)[1], target()] + [
            s
            for s in prior("regression")[0]
            if s[0]
            in (
                "variable-0",
                "variable-2",
                "v9-response-4",
                "counter-response-4",
                "v7-response-1",
            )
        ]
        if key in ("dev", "check"):
            n = CFG[key + "_pairs"]
            if key == "check":
                specs += mix_agents()
        elif key == "replication":
            specs = [specs[0]] + mix_agents()
        elif key != "confirm":
            raise KeyError(key)
    return [
        (name, k, CFG[key] + (i * n if key == "ladder" else 0), t)
        for i, (name, k, _, t) in enumerate(specs)
    ], n


def run(key: str, workers=None) -> None:
    specs, n = group(key)
    modes = LIVE + ((2, 3) if key == "ladder" else ())
    values = play(key, specs, modes, n, workers or CFG["workers"])
    summarise("mix-" + key, values, [s[0] for s in specs], LABELS)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        run(key)
