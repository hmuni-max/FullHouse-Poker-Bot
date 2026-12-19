"""Search over opening overbets up to the legal maximum, against a live bot."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from cfr.live_response import fit
from eval.live import BALANCED
from settings import C

CFG = C["opening"]


def settings(retrain: bool) -> dict:
    """Inherit the previous bounds except for opening frequency and size."""
    search = dict(C["resilience"]["balance"]["search"], initial=CFG["initial"])
    for j, key in enumerate(("low", "high")):
        search[key] = list(search[key])
        search[key][39:41] = (CFG["frequency"][j], CFG["range"][j])
    return {
        "search": search,
        "train": CFG["retrain" if retrain else "train"],
        "validation": CFG["revalidate" if retrain else "validation"],
    }


def train(retrain: bool = False) -> None:
    target = BALANCED
    if retrain:
        from eval.live import CONTEXT

        target = CONTEXT
    cfg = settings(retrain)
    jobs = [(target, i, False, cfg) for i in range(len(CFG["initial"]))]
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        winners, validation, trace, archive = map(np.asarray, zip(*pool.map(fit, jobs)))
    path = ROOT / ("opening-response.npz" if retrain else "opening-agents.npz")
    np.savez_compressed(
        path,
        agents=winners,
        validation=validation,
        trace=trace,
        archive=archive,
        target=target,
    )


if __name__ == "__main__":
    train("--retrain" in sys.argv)
