"""Estimate deep shove ranges separately from ordinary aggression."""

import numpy as np

from abstraction.matchups import BANDS
from bots.base import equity
from bots.conditioning import capture as record_size
from bots.ranges import RAISED
from engine import STACK, State, jit, limits
from settings import C

D = C["live"]["defense"]
MIN_COST = D["min_cost"]
PRIOR = D["prior"]
BASE = D["rate"]
SPREAD = D["spread"]
NOISE = D["noise"]
SAMPLES = D["post_samples"]
PERCENTILE = D["percentile"]
MIX = D["mix"]
POT_LIMIT = D["pot_limit"]


@jit
def profile() -> np.ndarray:
    """Extend the historical street and raise buckets with deep opportunities and jams."""
    return np.zeros((4, 2, 9))


@jit
def capture(hist: np.ndarray, s: State, x: int) -> None:
    record_size(hist, s, x)
    cost, minimum = limits(s)
    # A deep shove must put at least MIN_COST more chips at risk for the caller.
    if minimum and STACK - max(s[0], s[1]) >= MIN_COST:
        row = hist[s[3], int(cost > 0 and s[4] > 0)]
        row[7] += 1
        row[8] += int(x == STACK)


@jit
def jam_rate(hist: np.ndarray, r: int, repeated: int) -> float:
    row = hist[r, repeated]
    return (row[8] + BASE * PRIOR) / (row[7] + PRIOR)


@jit
def call_equity(table, b, rate):
    """Blocker-weighted equity vs the estimated fraction of starting hands."""
    mass = wins = 0.0
    for k in range(BANDS):
        weight = NOISE + (1 - NOISE) / (1 + np.exp(((k + 0.5) / BANDS - rate) / SPREAD))
        mass += weight * table[b, k, 0]
        wins += weight * table[b, k, 1]
    return wins / mass


@jit
def defend(s, d, a, hist, b, table, w):
    """Regularize all-in responses using a size-specific range after exploit adjustments."""
    cost, lo = limits(s)
    if lo or cost < MIN_COST:
        return w
    street = s[3]
    rate = jam_rate(hist, street, int(a[street, RAISED] > 1))
    price = cost / (2 * STACK)
    if street:
        strength = equity(d, s[2], street, SAMPLES)
        # A percentile approximation for the opponent's top range, discounted for low prices.
        threshold = price + PERCENTILE * (1 - price) * (1 - rate) * min(
            1.0, price / POT_LIMIT
        )
        call = strength >= threshold
    else:
        call = call_equity(table, b, rate) >= price
    result = (1 - MIX) * w
    result[int(call)] += MIX
    return result
