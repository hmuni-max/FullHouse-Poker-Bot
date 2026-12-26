"""Fresh paired, clustered tests. Freeze updates until both duplicate legs end."""

import csv
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from abstraction.cards import actions
from bots.base import baseline
from bots.legacy import IT, WORLDS, resolve, worlds
from bots.model import adjust, record
from bots.ranges import AGGRESSOR, line, track
from bots.v3 import decide, use_legacy
from cfr.core import choose, policy
from cfr.history import PATH
from cfr.holdem import ROOT, classify, key
from engine import INITIAL, STACK, deal, jit, limits, payoff, step
from eval.adaptive import ARMS, SCALE, adapt, arm, observe
from eval.compare import assets
from eval.ladder import NAMES, E, play
from eval.match import report
from settings import C

G = C["generalisation"]
OPP = NAMES + ("tracker", "bandit")
LABELS = ("old-blueprint", "new-blueprint", "new-solve", "old-full", "new-full")
EP = G["episode_pairs"]


@jit
def leg(
    d,
    seat,
    k,
    m,
    avg,
    c,
    eq,
    bands,
    table,
    rich,
    stats,
    counts,
    style,
    delta,
    seen_hero,
):
    s = INITIAL
    a = line()
    ids = np.full(4, -1)
    seen = np.zeros(4, np.int64)
    legacy = m >= 3 and use_legacy(stats)
    cbet = False
    while s[3] < 4:
        p, r = s[2], s[3]
        if p == seat:
            if ids[r] < 0:
                ids[r] = classify(d, p, r, c)
            opts = actions(s)
            if legacy:
                w = policy_legacy(s, d, avg, c, eq, stats, a, ids[r])
            elif m == 0 or m == 3:
                w = decide(
                    s, d, a, ids[r], avg, c, eq, bands, table, stats, 0 if m == 0 else 2
                )
            else:
                w = decide(
                    s,
                    d,
                    a,
                    ids[r],
                    avg,
                    c,
                    eq,
                    bands,
                    table,
                    stats,
                    0 if m == 1 else (1 if m == 2 else 2),
                    rich,
                )
            x = opts[choose(w)]
            if k >= 5:
                observe(seen_hero, s, x)
        else:
            if k < 5:
                x = baseline(s, d, k)
            else:
                x = adapt(s, d, eq, counts, style)
                record(delta, seen, s, x, cbet)
        track(a, s, x, seat)
        cbet = r == 1 and p == int(a[0, AGGRESSOR]) - 1 and not limits(s)[0] and x > 0
        s, _ = step(s, x, STACK)
    return payoff(s, d) * (1 - 2 * seat)


@jit
def policy_legacy(s, d, avg, c, eq, stats, a, b):
    from_line_raiser = int(a[0, AGGRESSOR]) - 1
    w = policy(avg[key(s, b)], actions(s))
    if s[3]:
        w = resolve(s, w, avg, worlds(s, d, c, WORLDS), IT)
    return adjust(w, s, d, eq, stats, from_line_raiser)


@jit
def batch(start, n, k, seed, pilot, cal, avg, c, eq, bands, table, rich):
    initial = np.zeros((4, 2))
    if k < 5:
        for i in range(cal):
            play(deal(pilot + i), i % 2, k, 1, avg, c, eq, initial, True)
    out = np.empty((5, n))
    routing = np.zeros(5)
    for m in range(5):
        stats = initial.copy()
        counts = np.zeros((4, 4))
        rewards = np.zeros((len(ARMS), 2))
        for i in range(n):
            if k >= 5 and (start + i) % EP == 0:
                stats[:] = 0.0
                counts[:] = 0.0
                rewards[:] = 0.0
            style = arm(rewards) if k == 6 else -1
            d = deal(seed + start + i)
            delta = np.zeros((4, 2))
            seen = np.zeros((4, 4))
            if m >= 3 and use_legacy(stats):
                routing[m] += 1
            net = 0.0
            for seat in range(2):
                net += (
                    leg(
                        d,
                        seat,
                        k,
                        m,
                        avg,
                        c,
                        eq,
                        bands,
                        table,
                        rich,
                        stats,
                        counts,
                        style,
                        delta,
                        seen,
                    )
                    / 2
                )
            out[m, i] = net
            if k >= 5:
                stats += delta
                counts += seen
                if k == 6:
                    rewards[style, 0] += 1
                    rewards[style, 1] += np.tanh(-net / SCALE)
    return out, routing


def task(args: tuple) -> tuple:
    k, start, n = args
    t = time.perf_counter()
    seed = G["seed"] if k < 5 else G["adaptive_seed"] + (k - 5) * G["episodes"] * EP
    x, r = batch(
        start, n, k, seed, G["pilot"], E["pilot"], *assets(), np.load(PATH)["avg"]
    )
    print(OPP[k], start, n, round(time.perf_counter() - t, 2), flush=True)
    return k, start, x, r


def rows(k: int, x: np.ndarray) -> list:
    labels = LABELS + ("blueprint-gain", "full-gain", "solve-gain", "model-gain")
    y = x if k < 5 else x.reshape(5, -1, EP).mean(2)
    return [
        (OPP[k], label, len(y[0]), *report(v))
        for label, v in zip(
            labels, (*y, y[1] - y[0], y[4] - y[3], y[2] - y[1], y[4] - y[2])
        )
    ]


def run() -> None:
    w = E["workers"]
    n = E["pairs"]
    if n != EP * G["episodes"]:
        raise ValueError("equal pair counts required")
    scores = np.empty((len(OPP), 5, n))
    routing = np.zeros((len(OPP), 5))
    jobs = []
    for k in (1, 5, 6, 4, 3, 0, 2):
        for j in range(w):
            start = (G["episodes"] * j // w) * EP
            stop = (G["episodes"] * (j + 1) // w) * EP
            jobs.append((k, start, stop - start))
    with ProcessPoolExecutor(w) as pool:
        for job in as_completed([pool.submit(task, z) for z in jobs]):
            k, start, x, r = job.result()
            scores[k, :, start : start + x.shape[1]] = x
            routing[k] += r
    np.savez_compressed(ROOT / "generalisation.npz", scores=scores, routing=routing)
    with open(ROOT / "generalisation.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("opponent", "variant", "units", "bb100", "low95", "high95"))
        for k, x in enumerate(scores):
            writer.writerows(rows(k, x))


if __name__ == "__main__":
    run()
