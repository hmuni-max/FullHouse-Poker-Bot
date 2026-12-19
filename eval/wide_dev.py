"""Development comparison for frequent openings and loose calls."""

import numpy as np

from bots.wide import CFG
from cfr.holdem import ROOT
from eval.live import EP, PRESSURE, VARIABLE, WIDE, params, rollout
from eval.match import report

if __name__ == "__main__":
    args = params()
    target = np.load(ROOT / "pressure-agents.npz")["agents"][1]
    previous = np.load(ROOT / "commit-agents.npz")["agents"][0]
    for i, (label, k, theta) in enumerate(
        (
            ("v7-response-1", VARIABLE, target),
            ("variable-0", VARIABLE, previous),
            ("random", 0, target),
            ("near-all-in", 11, target),
            ("TAG", 3, target),
        )
    ):
        means = []
        for mode in (PRESSURE, WIDE):
            x = rollout(
                k,
                mode,
                CFG["dev"] + i * CFG["dev_pairs"],
                CFG["dev_pairs"],
                -1,
                theta,
                *args,
            )[0]
            means.append(x.reshape(-1, EP).mean(1))
        a, b = means
        print(label, report(a), report(b), report(b - a), flush=True)
