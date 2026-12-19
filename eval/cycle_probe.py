"""Profile V12 under repeated changes of opponent strategy."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import CATCH, CYCLE, EP, GUARD, SHIFT, value_phase
from eval.live_ladder import summarise
from eval.match import report
from eval.predictive import simulate
from settings import C

CFG = C["cycle"]


def winners(seed: int) -> list:
    with np.load(ROOT / "cycle-agents.npz") as f:
        return [
            (f"v12-response-{i}", CYCLE, seed, t) for i, t in enumerate(f["agents"])
        ]


def mask(theta: np.ndarray) -> np.ndarray:
    """Mark value-oriented pairs independently of observed play."""
    return np.array([value_phase(theta, i / EP) for i in range(EP)], dtype=bool)


def phases(key: str, specs: list, values: np.ndarray, labels: tuple) -> None:
    with (ROOT / f"cycle-{key}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            (
                "opponent",
                "phase",
                "pairs_per_session",
                "policy",
                "bb100",
                "low95",
                "high95",
            )
        )
        for spec, x in zip(specs, values, strict=True):
            value = mask(spec[3])
            for name, select in (("bluff", ~value), ("value", value)):
                means = x.reshape(len(x), -1, EP)[:, :, select].mean(2)
                for label, y in zip(
                    (*labels, "gain"), (*means, means[1] - means[0]), strict=True
                ):
                    w.writerow((spec[0], name, select.sum(), label, *report(y)))


def evaluate(specs: list, modes: tuple, n: int, key: str, labels: tuple) -> np.ndarray:
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        jobs = [pool.submit(simulate, s, modes, 0, n) for s in specs]
        scores = []
        for spec, job in zip(specs, jobs, strict=True):
            a = job.result()[0]
            scores.append(a)
            x, y = a[:2].reshape(2, -1, EP).mean(2)
            print(spec[0], report(x), report(y), report(y - x), flush=True)
    data = np.array(scores)
    summarise("cycle-" + key, data, [s[0] for s in specs], labels)
    return data


if __name__ == "__main__":
    specs = winners(CFG["diagnostic"])
    labels = ("v10", "v12", "v11")
    data = evaluate(
        specs, (GUARD, SHIFT, CATCH), CFG["diagnostic_pairs"], "diagnostic", labels
    )
    phases("diagnosis", specs, data, labels)
