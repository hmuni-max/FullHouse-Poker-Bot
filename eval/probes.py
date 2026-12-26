"""Train unilateral responding strategies and test on disjoint duplicate deals."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from abstraction.cards import actions
from cfr.core import choose, policy
from cfr.history import PATH, START, advance, block, expand, index
from cfr.holdem import ROOT, classify
from engine import INITIAL, STACK, deal, jit, payoff, step
from eval.match import report
from settings import C

G = C["generalisation"]


@jit
def score(seed, n, fixed, response, c):
    out = np.zeros(n)
    for i in range(n):
        d = deal(seed + i)
        for seat in range(2):
            s = INITIAL
            h = START
            ids = np.full((2, 4), -1)
            while s[3] != 4:
                p, r = s[2], s[3]
                if ids[p, r] < 0:
                    ids[p, r] = classify(d, p, r, c)
                row = index(s, h, ids[p, r])
                xs = actions(s)
                w = policy(response[row] if p == seat else fixed[row], xs)
                x = xs[choose(w)]
                child, _ = step(s, x, STACK)
                h = advance(s, h, x, child)
                s = child
            out[i] += payoff(s, d) * (1 - 2 * seat) / 2
    return out


def targets() -> tuple:
    return expand(np.load(ROOT / "blueprint.npz")["avg"]), np.load(PATH)["avg"]


def fit(task: tuple) -> np.ndarray:
    """Both targets receive the same search budget and responder information."""
    target, rep = task
    c = np.load(ROOT / "cards.npz")["centers"]
    fixed = targets()[target]
    reg, avg = block(
        G["probe_train"] + rep, G["steps"], 0, np.zeros_like(fixed), c, fixed
    )
    # Unreached rows fall back to the final responding regrets.
    missing = avg.sum(1) == 0
    avg[missing] = reg[missing]
    np.savez_compressed(ROOT / f"response-{target}-{rep}.npz", avg=avg)
    return avg


def evaluate(task: tuple) -> np.ndarray:
    i, j = task
    c = np.load(ROOT / "cards.npz")["centers"]
    path = ROOT / f"response-{i}-{j}.npz"
    avg = np.load(path)["avg"]
    x = np.array(
        [score(G["probe_seed"], G["probe_pairs"], f, avg, c) for f in targets()]
    )
    print(
        "trained against",
        i,
        "replicate",
        j,
        "old/new",
        report(x[0]),
        report(x[1]),
        flush=True,
    )
    return x


def run() -> None:
    jobs = [(i, j) for i in range(2) for j in range(G["responses"])]
    with ProcessPoolExecutor(C["evaluation"]["workers"]) as pool:
        for _ in pool.map(train_one, jobs):
            pass
        x = np.array(list(pool.map(evaluate, jobs))).reshape(2, G["responses"], 2, -1)
    np.savez_compressed(ROOT / "probes.npz", scores=x)
    a, b = x[0, :, 0].mean(0), x[1, :, 1].mean(0)
    with open(ROOT / "probes.csv", "w", newline="") as f:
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
                writer.writerow((i, j, k, *report(x[i, j, k])))
        for name, y in (("old", a), ("new", b), ("new-old", b - a)):
            writer.writerow(("matched", "mean", name, *report(y)))
            print(name, report(y))


def train_one(task: tuple) -> None:
    fit(task)
    print("trained", task, flush=True)


if __name__ == "__main__":
    run()
