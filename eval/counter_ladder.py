"""Replay V14b and compare with V13 and the prototype on identical deals."""

from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_main import panels
from eval.counter14 import CONF, LABELS
from eval.live import COUNTER, EP
from eval.live_ladder import summarise
from eval.predictive import simulate


def play():
    """Run every V14b hand. The earlier policies already played these cards."""
    with ProcessPoolExecutor(CONF["workers"]) as pool:
        for key, (specs, _, n) in panels().items():
            workers = CONF["workers"]
            scores = np.empty((len(specs), n))
            jobs = {}
            pending = [workers] * len(specs)
            for i, spec in enumerate(specs):
                for j in range(workers):
                    start = n // EP * j // workers * EP
                    end = n // EP * (j + 1) // workers * EP
                    jobs[pool.submit(simulate, spec, (COUNTER,), start, end)] = (
                        i,
                        start,
                        end,
                    )
            for job in as_completed(jobs):
                i, start, end = jobs[job]
                scores[i, start:end] = job.result()[0][0]
                pending[i] -= 1
                if not pending[i]:
                    print(
                        key, specs[i][0], round(100 * scores[i].mean(), 2), flush=True
                    )
            np.savez_compressed(ROOT / f"ambush-replay-{key}.npz", scores=scores)


def combine():
    for key, (specs, _, n) in panels().items():
        with np.load(ROOT / f"ambush-replay-{key}.npz") as f:
            new = f["scores"]
        with np.load(ROOT / f"ambush-{key}.npz") as f:
            old = f["scores"]
        if new.shape != (len(specs), n) or not np.isfinite(new).all():
            raise ValueError("incomplete duplicate panel")
        scores = np.concatenate([old[:, :1], new[:, None], old[:, 1:]], axis=1)
        summarise(
            "ambush-counter-" + key,
            scores,
            [s[0] for s in specs],
            (*LABELS, "blueprint", "solve"),
        )


if __name__ == "__main__":
    import sys

    if "--combine" in sys.argv:
        combine()
    else:
        play()
