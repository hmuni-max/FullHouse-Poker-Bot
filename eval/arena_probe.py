"""Paired third vs fourth blueprint duel and independently learned responses."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.arena import DEST
from cfr.history import PATH, block
from cfr.holdem import ROOT
from eval.match import report
from eval.probes import score
from settings import C

G = C["generalisation"] | C["v4"]


def targets():
    return np.load(PATH)["avg"], np.load(DEST)["avg"]


def run(task: tuple) -> np.ndarray:
    i, j = task
    models = targets()
    c = np.load(ROOT / "cards.npz")["centers"]
    fixed = models[i]
    reg, reply = block(
        G["probe_train"] + j, G["steps"], 0, np.zeros_like(fixed), c, fixed
    )
    missing = reply.sum(1) == 0
    reply[missing] = reg[missing]
    np.savez_compressed(ROOT / f"arena-br-{i}-{j}.npz", avg=reply)
    scores = np.array(
        [
            score(G["probe_seed"], G["probe_pairs"], target, reply, c)
            for target in models
        ]
    )
    print(task, report(scores[0]), report(scores[1]), flush=True)
    return scores


if __name__ == "__main__":
    jobs = [(i, j) for i in range(2) for j in range(G["responses"])]
    with ProcessPoolExecutor(C["evaluation"]["workers"]) as pool:
        x = np.array(list(pool.map(run, jobs))).reshape(2, G["responses"], 2, -1)
    duel = score(
        G["duel_seed"],
        G["probe_pairs"],
        *targets(),
        np.load(ROOT / "cards.npz")["centers"],
    )
    np.savez_compressed(ROOT / "arena-probes.npz", scores=x, duel=duel)
    a, b = x[0, :, 0].mean(0), x[1, :, 1].mean(0)
    with open(ROOT / "arena-probes.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            (
                "trained_against",
                "replicate",
                "tested_against",
                "bb100",
                "low95",
                "high95",
            )
        )
        for i, j in jobs:
            for k in range(2):
                writer.writerow((i + 3, j, k + 3, *report(x[i, j, k])))
        for name, y in (
            ("v3", a),
            ("v4", b),
            ("v4-v3", b - a),
            ("duel-v4-vs-v3", duel),
        ):
            writer.writerow(("summary", "mean", name, *report(y)))
            print(name, report(y))
