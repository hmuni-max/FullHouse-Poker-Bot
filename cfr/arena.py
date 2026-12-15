"""Alternating adversarial self-play against a population of frozen responses."""

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.history import PATH, worker
from cfr.holdem import ROOT
from settings import C

A = C["arena"]
DEST = ROOT / "arena.npz"


def norm(x: np.ndarray, default: np.ndarray) -> np.ndarray:
    """Normalize reached information sets and back off elsewhere."""
    z = x.sum(1, keepdims=True)
    return np.divide(x, z, out=default.copy(), where=z > 0)


def train(resume: bool = False) -> None:
    centers = np.load(ROOT / "cards.npz")["centers"]
    avg = np.load(PATH)["avg"]
    original = norm(avg, np.zeros_like(avg))
    champion = original.copy()
    pool_mean = original.copy()
    start = 0
    if resume:
        f = np.load(DEST)
        champion, pool_mean, start = f["avg"], f["pool"], int(f["epoch"])
    workers, n = A["workers"], A["steps"]
    with ProcessPoolExecutor(workers) as pool:
        for epoch in range(start, A["epochs"]):
            t = time.perf_counter()
            seed = A["seed"] + 2 * epoch * workers
            # Each seat learns to exploit the frozen champion from the same public keys.
            attacks = list(
                pool.map(
                    worker,
                    [
                        (seed + i, n, 0, A["prior"] * original, centers, champion)
                        for i in range(workers)
                    ],
                )
            )
            adversary = norm(sum(x[1] for x in attacks), champion)
            pool_mean += (adversary - pool_mean) / (epoch + 1)
            # Fit a counter against a behavioral mixture of self and historical responses.
            adversarial = (1 - A["attack"]) * champion + A["attack"] * pool_mean
            counters = list(
                pool.map(
                    worker,
                    [
                        (
                            seed + workers + i,
                            n,
                            0,
                            A["prior"] * champion,
                            centers,
                            adversarial,
                        )
                        for i in range(workers)
                    ],
                )
            )
            counter = norm(sum(x[1] for x in counters), champion)
            champion += (counter - champion) * A["update"]
            tmp = DEST.with_suffix(".tmp.npz")
            np.savez_compressed(tmp, avg=champion, pool=pool_mean, epoch=epoch + 1)
            tmp.replace(DEST)
            print(
                "round",
                epoch + 1,
                "iterations",
                (epoch + 1) * 2 * workers * n,
                "mean row shift",
                np.abs(champion - original).sum()
                / 2
                / np.count_nonzero(champion.sum(1)),
                "seconds",
                time.perf_counter() - t,
                flush=True,
            )


if __name__ == "__main__":
    train("--resume" in sys.argv)
