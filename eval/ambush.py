"""Irregular regimes, targeted small-bet responses and optional losing mucks."""

import math

from engine import STACK, jit, limits
from settings import C

CFG = C["ambush"]
EP = C["live"]["search"]["episode_pairs"]
CAP = CFG["max_open"]
RATIO = CFG["small_ratio"]
MIN_LENGTH = CFG["min_length"]


@jit
def noise(index, nonce, salt):
    """Separate reproducible stream from card sampling and both action RNGs."""
    v = (
        math.sin(index * 12.9898 + (nonce % 1000003) * 0.013 + salt * 78.233)
        * 43758.5453
    )
    return v - math.floor(v)


@jit
def regime(t, pair, nonce):
    """Return the current value flag and start pair. Never inspect future cards."""
    start = 0
    for j in range(EP):
        share = t[15] if j < 2 else t[27]
        mean = t[25] * (share if j % 2 == 0 else 1 - share)
        change = t[28] * (2 * noise(j, nonce, t[29]) - 1)
        length = max(MIN_LENGTH, round(mean * (1 + change)))
        if pair < start + length:
            return bool(j % 2), start
        start += length
    return False, 0


@jit
def small(s):
    """Recognize a small postflop opening using public contributions."""
    cost, lo = limits(s)
    paid = s[s[2]]
    return bool(
        s[3] and cost and lo and s[4] <= 2 and paid <= CAP and cost <= 2 * paid * RATIO
    )


@jit
def responds(t, late, v, roll):
    """Target weak probes and vary thin value aggression by regime."""
    value = v >= t[30 if late else 31]
    bluff = v < t[17] and roll < t[32 if late else 33]
    return value or bluff


@jit
def muck(s, hero, net, first, coin, probability):
    """Non-all-in losers showing second may decline to show after a winner."""
    return bool(
        not s[6] and s[0] < STACK and net > 0 and first == hero and coin < probability
    )


MIXING = C["mixing"]
PHASE_WEIGHT = MIXING["phase_weight"]
CENTER = MIXING["center"]
MIN_OPEN, MAX_OPEN = C["opening"]["range"]


@jit
def opening_ratio(t, progress, nonce, strength, draw, jitter):
    """Mix two prices by private strength and current public time, then jitter."""
    late, _ = regime(t, round(progress * EP), nonce)
    prob = (
        t[47] + t[48] * (strength - CENTER) + (PHASE_WEIGHT if late else -PHASE_WEIGHT)
    )
    ratio = t[46] if draw < prob else t[40]
    return min(MAX_OPEN, max(MIN_OPEN, ratio * (1 + t[49] * (2 * jitter - 1))))
