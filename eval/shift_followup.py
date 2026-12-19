"""Post-hoc holdout for the small loss observed during historical replication."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP
from eval.live_ladder import summarise
from eval.predictive import simulate
from eval.shift import FULL, LABELS, panels
from eval.shift_probe import CFG


def opponent() -> tuple:
    key = CFG["followup_opponent"]
    name, k, _, theta = next(s for s in panels()["attacks"][0] if s[0] == key)
    return name, k, CFG["followup"], theta


def run():
    spec = opponent()
    n, workers = CFG["followup_pairs"], CFG["workers"]
    if n % EP:
        raise ValueError("use complete sessions")
    cuts = [n // EP * i // workers * EP for i in range(workers + 1)]
    with ProcessPoolExecutor(workers) as pool:
        jobs = [
            pool.submit(simulate, spec, FULL, cuts[i], cuts[i + 1])
            for i in range(workers)
        ]
        scores = np.concatenate([job.result()[0] for job in jobs], axis=1)
    summarise("shift-followup", scores[None], [spec[0]], LABELS)
    print((ROOT / "shift-followup.csv").read_text())


if __name__ == "__main__":
    run()
