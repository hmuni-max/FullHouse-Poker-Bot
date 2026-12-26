"""Common duplicate-hand kernel for static, adaptive and restricted evaluation."""

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from abstraction.cards import actions
from bots.base import baseline
from bots.conditioning import capture, profile
from bots.legacy import IT, WORLDS, resolve, worlds
from bots.model import record
from bots.ranges import AGGRESSOR, line, track
from bots.v3 import decide, use_legacy
from bots.v4 import strategy
from cfr.arena import DEST
from cfr.core import choose, policy
from cfr.history import PATH
from cfr.holdem import ROOT, classify, key
from engine import INITIAL, STACK, deal, jit, limits, payoff, step
from eval.adaptive import ARMS, SCALE, adapt, arm, observe
from eval.compare import assets
from eval.generalise import EP, OPP, E, policy_legacy
from eval.match import report
from eval.restricted import respond
from settings import C

G = C["generalisation"] | C["v4"]
LABELS = (
    "v3-blueprint",
    "v4-blueprint",
    "v4-solve",
    "v3-full",
    "v4-full",
    "range-only",
)
RESPONSE = len(OPP)


def params() -> tuple:
    return (*assets(), np.load(PATH)["avg"], np.load(DEST)["avg"])


@jit
def hand(
    d,
    seat,
    k,
    m,
    avg,
    c,
    eq,
    bands,
    table,
    old,
    new,
    stats,
    hist,
    counts,
    style,
    delta,
    observations,
    sizes,
    online=False,
):
    """Only public events go into delta buffers. No mid-pair learning."""
    a = line()
    s = INITIAL
    seen = np.zeros(4, np.int64)
    ids = np.full(4, -1)
    cbet = False
    while s[3] < 4:
        p, r = s[2], s[3]
        if p == seat:
            if ids[r] < 0:
                ids[r] = classify(d, p, r, c)
            b = ids[r]
            opts = actions(s)
            if m < 0:
                w = policy(avg[key(s, b)], opts)
                if r:
                    w = resolve(s, w, avg, worlds(s, d, c, WORLDS), IT)
            elif m == 3:
                if use_legacy(stats):
                    w = policy_legacy(s, d, avg, c, eq, stats, a, b)
                else:
                    w = decide(s, d, a, b, avg, c, eq, bands, table, stats, 2, old)
            else:
                mode = 0 if m < 2 else (1 if m == 2 else 2)
                rich = old if m == 0 or m == 5 else new
                w = strategy(
                    s, d, a, b, avg, c, eq, bands, table, stats, hist, mode, rich
                )
            x = opts[choose(w)]
            if 5 <= k < RESPONSE:
                observe(observations, s, x)
        else:
            if k < 5:
                x = baseline(s, d, k)
            elif k == RESPONSE:
                x = respond(style, s, d, eq)
            else:
                x = adapt(s, d, eq, counts, style)
            if online or m < 0 or 5 <= k < RESPONSE:
                record(delta, seen, s, x, cbet)
                capture(sizes, s, x)
        track(a, s, x, seat)
        cbet = r == 1 and p == int(a[0, AGGRESSOR]) - 1 and not limits(s)[0] and x > 0
        s, _ = step(s, x, STACK)
    return payoff(s, d) * (1 - 2 * seat)


@jit
def pilot(k, style, seed, n, avg, c, eq, bands, table, old, new):
    stats = np.zeros((4, 2))
    hist = profile()
    counts = np.zeros((4, 4))
    for i in range(n):
        hand(
            deal(seed + i),
            i % 2,
            k,
            -1,
            avg,
            c,
            eq,
            bands,
            table,
            old,
            new,
            stats,
            hist,
            counts,
            style,
            stats,
            counts,
            hist,
        )
    return stats, hist


