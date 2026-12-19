"""Measure the incremental effect of V9 on attacks trained against it."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from bots.wide import confidence
from cfr.holdem import ROOT
from eval.live import EP, PRESSURE, VARIABLE, WIDE, rollout
from eval.live_ladder import summarise
from eval.match import report
from eval.predictive import assets
from settings import C

CFG = C["guard"]


def winners(seed: int) -> list:
    """Remove zero padding before dispatching the two attack families."""
    with np.load(ROOT / "guard-agents.npz") as data:
        return [
            (f"v9-response-{i}", VARIABLE, seed, row[:length].copy())
            for i, (row, length) in enumerate(zip(data["agents"], data["lengths"]))
        ]


def compare(job: tuple) -> tuple:
    spec, modes, n = job
    name, k, start, theta = spec
    y = np.empty((len(modes), n))
    active = []
    for j, mode in enumerate(modes):
        for i in range(0, n, EP):
            x, _, hist, signal = rollout(k, mode, start + i, EP, -1, theta, *assets())
            y[j, i : i + EP] = x
            if mode == WIDE:
                active.append(confidence(hist, signal))
    a, b = y.reshape(len(modes), -1, EP).mean(2)
    print(
        name,
        report(a),
        report(b),
        report(b - a),
        "mean V9 end support",
        round(float(np.mean(active)), 3),
        flush=True,
    )
    return y, active


def evaluate(specs, modes, n, name, labels):
    with ProcessPoolExecutor(CFG["search"]["workers"]) as pool:
        results = list(pool.map(compare, [(s, modes, n) for s in specs]))
    scores, support = map(np.asarray, zip(*results))
    summarise(name, scores, [s[0] for s in specs], labels)
    np.save(ROOT / f"{name}-support.npy", support)


if __name__ == "__main__":
    evaluate(
        winners(CFG["diagnostic"]),
        (PRESSURE, WIDE),
        CFG["diagnostic_pairs"],
        "guard-diagnostic",
        ("v8", "v9"),
    )
