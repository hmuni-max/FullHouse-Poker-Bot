"""Replay the final guarded bot on matched cards and an independent ladder."""

import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_main import panels
from eval.ambush_probe import CFG
from eval.counter14 import opponents
from eval.live import EP, FINAL, PROBE
from eval.live_ladder import N, summarise
from eval.predictive import simulate

F = CFG["final"]
LABELS = ("v13", "v14c", "v14b", "v14", "blueprint", "solve")


def suites():
    old = panels()
    out = {}
    ladder, _, n = old["ladder"]
    out["fresh"] = (
        [(name, k, F["ladder"] + i * n, t) for i, (name, k, _, t) in enumerate(ladder)],
        (PROBE, FINAL),
        n,
    )
    for key in ("confirmation", "unseen"):
        out[key] = (opponents(key), (FINAL,), N)
    for key in ("ladder", "attacks", "controls", "sweep"):
        specs, _, n = old[key]
        out[key] = (specs, (FINAL,), n)
    return out


def play():
    workers = F["workers"]
    with ProcessPoolExecutor(workers) as pool:
        for key, (specs, modes, n) in suites().items():
            scores = np.empty((len(specs), len(modes), n))
            jobs = {}
            pending = [workers] * len(specs)
            for i, spec in enumerate(specs):
                for j in range(workers):
                    start = n // EP * j // workers * EP
                    end = n // EP * (j + 1) // workers * EP
                    jobs[pool.submit(simulate, spec, modes, start, end)] = i, start, end
            for job in as_completed(jobs):
                i, start, end = jobs[job]
                scores[i, :, start:end] = job.result()[0]
                pending[i] -= 1
                if not pending[i]:
                    print(
                        key,
                        specs[i][0],
                        np.round(100 * scores[i].mean(1), 2),
                        flush=True,
                    )
            np.savez_compressed(ROOT / f"ambush-guarded-{key}.npz", scores=scores)


def combine():
    for key, (specs, modes, n) in suites().items():
        with np.load(ROOT / f"ambush-guarded-{key}.npz") as f:
            scores = f["scores"]
        if scores.shape != (len(specs), len(modes), n) or not np.isfinite(scores).all():
            raise ValueError("incomplete duplicate panel")
        if key != "fresh":
            with np.load(ROOT / f"ambush-counter-{key}.npz") as f:
                old = f["scores"]
            scores = np.concatenate([old[:, :1], scores, old[:, 1:]], axis=1)
        summarise("ambush-final-" + key, scores, [s[0] for s in specs], LABELS)


if __name__ == "__main__":
    if "--combine" in sys.argv:
        combine()
    else:
        play()
