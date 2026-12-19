"""Development comparison on the previous solver's learned opponents."""

import numpy as np

from cfr.holdem import ROOT
from eval.live import LEARNED, L, params, session
from eval.match import report

if __name__ == "__main__":
    args = params()
    agents = np.load(ROOT / "live-agents-0.npz")["agents"]
    for i, agent in enumerate(agents):
        for variant in (0, 1):
            x, stats, hist = session(LEARNED, variant, L["dev"], 5000, -1, agent, *args)
            print(
                i,
                variant,
                report(x.reshape(10, -1).mean(1)),
                hist[0, :, 7:],
                flush=True,
            )
