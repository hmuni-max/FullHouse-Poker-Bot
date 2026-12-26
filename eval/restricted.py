"""Select a restricted response on development deals and score on independent deals."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from abstraction.cards import actions, pre
from bots.base import baseline, equity
from bots.legacy import fast
from bots.model import record
from bots.ranges import AGGRESSOR, line, track
from bots.v3 import decide, use_legacy
from cfr.core import choose
from cfr.history import PATH
from cfr.holdem import ROOT, classify
from engine import INITIAL, STACK, deal, jit, limits, payoff, step
from eval.compare import assets
from eval.generalise import LABELS, E, policy_legacy
from eval.match import report
from settings import C

R = C["restricted"]
STYLES = np.array(R["styles"])
N = R["samples"]
MARGIN = R["margin"]
RERAISE = R["min_raise"]
TARGETS = (0, 1, 3, 4)


@jit
def respond(style, s, d, eq):
    if style < 2:
        return baseline(s, d, 3 + style)
    opening, defend, bet, call, size = STYLES[style - 2]
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    e = eq[pre(d[2 * p], d[2 * p + 1])] if not r else equity(d, p, r, N)
    threshold = bet if r else (opening if high == 2 else RERAISE)
    if lo and e >= threshold:
        return min(STACK, max(lo, high + int(2 * high * size + 0.5)))
    if not cost:
        return 0
    cutoff = call if r else (opening if high == 2 else defend)
    return -1 if e < max(cutoff, cost / (2 * high) + MARGIN) else 0


@jit
def play(d, seat, m, style, stats, avg, c, eq, bands, table, rich):
    s = INITIAL
    ids = np.full(4, -1)
    a = line()
    seen = np.zeros(4, np.int64)
    legacy = m >= 3 and use_legacy(stats)
    cbet = False
    while s[3] != 4:
        p, r = s[2], s[3]
        if p == seat:
            if m < 0:
                w = fast(s, d, avg, c, 1)
            else:
                if ids[r] < 0:
                    ids[r] = classify(d, p, r, c)
                if legacy:
                    w = policy_legacy(s, d, avg, c, eq, stats, a, ids[r])
                elif m == 0 or m == 3:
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
                        0 if m == 0 else 2,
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
                        0 if m == 1 else 2,
                        rich,
                    )
            x = actions(s)[choose(w)]
        else:
            x = respond(style, s, d, eq)
            if m < 0:
                record(stats, seen, s, x, cbet)
        track(a, s, x, seat)
        cbet = r == 1 and p == int(a[0, AGGRESSOR]) - 1 and not limits(s)[0] and x > 0
        s, _ = step(s, x, STACK)
    return payoff(s, d) * (2 * seat - 1)


@jit
def test(seed, n, m, style, stats, avg, c, eq, bands, table, rich):
    x = np.empty(n)
    for i in range(n):
        d = deal(seed + i)
        x[i] = (
            play(d, 0, m, style, stats, avg, c, eq, bands, table, rich)
            + play(d, 1, m, style, stats, avg, c, eq, bands, table, rich)
        ) / 2
    return x


@jit
def calibrate(seed, n, style, avg, c, eq, bands, table, rich):
    stats = np.zeros((4, 2))
    for i in range(n):
        play(deal(seed + i), i % 2, -1, style, stats, avg, c, eq, bands, table, rich)
    return stats


def run(m: int) -> tuple:
    args = (*assets(), np.load(PATH)["avg"])
    selection = []
    pilots = []
    for style in range(len(STYLES) + 2):
        stats = (
            calibrate(R["pilot_seed"], E["pilot"], style, *args)
            if m >= 3
            else np.zeros((4, 2))
        )
        pilots.append(stats)
        selection.append(
            test(
                R["selection_seed"], R["selection_pairs"], m, style, stats, *args
            ).mean()
            * 100
        )
    best = int(np.argmax(selection))
    print("selected", LABELS[m], best, selection, flush=True)
    x = test(R["test_seed"], E["pairs"], m, best, pilots[best], *args)
    print("held out", LABELS[m], report(x), flush=True)
    return x, selection, pilots


if __name__ == "__main__":
    with ProcessPoolExecutor(E["workers"]) as pool:
        res = list(pool.map(run, TARGETS))
    x, sel, pilots = map(np.array, zip(*res))
    np.savez_compressed(ROOT / "restricted.npz", scores=x, selection=sel, pilots=pilots)
    with open(ROOT / "restricted.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("target", "style", "response_bb100", "low95", "high95"))
        for i, m in enumerate(TARGETS):
            writer.writerow((LABELS[m], sel[i].argmax(), *report(x[i])))
        for name, y in (
            ("blueprint-change", x[1] - x[0]),
            ("full-change", x[3] - x[2]),
        ):
            writer.writerow((name, "paired", *report(y)))
