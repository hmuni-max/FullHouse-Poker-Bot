"""Post-hoc holdout for the strongest V13 validation adversary."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.cycle import FULL, LABELS
from eval.cycle_more import holdout
from eval.cycle_probe import CFG
from eval.live import EP
from eval.live_ladder import summarise
from eval.predictive import simulate


def opponent() -> tuple:
    with np.load(ROOT / "cycle-response.npz") as f:
        index = int(f["validation"].max(axis=1).argmax())
    name, k, _, theta = holdout()[index]
    return name, k, CFG["reserve"], theta


def run():
    spec = opponent()
    n, workers = CFG["reserve_pairs"], CFG["workers"]
    if n % EP:
        raise ValueError("use complete sessions")
    cuts = [n // EP * i // workers * EP for i in range(workers + 1)]
    with ProcessPoolExecutor(workers) as pool:
        jobs = [
            pool.submit(simulate, spec, FULL, cuts[i], cuts[i + 1])
            for i in range(workers)
        ]
        scores = np.concatenate([job.result()[0] for job in jobs], axis=1)
    summarise("cycle-followup", scores[None], [spec[0]], LABELS)
    print((ROOT / "cycle-followup.csv").read_text())


if __name__ == "__main__":
    run()
