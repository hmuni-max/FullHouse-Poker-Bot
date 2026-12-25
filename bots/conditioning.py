"""Opponent-dependent likelihoods with separate open and re-raise opportunities."""

import numpy as np

from abstraction.cards import actions, pre, translate
from abstraction.matchups import BANDS
from bots.base import equity, sample
from bots.model import MAX_TV, MINIMUM, PFR, SELECTIVE, adjust, bounds
from bots.ranges import (
    AGGRESSOR,
    BLUFF,
    CALLED,
    CHECKED,
    COUNT,
    LARGE,
    MARGIN,
    PAST,
    PRE_MIX,
    PREMIUM,
    RAISE,
    RAISED,
    REALIZE,
    SIZE,
    SMALL,
    STEAL,
    evidence,
    future,
    nearest,
    prior,
)
from engine import INITIAL, State, jit, limits, rank, STACK
from settings import B, C

F = C["conditioning"]
PSEUDO = F["pseudo"]
CUT = tuple(F["bins"])
OPEN = tuple(F["open_rates"])
RERAISE = tuple(F["three_rates"])
SENS = F["size_sensitivity"]
LARGE_BET = F["overbet"]
SPREAD = F["spread"]
WIDE = F["loose"]
RARE = F["rare"]
PUSH = F["push"]
VALUE = F["bet_value"]
CUSHION = F["pressure_margin"]
MIN_OPEN = F["open_floor"]


@jit
def profile() -> np.ndarray:
    """Street x facing raise x (opportunities, raises, size counts, sum, overbets)."""
    return np.zeros((4, 2, 7))


@jit
def sizebin(fraction: float) -> int:
    return int(fraction > CUT[0]) + int(fraction > CUT[1])


@jit
def capture(hist: np.ndarray, s: State, x: int) -> None:
    cost, lo = limits(s)
    if not lo:
        return
    row = hist[s[3], int(cost > 0 and s[4] > 0)]
    row[0] += 1
    if x > 0:
        high = max(s[0], s[1])
        frac = (x - high) / (2 * high)
        row[1] += 1
        row[2 + sizebin(frac)] += 1
        row[5] += min(frac, LARGE_BET)
        row[6] += int(frac > LARGE_BET)


@jit
def frequency(hist, r, reraised):
    row = hist[r, reraised]
    base = RERAISE[r] if reraised else OPEN[r]
    return (row[1] + PSEUDO * base) / (row[0] + PSEUDO)


@jit
def width(hist, r, order, size):
    """Unusual large bets tighten the range unless overbets are routine."""
    repeated = int(order > 1)
    row = hist[r, repeated]
    rate = frequency(hist, r, repeated)
    mean = (row[5] + PSEUDO) / (row[1] + PSEUDO)
    rarity = 1 - row[2 + sizebin(size)] / (row[1] + 1.0)
    factor = 1 + SENS * rarity * (mean - min(size, LARGE_BET))
    if order >= 3:
        factor *= np.sqrt(rate)
    over = row[6] / (row[1] + PSEUDO)
    return min(1.0, max(0.025, rate * factor + over * (1 - rate)))


@jit
def likelihood(a, hist):
    """Precompute context once per decision, outside sampled worlds."""
    weights = np.empty(BANDS)
    row = a[0]
    rate = width(hist, 0, row[RAISED], row[SIZE])
    for k in range(BANDS):
        q = (k + 0.5) / BANDS
        if row[RAISED]:
            weights[k] = SPREAD + (1 - SPREAD) / (1 + np.exp((q - rate) / SPREAD))
        elif row[CHECKED]:
            weights[k] = SPREAD + (1 - SPREAD) / (
                1 + np.exp((frequency(hist, 0, 0) - q) / SPREAD)
            )
        else:
            weights[k] = prior(a, k)
    return weights


@jit
def street_mass(row, e, rate):
    if not row[RAISED]:
        return evidence(row, e)
    threshold = 1 - rate
    soft = SPREAD + (1 - SPREAD) / (1 + np.exp((threshold - e) / SPREAD))
    return soft * (0.5 + 0.5 * e if row[CALLED] else 1.0)


@jit
def estimate(s, d, a, hist, bands, centers, n, samples, avg):
    """Estimate root showdown and next-street values from public evidence."""
    p, r = s[2], s[3]
    q = 1 - p
    weights = likelihood(a, hist)
    rates = np.empty(4)
    for j in range(1, r + 1):
        rates[j] = width(hist, j, a[j, RAISED], a[j, SIZE])
    out = np.zeros((len(centers[0]), 3))
    for _ in range(n):
        h = sample(d, p, r)
        weight = weights[bands[pre(h[2 * q], h[2 * q + 1])]]
        for street in range(1, r):
            weight *= street_mass(a[street], equity(h, q, street, PAST), rates[street])
        e = equity(h, q, r, samples)
        weight *= street_mass(a[r], e, rates[r])
        k = nearest(centers, r, e)
        x, y = rank(h, p), rank(h, q)
        sign = int(x > y) - int(x < y)
        out[k, 0] += weight
        out[k, 1] += weight * sign
        out[k, 2] += weight * future(h, p, r, centers, avg, max(s[0], s[1]), sign)
    return out