@jit
def pairs(
    k,
    m,
    seed,
    n,
    style,
    initial,
    initial_hist,
    avg,
    c,
    eq,
    bands,
    table,
    old,
    new,
    online=False,
):
    adaptive = online or 5 <= k < RESPONSE
    stats = initial.copy()
    hist = initial_hist.copy() if m >= 3 else profile()
    counts = np.zeros((4, 4))
    rewards = np.zeros((len(ARMS), 2))
    out = np.empty(n)
    for i in range(n):
        if adaptive and i % EP == 0:
            stats[:] = 0.0
            hist[:] = 0.0
            counts[:] = 0.0
            rewards[:] = 0.0
        if adaptive and not online:
            style = arm(rewards) if k == 6 else -1
        d = deal(seed + i)
        delta = np.zeros((4, 2))
        observations = np.zeros((4, 4))
        sizes = profile()
        net = 0.0
        for seat in range(2):
            net += (
                hand(
                    d,
                    seat,
                    k,
                    m,
                    avg,
                    c,
                    eq,
                    bands,
                    table,
                    old,
                    new,
                    stats,
                    hist,
                    counts,
                    style,
                    delta,
                    observations,
                    sizes,
                    online,
                )
                / 2
            )
        out[i] = net
        if adaptive:
            if m >= 3:
                stats += delta
                hist += sizes
            counts += observations
            if k == 6:
                rewards[style, 0] += 1
                rewards[style, 1] += np.tanh(-net / SCALE)
    return out


def dev(k: int, style: int = -1) -> None:
    args = params()
    init = pilot(k, style, G["dev_pilot"], E["pilot"], *args)
    print(
        "dev", k, style, "PFR", init[0][1], "open/raise", init[1][0, :, :2], flush=True
    )
    for m in (3, 5, 4):
        x = pairs(k, m, G["dev"], G["dev_n"], style, *init, *args)
        print(m, report(x), flush=True)


def task(job: tuple) -> tuple:
    k, start, n = job
    t = time.perf_counter()
    args = params()
    init = pilot(k, -1, G["pilot"], E["pilot"] if k < 5 else 0, *args)
    seed = (G["seed"] if k < 5 else G["adaptive_seed"] + (k - 5) * E["pairs"]) + start
    x = np.array([pairs(k, m, seed, n, -1, *init, *args) for m in range(len(LABELS))])
    print(OPP[k], start, n, round(time.perf_counter() - t, 2), flush=True)
    return k, start, x


def rows(k, x):
    labels = LABELS + (
        "blueprint-gain",
        "full-gain",
        "solve-gain",
        "model-gain",
        "range-gain",
        "selfplay-gain",
    )
    y = x if k < 5 else x.reshape(len(LABELS), -1, EP).mean(2)
    return [
        (OPP[k], label, len(y[0]), *report(v))
        for label, v in zip(
            labels,
            (
                *y,
                y[1] - y[0],
                y[4] - y[3],
                y[2] - y[1],
                y[4] - y[2],
                y[5] - y[3],
                y[4] - y[5],
            ),
        )
    ]


def run() -> None:
    w, n = E["workers"], E["pairs"]
    if n != G["episodes"] * EP:
        raise ValueError("session size mismatch")
    scores = np.empty((len(OPP), len(LABELS), n))
    jobs = []
    for k in (1, 5, 6, 4, 3, 0, 2):
        for j in range(w):
            start = G["episodes"] * j // w * EP
            stop = G["episodes"] * (j + 1) // w * EP
            jobs.append((k, start, stop - start))
    with ProcessPoolExecutor(w) as pool:
        for job in as_completed([pool.submit(task, z) for z in jobs]):
            k, start, x = job.result()
            scores[k, :, start : start + x.shape[1]] = x
    np.savez_compressed(ROOT / "arena-ladder.npz", scores=scores)
    with open(ROOT / "arena-ladder.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("opponent", "variant", "units", "bb100", "low95", "high95"))
        for k, x in enumerate(scores):
            writer.writerows(rows(k, x))


if __name__ == "__main__":
    if "--dev" in sys.argv:
        dev(RESPONSE, 5)
        for k in (0, 2, 3, 4, 1):
            dev(k)
    else:
        run()
