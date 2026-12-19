"""Pilot the public showdown model against large bets and negative controls."""

import numpy as np

from bots.sizing import CFG, estimate_signal
from eval.live import CONTINUOUS, EP, PREDICTIVE, params, rollout
from eval.match import report

if __name__ == "__main__":
    args = params()
    for kind in (0, 11, 3, 2, 9, 10):
        for mode in (CONTINUOUS, PREDICTIVE):
            score, _, _, signal = rollout(
                kind,
                mode,
                CFG["dev"] + kind * CFG["dev_pairs"],
                CFG["dev_pairs"],
                -1,
                np.zeros(16),
                *args,
            )
            print(
                kind,
                mode,
                report(score.reshape(-1, EP).mean(1)),
                np.round(estimate_signal(signal), 3),
                signal[:, 0],
                flush=True,
            )
