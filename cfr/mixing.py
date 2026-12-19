"""Train intra-match opening mixtures against V16 or the V17 candidate."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from cfr.live_response import fit
from cfr.opening import settings as original
from eval.live import CONTEXT, RELATIVE
from settings import C

CFG = C["mixing"]


def settings(second=False):
    search = original(False)["search"]
    with np.load(ROOT / "opening-response.npz") as f:
        starts = f["agents"][CFG["start_ids"]]
    for i, name in enumerate(("low", "high")):
        search[name][39] = CFG["frequency"][i]
        search[name] = search[name] + CFG[name]
    search["initial"] = np.clip(
        np.c_[starts, CFG["extra"]], search["low"], search["high"]
    ).tolist()
    return {
        "train": CFG["retrain" if second else "train"],
        "validation": CFG["revalidate" if second else "validation"],
        "search": search,
    }


def train(second=False):
    cfg = settings(second)
    mode = RELATIVE if second else CONTEXT
    jobs = [(mode, i, False, cfg) for i in range(len(cfg["search"]["initial"]))]
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        agents, validation, trace, archive = map(np.asarray, zip(*pool.map(fit, jobs)))
    np.savez_compressed(
        ROOT / ("mix-response.npz" if second else "mix-agents.npz"),
        target=mode,
        agents=agents,
        validation=validation,
        trace=trace,
        archive=archive,
    )


if __name__ == "__main__":
    train("--retrain" in sys.argv)
