"""Learn the equity information in bet sizes from public showdowns."""

import numpy as np

from abstraction.cards import pre
from bots import pressure
from bots.base import equity
from bots.commitment import ramp
from engine import STACK, VISIBLE, jit, limits, rank
from settings import C

CFG = C["sizing"]
N, X, Y, XX, XY, LARGE, SHOVES, FOLDS = range(8)
MIN_BEHIND = CFG["min_behind"]
BIG = CFG["large"]
SCALE = tuple(CFG["scale"])
RIDGE = CFG["ridge"]
MIN_N, FULL_N = CFG["observations"]
MIN_BIG, FULL_BIG = CFG["large_observations"]
LOW_SD, HIGH_SD = CFG["variation"]
LOW_SLOPE, HIGH_SLOPE = CFG["slope"]
LOW_MEAN, HIGH_MEAN = CFG["mean"]
PRIOR, BASE = CFG["fold_prior"]
WEIGHT = CFG["weight"]
EDGE = CFG["edge"]
SAMPLES = CFG["samples"]
# Fixed, independent permutations avoid consuming the policy's random stream.
_rng = np.random.default_rng(CFG["label_seed"])
ORDERS = np.array([_rng.permutation(52) for _ in range(CFG["label_samples"])])


@jit
def empty(learn_folds=False):
    return np.zeros((4, pressure.COLUMNS if learn_folds else 8))


@jit
def record_bet(bets, change, s, action):
    """Retain one size per street. Record folds to a shove even without a reveal."""
    if change.shape[1] == pressure.COLUMNS:
        pressure.observe(change, s, action)
    high = max(s[0], s[1])
    r = s[3]
    if high == STACK:
        change[r, SHOVES] += 1
        change[r, FOLDS] += int(action == -1)
    elif action > high and STACK - high >= MIN_BEHIND:
        bets[r] = max(bets[r], (action - high) / (STACK - high))


@jit
def shown_equity(x, y, board, street, eq):
    """Estimate equity versus a random hand with only this street's public cards."""
    if not street:
        return eq[pre(x, y)]
    visible = VISIBLE[street]
    d = np.empty(9, np.int64)
    d[0], d[1] = x, y
    mask = (1 << x) | (1 << y)
    for i in range(visible):
        d[4 + i] = board[i]
        mask |= 1 << board[i]
    wins = 0.0
    for order in ORDERS:
        taken = 0
        for card in order:
            if mask & (1 << card):
                continue
            d[2 + taken if taken < 2 else 2 + taken + visible] = card
            taken += 1
            if taken == 7 - visible:
                break
        a, b = rank(d, 0), rank(d, 1)
        wins += (a > b) + 0.5 * (a == b)
    return wins / len(ORDERS)


@jit
def add_sample(row, fraction, strength):
    row[N] += 1
    row[X] += fraction
    row[Y] += strength
    row[XX] += fraction * fraction
    row[XY] += fraction * strength
    row[LARGE] += int(fraction >= BIG)


@jit
def reveal(change, bets, x, y, board, eq):
    for r in range(4):
        if bets[r] > 0:
            e = shown_equity(x, y, board, r, eq)
            add_sample(change[r], bets[r], (e - 0.5) / SCALE[r])


@jit
def estimate_signal(model):
    """Ridge regression with street-specific intercepts and a common size slope."""
    count = large = total = variance = covariance = 0.0
    for row in model:
        if row[N]:
            count += row[N]
            large += row[LARGE]
            total += row[Y]
            variance += row[XX] - row[X] * row[X] / row[N]
            covariance += row[XY] - row[X] * row[Y] / row[N]
    slope = covariance / (max(0.0, variance) + RIDGE)
    spread = np.sqrt(max(0.0, variance) / max(1.0, count))
    mean = total / max(1.0, count)
    support = (
        ramp(count, MIN_N, FULL_N)
        * ramp(large, MIN_BIG, FULL_BIG)
        * ramp(spread, LOW_SD, HIGH_SD)
    )
    confidence = (
        support
        * (1 - ramp(abs(slope), LOW_SLOPE, HIGH_SLOPE))
        * (1 - ramp(mean, LOW_MEAN, HIGH_MEAN))
    )
    return slope, mean, confidence


@jit
def respond(w, s, d, eq, model):
    """Blend a wide-range shove response when size carries little information."""
    cost, lo = limits(s)
    if not cost or not lo or not s[4]:
        return w
    confidence = estimate_signal(model)[2]
    if confidence <= 0:
        return w
    p, r = s[2], s[3]
    strength = eq[pre(d[2 * p], d[2 * p + 1])] if not r else equity(d, p, r, SAMPLES)
    fold = (model[:, FOLDS].sum() + PRIOR * BASE) / (model[:, SHOVES].sum() + PRIOR)
    # EV relative to folding, with the existing pot won on an opponent fold.
    called = 2 * STACK * strength - (STACK - s[p])
    gain = fold * (s[0] + s[1]) + (1 - fold) * called
    mix = WEIGHT * confidence * ramp(gain / STACK, 0.0, EDGE)
    result = (1 - mix) * w
    result[-1] += mix
    return result
