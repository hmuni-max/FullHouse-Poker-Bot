"""Restricted local CFR+ tree with public raises and a shared hero response."""

import numpy as np

from abstraction.cards import K, actions
from cfr.core import policy, update
from cfr.history import START, advance, index
from cfr.holdem import WIDTH, key
from engine import STACK, State, jit, limits, step
from settings import C

D = C["deep"]
MIX = D["mix"]
PRIOR = C["solve"]["prior"]
LEAF_MIX = D["leaf_mix"]
FRAC = D["response_fraction"]
ANCHOR = D["response_prior"]
WORLDS = D["worlds"]
IT = D["iterations"]


@jit
def response(s: State, x: int) -> int:
    """One representative legal re-raise, or a bet after a first check."""
    child, _ = step(s, x, STACK)
    if child[3] != s[3]:
        return 0
    lo = limits(child)[1]
    high = max(child[0], child[1])
    return min(STACK, max(lo, high + int(2 * high * FRAC + 0.5))) if lo else 0


@jit
def solve(s, base, avg, data, hero, it, rich=None, h=START):
    """Villain sees its own bucket. Hero shares one reply across all buckets."""
    xs = actions(s)
    high = max(s[0], s[1])
    total = data[:, 0].sum()
    own = base * PRIOR
    sums = np.zeros(WIDTH)
    opp = np.zeros((WIDTH, K, 3))
    reply = np.zeros((WIDTH, 2))
    sizes = np.zeros(WIDTH, np.int64)
    for j, x in enumerate(xs):
        if x < 0:
            continue
        sizes[j] = response(s, x)
        child, _ = step(s, x, STACK)
        if child[3] != s[3]:
            continue
        child_h = advance(s, h, x, child)
        opts = actions(child)
        for k in range(K):
            if not data[k, 0]:
                continue
            row = avg[key(child, k)] if rich is None else rich[index(child, child_h, k)]
            w = policy(row, opts)
            opp[j, k, 0] = PRIOR * w[0]
            opp[j, k, 1] = PRIOR * w[1]
            opp[j, k, 2] = PRIOR * w[2:].sum()
        if sizes[j]:
            facing, _ = step(child, sizes[j], STACK)
            facing_h = advance(child, child_h, sizes[j], facing)
            row = (
                avg[key(facing, hero)]
                if rich is None
                else rich[index(facing, facing_h, hero)]
            )
            f = policy(row, actions(facing))[0]
            reply[j, 0] = f * PRIOR
            reply[j, 1] = (1 - f) * PRIOR
    initial = opp.copy()
    for i in range(1, it + 1):
        w = policy(own, xs)
        sums += w * i
        values = np.zeros(WIDTH)
        for j, x in enumerate(xs):
            if x == -2:
                continue
            if x == -1:
                values[j] = -s[s[2]] / 2
                continue
            paid = max(high, x)
            size = sizes[j]
            # Calling or checking back advances the street with no further reply.
            if not x and not size:
                values[j] = (
                    high / 2 * (data[:, 1].sum() + LEAF_MIX * data[:, 2].sum()) / total
                )
                continue
            denom = reply[j, 0] + reply[j, 1]
            defend = reply[j, 1] / denom if denom else 0.5
            diff = 0.0
            for k in range(K):
                mass, net, delta = data[k, 0], data[k, 1], data[k, 2]
                if not mass:
                    continue
                prob = mass / total
                fold = high / 2
                call = (
                    paid
                    / 2
                    * (net + LEAF_MIX * delta * (STACK - paid) / (STACK - high))
                    / mass
                    if paid < STACK
                    else paid / 2 * net / mass
                )
                caught = size / 2 * net / mass
                giveup = -paid / 2
                raised = defend * caught + (1 - defend) * giveup
                a, b, c = opp[j, k, 0], opp[j, k, 1], opp[j, k, 2]
                z = a + b + c
                if z <= 0:
                    a, b, c = int(x > 0), 1.0, int(size > 0)
                    z = a + b + c
                f = (1 - ANCHOR) * a / z + ANCHOR * initial[j, k, 0] / PRIOR
                r = (1 - ANCHOR) * c / z + ANCHOR * initial[j, k, 2] / PRIOR
                ev = f * fold + (1 - f - r) * call + r * raised
                values[j] += prob * ev
                diff += prob * r * (caught - giveup)
                if x > 0:
                    opp[j, k, 0] = max(0.0, opp[j, k, 0] + w[j] * (ev - fold))
                opp[j, k, 1] = max(0.0, opp[j, k, 1] + w[j] * (ev - call))
                if size:
                    opp[j, k, 2] = max(0.0, opp[j, k, 2] + w[j] * (ev - raised))
            if size:
                reply[j, 0] = max(0.0, reply[j, 0] - defend * diff)
                reply[j, 1] = max(0.0, reply[j, 1] + (1 - defend) * diff)
        update(own, w, values, xs)
    return (1 - MIX) * base + MIX * sums / sums.sum()
