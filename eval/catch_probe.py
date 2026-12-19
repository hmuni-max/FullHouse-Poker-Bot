"""Compare V9 and V10 against the live V10 search winners."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP, GUARD, HUNTER, WIDE
from eval.live_ladder import summarise
from eval.match import report
from eval.predictive import simulate
from settings import C

CFG = C["catch"]


def winners(seed: int) -> list:
    with np.load(ROOT / "catch-agents.npz") as f:
        return [
            (f"v10-response-{i}", HUNTER, seed, t) for i, t in enumerate(f["agents"])
        ]


def evaluate(specs, modes, n, name, labels):
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        jobs = [pool.submit(simulate, s, modes, 0, n) for s in specs]
        scores = []
        for spec, job in zip(specs, jobs):
            x = job.result()[0]
            scores.append(x)
            a, b = x.reshape(2, -1, EP).mean(2)
            print(spec[0], report(a), report(b), report(b - a), flush=True)
    summarise(name, np.array(scores), [s[0] for s in specs], labels)


if __name__ == "__main__":
    evaluate(
        winners(CFG["diagnostic"]),
        (WIDE, GUARD),
        CFG["diagnostic_pairs"],
        "catch-diagnostic",
        ("v9", "v10"),
    )
