"""Isolate opponent learning with all other v5 decisions and deals held fixed."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP, params, session
from eval.live_ladder import NAMES, N, W, sources
from eval.match import report

# Variant 4 runs mode 2 and discards end-of-pair observations on the bot side.
FROZEN = 4


def prior_only(index: int) -> np.ndarray:
    kind, seed, theta = sources(index)
    return session(kind, FROZEN, seed, N, -1, theta, *params())[0]


def run():
    trained = np.load(ROOT / "live-attacks.npz")["scores"]
    unseen = np.load(ROOT / "live-ladder.npz")["scores"][-3:]
    updating = np.concatenate((unseen[:, 1], trained[:, 1]))
    indices = range(len(NAMES) - len(unseen), len(NAMES) + len(trained))
    with ProcessPoolExecutor(W) as pool:
        frozen = np.array(list(pool.map(prior_only, indices)))
    labels = NAMES[-3:] + tuple(
        f"trained-{j // 3 + 4}-{j % 3}" for j in range(len(trained))
    )
    np.savez_compressed(ROOT / "live-feedback.npz", frozen=frozen)
    with open(ROOT / "live-feedback.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("opponent", "policy", "bb100", "low95", "high95"))
        for name, a, b in zip(labels, frozen, updating):
            for label, values in (("frozen", a), ("updating", b), ("gain", b - a)):
                result = report(values.reshape(-1, EP).mean(1))
                writer.writerow((name, label, *result))
                print(name, label, result)


if __name__ == "__main__":
    run()
