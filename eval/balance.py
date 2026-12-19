"""Evaluate the selective response and join earlier scores by duplicate pair."""

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from eval.live import BALANCED, EP, FINAL
from eval.live_ladder import N, summarise
from eval.predictive import simulate
from eval.resilience import CFG, ROOT, attackers, panels
from eval.resilience_check import suites as more

B = CFG["balance"]
PREFIX = "resilience-final-"


def suites() -> dict:
    prior = panels()
    prior.update(more())
    order = (
        "confirm",
        "stress",
        "unseen",
        "replication",
        "ladder",
        "attacks",
        "sweep",
        "controls",
    )
    return {key: prior[key] for key in order}


def direct() -> list:
    return attackers(B["unseen"], "balance")


def play(key, specs, modes, n, workers):
    values = np.empty((len(specs), len(modes), n))
    jobs = {}
    pending = [workers] * len(specs)
    with ProcessPoolExecutor(workers) as pool:
        for i, spec in enumerate(specs):
            for part in range(workers):
                start = n // EP * part // workers * EP
                stop = n // EP * (part + 1) // workers * EP
                jobs[pool.submit(simulate, spec, modes, start, stop)] = i, start, stop
        for job in as_completed(jobs):
            i, start, stop = jobs[job]
            values[i, :, start:stop] = job.result()[0]
            pending[i] -= 1
            if not pending[i]:
                print(
                    key, specs[i][0], np.round(values[i].mean(1) * 100, 2), flush=True
                )
    return values


def combine():
    for key, (specs, _, n) in suites().items():
        with np.load(ROOT / f"resilience-{key}.npz") as f:
            old = f["scores"]
        with np.load(ROOT / f"resilience-replay-{key}.npz") as f:
            new = f["scores"]
        if new.shape != (len(specs), 1, n) or not np.isfinite(new).all():
            raise ValueError("incomplete scores")
        scores = np.concatenate([old[:, :1], new, old[:, 1:]], axis=1)
        labels = ("v14c", "v15b", "v15") + (
            ("v13",) if key == "confirm" else ("blueprint", "solve")
        )
        summarise(PREFIX + key, scores, [s[0] for s in specs], labels)


if __name__ == "__main__":
    if "--combine" in sys.argv:
        combine()
    elif "--direct" in sys.argv:
        group = direct()
        data = play("direct", group, (FINAL, BALANCED), N, B["workers"])
        summarise(PREFIX + "direct", data, [s[0] for s in group], ("v14c", "v15b"))
    else:
        for panel, (specs, _, n) in suites().items():
            data = play(panel, specs, (BALANCED,), n, CFG["workers"])
            np.savez_compressed(ROOT / f"resilience-replay-{panel}.npz", scores=data)
