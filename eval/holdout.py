"""Held-out styles defined after both live response searches were frozen."""

import numpy as np

from abstraction.cards import pre
from bots.base import baseline, equity
from engine import STACK, VISIBLE, jit, limits
from settings import C

H = C["live"]["holdout"]
N = H["samples"]
BLOCKER = tuple(H["blocker"])
SWITCH = tuple(H["switch"])
CAPPED = tuple(H["capped"])


@jit
def play_unseen(k, s, d, eq, progress, counts, fraction=CAPPED[4]):
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    facing = cost > 0 and s[4] > 0
    v = eq[pre(d[2 * p], d[2 * p + 1])] if not r else equity(d, p, r, N)
    price = cost / (2 * high)
    if k == 9:
        # Nut-flush blockers and delayed check raises on suited boards.
        opening, defend, value, bluff, size = BLOCKER
        blocker = False
        for i in range(2):
            card = d[p * 2 + i]
            if card % 13 != 12:
                continue
            matched = 0
            for j in range(VISIBLE[r]):
                matched += int(d[4 + j] // 13 == card // 13)
            blocker = blocker or matched >= 2
        if r and not cost and s[4] == 0 and v > value:
            return 0
        pressure = blocker and v < defend and np.random.random() < bluff
        threshold = value if r or facing else opening
        if lo and (pressure or v >= threshold):
            return min(STACK, max(lo, high + int((size if r else 0.6) * 2 * high)))
        return -1 if cost and v < max(price, defend if facing else opening) else 0
    if k == 10:
        # Reverse aggression repeatedly. Calibrate the bluff rate to observed folds.
        phase, active, quiet, threshold, premium = SWITCH
        freq = active if int(progress / phase) % 2 == 0 else quiet
        folds = (counts[r, 3] + 2) / (counts[r, 2] + 4)
        if lo and (v > premium or np.random.random() < freq * 2 * folds):
            return STACK
        if lo and v > threshold and not facing:
            return min(STACK, max(lo, 2 * high))
        return -1 if cost and v < max(price + 0.07, 0.54 if facing else 0.42) else 0
    # A short remainder behind a large value bet gives the opponent a raise option.
    opening, call, pre_value, post_value, _ = CAPPED
    if lo and v >= (post_value if r else pre_value):
        return min(STACK, max(lo, high + int(fraction * (STACK - high))))
    if lo and not r and not facing and v > opening:
        return min(STACK, max(lo, 4))
    return -1 if cost and v < max(price + 0.09, call if facing else opening) else 0


MIN_FRACTION = C["sizing"]["control_min"]
JITTER = C["sizing"]["control_noise"]
WIDTH = C["sizing"]["control_pre_width"]


@jit
def sizing_control(s, d, eq, direction):
    """Same action frequencies, with positive, absent or reversed size information."""
    action = baseline(s, d, 0)
    if action <= 0:
        return action
    high = max(s[0], s[1])
    p, r = s[2], s[3]
    strength = equity(d, p, r, N) if r else eq[pre(d[2 * p], d[2 * p + 1])]
    scale = 0.5 if r else WIDTH
    rank = min(1.0, max(0.0, 0.5 + 0.5 * (strength - 0.5) / scale))
    u = np.random.random()
    if direction:
        u = rank if direction > 0 else 1 - rank
    u = min(1.0, max(0.0, u + JITTER * (2 * np.random.random() - 1)))
    amount = high + int((STACK - high) * (MIN_FRACTION + (1 - MIN_FRACTION) * u) + 0.5)
    return max(limits(s)[1], amount)
