"""Paired third vs fourth blueprint duel and independently learned responses."""

import csv
import sys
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
    i, j, prefix, reuse = task
    config = G if prefix == "arena" else G | C["live"]
    models = targets()
    c = np.load(ROOT / "cards.npz")["centers"]
    fixed = models[i]
    if reuse:
        reply = np.load(ROOT / f"{prefix}-br-{i}-{j}.npz")["avg"]
    else:
        reg, reply = block(
            config["probe_train"] + j, G["steps"], 0, np.zeros_like(fixed), c, fixed
        )
        missing = reply.sum(1) == 0
        reply[missing] = reg[missing]
        np.savez_compressed(ROOT / f"{prefix}-br-{i}-{j}.npz", avg=reply)
    scores = np.array(
        [
            score(config["probe_seed"], G["probe_pairs"], target, reply, c)
            for target in models
        ]
    )
    print(task, report(scores[0]), report(scores[1]), flush=True)
    return scores


if __name__ == "__main__":
    prefix = "live" if "--fresh" in sys.argv else "arena"
    config = G if prefix == "arena" else G | C["live"]
    jobs = [(i, j) for i in range(2) for j in range(G["responses"])]
    with ProcessPoolExecutor(C["evaluation"]["workers"]) as pool:
        x = np.array(
            list(
                pool.map(
                    run, [(i, j, prefix, "--rescore" in sys.argv) for i, j in jobs]
                )
            )
        ).reshape(2, G["responses"], 2, -1)
    duel = score(
        config["duel_seed"],
        G["probe_pairs"],
        *targets(),
        np.load(ROOT / "cards.npz")["centers"],
    )
    np.savez_compressed(ROOT / f"{prefix}-probes.npz", scores=x, duel=duel)
    a, b = x[0, :, 0].mean(0), x[1, :, 1].mean(0)
    with open(ROOT / f"{prefix}-probes.csv", "w", newline="") as f:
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
