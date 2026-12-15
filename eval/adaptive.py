"""Held-out opponents. Only public observations or own realized rewards update them."""

import numpy as np

from abstraction.cards import pre
from bots.base import equity
from engine import STACK, State, jit, limits
from settings import C

A = C["adaptive"]
ARMS = np.array(A["arms"])
TRACK = tuple(A["tracker"])
N = A["samples"]
PR = A["prior"]
UCB = A["ucb"]
SCALE = A["scale"]
FW, PW, CW, MARGIN, RR, NOISE = (
    A[k]
    for k in (
        "fold_weight",
        "pressure_weight",
        "call_weight",
        "margin",
        "reraise",
        "noise",
    )
)


@jit
def arm(rewards: np.ndarray) -> int:
    """UCB1 over four betting styles, one style per duplicate pair."""
    best = -1e9
    result = 0
    total = rewards[:, 0].sum()
    for i in range(len(ARMS)):
        n = rewards[i, 0]
        if not n:
            return i
        value = rewards[i, 1] / n + UCB * np.sqrt(np.log(total) / n)
        if value > best:
            result, best = i, value
    return result


@jit
def observe(counts: np.ndarray, s: State, x: int) -> None:
    """Bet frequency and fold frequency when facing a wager by street."""
    row = counts[s[3]]
    row[0] += 1
    row[1] += int(x > 0)
    row[2] += int(limits(s)[0] > 0)
    row[3] += int(x < 0)


@jit
def adapt(s, d, eq, counts, style):
    """style -1 adjusts bluff and value thresholds to smoothed frequencies."""
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    if style < 0:
        value, call, bluff, size = TRACK
        seen, bets, facing, folds = counts[r]
        aggression = (bets + PR * 0.3) / (seen + PR)
        folded = (folds + PR * 0.4) / (facing + PR)
        bluff = max(0.0, bluff + FW * (folded - 0.4))
        call -= PW * (aggression - 0.3)
        value += CW * (folded - 0.4)
    else:
        value, call, bluff, size = ARMS[style]
    strength = eq[pre(d[2 * p], d[2 * p + 1])] if r == 0 else equity(d, p, r, N)
    strength += NOISE * (np.random.random() - 0.5)
    raised = cost > 0 and s[4] > 0
    if lo and (
        strength > value + RR * raised or (not raised and np.random.random() < bluff)
    ):
        return min(STACK, max(lo, high + int(size * 2 * high + 0.5)))
    if cost and strength < max(
        cost / (2 * high) + MARGIN, call - NOISE * int(s[4] == 0)
    ):
        return -1
    return 0
