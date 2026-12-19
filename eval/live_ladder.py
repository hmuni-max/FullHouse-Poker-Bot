"""Full deployment test with cold starts and confidence intervals across sessions."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from cfr.holdem import ROOT
from eval.generalise import OPP, E
from eval.live import EP, LEARNED, L, params, session
from eval.match import report

NAMES = OPP + ("blocker", "switchback", "near-all-in")
KINDS = (0, 1, 2, 3, 4, 5, 6, 9, 10, 11)
POLICIES = ("v4", "v5", "blueprint", "solve")
N = E["pairs"]
W = E["workers"]


def frozen():
    return np.vstack(
        [np.load(ROOT / f"live-agents-{j}.npz")["agents"] for j in range(2)]
    )


def sources(i):
    if i < len(KINDS):
        return KINDS[i], L["ladder"] + i * N, np.zeros(16)
    return LEARNED, L["fresh"], frozen()[i - len(KINDS)]


def task(job):
    i, start, n = job
    k, seed, theta = sources(i)
    args = params()
    x = np.array(
        [
            session(k, m, seed + start, n, -1, theta, *args)[0]
            for m in range(2 if k == LEARNED else 4)
        ]
    )
    return i, start, x


def summarise(name, scores, labels, policy_names=POLICIES):
    with open(ROOT / f"{name}.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("opponent", "policy", "sessions", "bb100", "low95", "high95"))
        for opponent, x in zip(labels, scores):
            means = x.reshape(len(x), -1, EP).mean(2)
            for j, y in enumerate(means):
                writer.writerow((opponent, policy_names[j], len(y), *report(y)))
            writer.writerow(
                (opponent, "gain", len(means[0]), *report(means[1] - means[0]))
            )
    np.savez_compressed(ROOT / f"{name}.npz", scores=scores)


def run():
    assert N % EP == 0
    agents = frozen()
    trained = np.empty((len(agents), 2, N))
    ladder = np.empty((len(KINDS), 4, N))
    n_kinds = len(KINDS)
    names = NAMES + tuple(f"trained-{i // 3 + 4}-{i % 3}" for i in range(len(agents)))
    jobs = []
    for i in [*range(n_kinds, len(names)), 7, 8, 9, 1, 4, 5, 6, 3, 0, 2]:
        for j in range(W):
            start = N // EP * j // W * EP
            stop = N // EP * (j + 1) // W * EP
            jobs.append((i, start, stop - start))
    done = np.zeros(len(names), int)
    with ProcessPoolExecutor(W) as pool:
        for future in as_completed([pool.submit(task, job) for job in jobs]):
            i, start, x = future.result()
            target = ladder[i] if i < n_kinds else trained[i - n_kinds]
            target[:, start : start + x.shape[1]] = x
            done[i] += 1
            if done[i] == W:
                y = target.reshape(len(x), -1, EP).mean(2)
                print(
                    names[i],
                    report(y[0]),
                    report(y[1]),
                    report(y[1] - y[0]),
                    flush=True,
                )
            if i >= n_kinds and (done[n_kinds:] == W).all():
                summarise("live-attacks", trained, names[n_kinds:])
    summarise("live-ladder", ladder, NAMES)


if __name__ == "__main__":
    run()
