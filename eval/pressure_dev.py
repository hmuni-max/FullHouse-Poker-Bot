"""Development comparison before freezing the overfold response."""

import numpy as np

from bots.pressure import CFG
from cfr.holdem import ROOT
from eval.live import EP, PREDICTIVE, PRESSURE, VARIABLE, params, rollout
from eval.match import report

if __name__ == "__main__":
    args = params()
    theta = np.load(ROOT / "commit-agents.npz")["agents"][0]
    for i, k in enumerate((VARIABLE, 0, 11, 3)):
        both = []
        for mode in (PREDICTIVE, PRESSURE):
            x, _, _, signal = rollout(
                k,
                mode,
                CFG["dev"] + i * CFG["dev_pairs"],
                CFG["dev_pairs"],
                -1,
                theta,
                *args,
            )
            both.append(x.reshape(-1, EP).mean(1))
        a, b = both
        print(k, report(a), report(b), report(b - a), signal[:, 8:], flush=True)
