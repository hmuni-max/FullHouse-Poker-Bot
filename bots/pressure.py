"""Learn when opponents overfold to small bets and raises."""

import numpy as np

from abstraction.cards import actions
from bots.commitment import ramp
from engine import jit, limits
from settings import C

CFG = C["pressure"]
FIRST, FOLD_FIRST, LATER, FOLD_LATER, NORMAL = range(8, 13)
COLUMNS = NORMAL + 1
MAX_TOTAL = CFG["max_total"]
MAX_SIZE = CFG["max_size"]
MIN_OBS, FULL_OBS = CFG["opportunities"]
MIN_BETS, FULL_BETS = CFG["ordinary_bets"]
MIN_RATE, FULL_RATE = CFG["fold_rates"]
Z = CFG["z"]
WEIGHT = CFG["weight"]
LATER_MIN, LATER_FULL = CFG["later_opportunities"]
LATER_RATE, LATER_TARGET = CFG["later_rates"]
MAX_OPEN = CFG["max_open"]
POST_MAX = CFG["post_max"]


@jit
def observe(model, s, x):
    """Distinguish a bet on the first action from pressure later on the street."""
    cost, lo = limits(s)
    r = s[3]
    high = max(s[0], s[1])
    if r and x > high and x <= MAX_TOTAL and x - high <= 2 * high * MAX_SIZE:
        model[r, NORMAL] += 1
    if not lo or not cost or not s[4] or high > MAX_TOTAL:
        return
    if cost > 2 * (high - cost) * MAX_SIZE:
        return
    index = FIRST if s[4] == 1 else LATER
    model[r, index] += 1
    model[r, index + 1] += int(x < 0)


@jit
def evidence(n, folds, minimum=MIN_OBS, full=FULL_OBS, start=MIN_RATE, end=FULL_RATE):
    """Smooth support based on the Wilson lower bound on fold frequency."""
    if n <= minimum:
        return 0.0
    p = folds / n
    lower = (
        p + Z * Z / (2 * n) - Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    ) / (1 + Z * Z / n)
    return ramp(n, minimum, full) * ramp(lower, start, end)


@jit
def adjust(w, s, model):
    """Use low-risk pressure only against demonstrated folds in small pots."""
    if model.shape[1] < COLUMNS:
        return w
    cost, lo = limits(s)
    r = s[3]
    high = max(s[0], s[1])
    if not lo or high > (POST_MAX if r else MAX_OPEN):
        return w
    if cost and (s[4] > 1 or r):
        return w
    # Require evidence of ordinary postflop betting before altering the value defense.
    active = ramp(model[1:, NORMAL].sum(), MIN_BETS, FULL_BETS)
    if not active:
        return w
    pre = model[0]
    support = min(
        evidence(pre[FIRST], pre[FOLD_FIRST]),
        evidence(
            pre[LATER], pre[FOLD_LATER], LATER_MIN, LATER_FULL, LATER_RATE, LATER_TARGET
        ),
    )
    if not support:
        return w
    if r:
        post_n = model[1:, FIRST].sum() + model[1:, LATER].sum()
        post_folds = model[1:, FOLD_FIRST].sum() + model[1:, FOLD_LATER].sum()
        support = min(support, evidence(post_n, post_folds))
    mix = WEIGHT * support * active
    if mix <= 0 or actions(s)[2] <= 0:
        return w
    out = (1 - mix) * w
    out[2] += mix
    return out
