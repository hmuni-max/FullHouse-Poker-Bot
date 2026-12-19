"""Evaluate the probe response policy on development and check deals."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from eval.ambush_probe import CFG, winners
from eval.cycle import panels
from eval.cycle_more import holdout
from eval.live import EP, PROBE, RESIZE, RESPOND
from eval.live_ladder import summarise
from eval.match import report
from eval.predictive import simulate

FULL = (PROBE, RESPOND)
LABELS = ("v13", "v14", "blueprint", "solve")


def selection(key: str) -> list:
    seed = CFG[key]
    older = holdout() + panels()["attacks"][0][:18]
    return winners(seed) + [(name, k, seed, t) for name, k, _, t in older]


def evaluate(
    specs: list,
    modes: tuple,
    n: int,
    key: str,
    labels: tuple,
    workers: int = CFG["workers"],
):
    with ProcessPoolExecutor(workers) as pool:
        jobs = [pool.submit(simulate, s, modes, 0, n) for s in specs]
        scores = []
        for spec, job in zip(specs, jobs, strict=True):
            a = job.result()[0]
            scores.append(a)
            x, y = a[:2].reshape(2, -1, EP).mean(2)
            print(spec[0], np.round(a.mean(1) * 100, 2), report(y - x), flush=True)
    summarise("ambush-" + key, np.array(scores), [s[0] for s in specs], labels)


if __name__ == "__main__":
    if "--check" in sys.argv:
        evaluate(selection("check"), FULL, CFG["check_pairs"], "check", LABELS[:2])
    else:
        evaluate(
            selection("dev"),
            (*FULL, RESIZE),
            CFG["dev_pairs"],
            "dev",
            (*LABELS[:2], "resize"),
        )
