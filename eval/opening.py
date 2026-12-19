"""Paired V15b/V16 experiments, separated by purpose and deal stream."""

import sys

import numpy as np

from cfr.holdem import ROOT
from cfr.opening import CFG
from eval.balance import direct, play
from eval.live import AMBUSH, BALANCED
from eval.live_ladder import N, summarise
from eval.resilience import attackers, panels
from eval.risk_check import large_openings


def rebase(specs, key):
    return [(name, kind, CFG[key], t) for name, kind, _, t in specs]


def previous():
    """Include both generations of attackers from the V15 experiment."""
    return rebase(
        panels()["attacks"][0] + attackers(0, "response") + direct(), "regression"
    )


def trained(response=False):
    file = "response" if response else "agents"
    label = "v16" if response else "v15b"
    with np.load(ROOT / f"opening-{file}.npz") as f:
        return [(f"wide-{label}-{i}", AMBUSH, 0, t) for i, t in enumerate(f["agents"])]


def target():
    return large_openings()[-1]


def group(key):
    if key in ("ladder", "sweep", "controls"):
        specs, _, count = panels()[key]
        return [
            (name, kind, CFG[key] + (i * count if key == "ladder" else 0), t)
            for i, (name, kind, _, t) in enumerate(specs)
        ], count
    if key == "reserve":
        return rebase(
            [target()]
            + [s for s in previous() if s[0] in ("variable-2", "v9-response-4")],
            key,
        ), N
    if key == "review":
        return rebase(group("confirm")[0], key), N
    if key == "repeat":
        winners = trained(True)
        return rebase([winners[i] for i in CFG["repeat_indices"]], key), CFG[
            "repeat_pairs"
        ]
    if key == "regression":
        return previous(), N
    if key == "sizes":
        _, kind, _seed, base = target()
        specs = []
        for ratio in CFG["ratios"]:
            t = base.copy()
            t[40] = ratio
            specs.append((f"{ratio:.2f} pot", kind, CFG[key], t))
        return specs, CFG["stress_pairs"]
    if key in ("direct", "attacks"):
        return rebase(trained(key == "direct"), key), N
    if key not in ("dev", "check", "confirm"):
        raise ValueError(key)
    keep = ("counter-response-4", "variable-2", "variable-0", "v7-response-1")
    specs = [target()] + [s for s in previous() if s[0] in keep]
    if key != "confirm":
        specs += trained()
    return rebase(specs, key), N if key == "confirm" else CFG[key + "_pairs"]


def run(key):
    from eval.live import CONTEXT

    specs, count = group(key)
    modes = (BALANCED, CONTEXT) + ((2, 3) if key == "ladder" else ())
    values = play(
        key,
        specs,
        modes,
        count,
        CFG["repeat_workers" if key == "repeat" else "workers"],
    )
    summarise(
        "opening-" + key,
        values,
        [s[0] for s in specs],
        ("v15b", "v16", "blueprint", "solve"),
    )


if __name__ == "__main__":
    for key in sys.argv[1:]:
        run(key)