@jit
def preflop(s, a, hist, b, table, w):
    weights = likelihood(a, hist)
    e = (table[b, :, 1] * weights).sum() / (table[b, :, 0] * weights).sum()
    cost, lo = limits(s)
    high = max(s[0], s[1])
    odds = cost / (2 * high)
    target = np.zeros_like(w)
    wide = frequency(hist, 0, 1)
    over = hist[0, 1, 6] / (hist[0, 1, 1] + PSEUDO)
    # Position-aware thresholds: button more aggressive (positional advantage),
    # BB more cautious (out of position postflop).
    p = s[2]
    pos_adj = -0.03 if p == 0 else 0.03
    adj_small = max(0.0, min(1.0, SMALL + pos_adj))
    adj_push = max(0.0, min(1.0, PUSH + pos_adj))
    adj_min_open = max(0.0, min(1.0, MIN_OPEN + pos_adj))
    adj_premium = max(0.0, min(1.0, PREMIUM + pos_adj))
    adj_raise = max(0.0, min(1.0, RAISE + pos_adj))
    adj_margin = max(0.0, MARGIN + pos_adj)
    adj_realize = max(0.0, min(1.0, REALIZE + pos_adj))
    if not a[0, COUNT] and high == 2:
        freq = 1.0 if e >= adj_small else STEAL
        if wide > WIDE or over > RARE:
            if e > adj_push:
                target[translate(s, 3 * high)] = 1.0
            elif cost and e < adj_min_open:
                target[0] = 1.0
            else:
                target[1] = 1.0
        else:
            target[translate(s, 4)] = freq
            target[1] = 1 - freq
    elif not lo:
        target[int(e >= odds + adj_margin * (1 - wide))] = 1.0
    elif e < odds + adj_realize * (1 - wide):
        target[0 if cost else 1] = 1.0
    else:
        freq = 1.0 if e >= adj_premium else (LARGE if e >= adj_raise else BLUFF)
        target[translate(s, 3 * high)] = freq
        target[1] = 1 - freq
    return (1 - PRE_MIX) * w + PRE_MIX * target


@jit
def exploit(w, s, d, a, eq, stats, hist):
    """Keep the final probability transfer bounded for every style."""
    r = s[3]
    cost, lo = limits(s)
    p = s[2]
    high = max(s[0], s[1])
    repeated = int(cost > 0 and a[r, RAISED] > 1)
    row = hist[r, repeated]
    rate = frequency(hist, r, repeated)
    over = row[6] / (row[1] + PSEUDO)
    if row[0] < MINIMUM or (
        bounds(stats[PFR])[1] < SELECTIVE and over < RARE and rate < WIDE
    ):
        return adjust(w, s, d, eq, stats, int(a[0, AGGRESSOR]) - 1)
    xs = actions(s)
    strength = eq[pre(d[p * 2], d[p * 2 + 1])] if not r else equity(d, p, r, int(B[0]))
    # Position adjustments: button more aggressive (positional advantage postflop),
    # BB more cautious (out of position postflop).
    pos_push = PUSH - 0.03 if p == 0 else PUSH + 0.03
    pos_value = VALUE - 0.03 if p == 0 else VALUE + 0.03
    # Stack-to-pot ratio adjustment: short stacks commit more, deep stacks play carefully
    eff_stack = min(STACK - s[0], STACK - s[1])
    pot = s[0] + s[1]
    spr = eff_stack / max(1.0, pot)
    if spr < 2.0:
        pos_push = pos_push - 0.05
        pos_value = pos_value - 0.03
    elif spr > 5.0:
        pos_push = pos_push + 0.05
        pos_value = pos_value + 0.03
    if over > RARE or rate > WIDE:
        j = 1
        if cost and strength < max(cost / (2 * high) + CUSHION * (1 - rate), MIN_OPEN):
            j = 0
        elif lo and strength > pos_push and cost:
            j = len(xs) - 1
    elif cost and s != INITIAL:
        cutoff = (
            pos_value - CUSHION * rate if not lo or repeated else RAISE - CUSHION * rate
        )
        j = 0 if strength < cutoff else 1
        if strength > PREMIUM and lo:
            j = translate(s, 3 * high)
    elif s == INITIAL:
        j = translate(s, 4)
    elif strength > pos_value and lo:
        j = translate(s, 3 * high)
    else:
        j = 1
    out = w.copy()
    left = MAX_TV
    for i in range(len(xs)):
        src = len(xs) - 1 - i if j <= 1 else i
        if src == j:
            continue
        move = min(left, out[src])
        out[src] -= move
        out[j] += move
        left -= move
    return out
