"""Continuous effective-stack sizing for the full bot, with V5 replay support."""

import numpy as np

from bots import defense
from bots.base import equity
from bots.ranges import RAISED
from engine import STACK, State, jit, limits
from settings import C

CFG = C["commitment"]
GRID = CFG["grid"]
BANDWIDTH = CFG["bandwidth"]
COST_START, COST_FULL = CFG["cost_start"], CFG["cost_full"]
FRACTION_START, FRACTION_FULL = CFG["fraction_start"], CFG["fraction_full"]
PRICE_START, PRICE_FULL = CFG["price_start"], CFG["price_full"]
SOFT_EDGE = CFG["soft_edge"]
RAISE_EDGE, RAISE_WEIGHT = CFG["raise_edge"], CFG["raise_weight"]
LEGACY = 9
MEDIUM = LEGACY + GRID + 2
OVER = MEDIUM + 1
DRIFT = OVER + 1
OBS = DRIFT + 1
BINS = C["cycle"]["model"]["bins"]
RESPONSE = OBS + BINS + 1
C_BINS = 3 * C["ambush"]["model"]["bins"]
MODEL = C["guard"]["model"]
LOW, MID = MODEL["lower"]
UP, END = MODEL["upper"]
POT_LOW, POT_HIGH = MODEL["pot"]


@jit
def profile(continuous: bool = True) -> np.ndarray:
    """Append a grid of smoothed tail frequencies to the existing observations."""
    if not continuous:
        return defense.profile()
    return np.zeros((4, 2, RESPONSE + C_BINS))


@jit
def ramp(x: float, low: float, high: float) -> float:
    t = min(1.0, max(0.0, (x - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


@jit
def capture(hist: np.ndarray, s: State, x: int) -> None:
    defense.capture(hist, s, x)
    cost, lo = limits(s)
    if not lo or hist.shape[2] == LEGACY:
        return
    high = max(s[0], s[1])
    remaining = STACK - high
    row = hist[s[3], int(cost > 0 and s[4] > 0)]
    weight = ramp(remaining / STACK, COST_START, COST_FULL)
    row[LEGACY] += weight
    if x > high:
        fraction = (x - high) / remaining
        if s[3]:
            # Isolate overbets from ordinary bets late in large pots.
            weight_mid = ramp(fraction, LOW, MID) * ramp(
                (x - high) / (2 * high), POT_LOW, POT_HIGH
            )
            row[MEDIUM] += weight_mid * (1 - ramp(fraction, UP, END))
            row[OVER] += weight_mid
        for j in range(GRID + 1):
            # Stronger commitments count fully, nearby smaller ones count partially.
            row[LEGACY + 1 + j] += weight * ramp(fraction - j / GRID, -BANDWIDTH, 0.0)


@jit
def range_rate(row, fraction: float) -> float:
    location = fraction * GRID
    left = min(int(location), GRID - 1)
    offset = location - left
    i = LEGACY + 1 + left
    observed = (1 - offset) * row[i] + offset * row[i + 1]
    return (observed + defense.BASE * defense.PRIOR) / (row[LEGACY] + defense.PRIOR)


@jit
def influence(cost: int, high: int) -> float:
    fraction = cost / (STACK - high + cost)
    price = cost / (2 * high)
    return (
        defense.MIX
        * ramp(cost / STACK, COST_START, COST_FULL)
        * ramp(fraction, FRACTION_START, FRACTION_FULL)
        * ramp(price, PRICE_START, PRICE_FULL)
    )


@jit
def defend(s, d, a, hist, b, table, w):
    """Use the actual call price and effective stack, keeping legal value raises."""
    if hist.shape[2] == LEGACY:
        return defense.defend(s, d, a, hist, b, table, w)
    cost, lo = limits(s)
    if not cost:
        return w
    high = max(s[0], s[1])
    mix = influence(cost, high)
    if not mix:
        return w
    street = s[3]
    row = hist[street, int(a[street, RAISED] > 1)]
    rate = range_rate(row, cost / (STACK - high + cost))
    price = cost / (2 * high)
    if street:
        strength = equity(d, s[2], street, defense.SAMPLES)
        threshold = price + defense.PERCENTILE * (1 - price) * (1 - rate) * min(
            1.0, price / defense.POT_LIMIT
        )
        edge = strength - threshold
    else:
        edge = defense.call_equity(table, b, rate) - price
    play = ramp(edge, -SOFT_EDGE, SOFT_EDGE)
    shove = RAISE_WEIGHT * ramp(edge, 0.0, RAISE_EDGE) if lo else 0.0
    result = (1 - mix) * w
    result[0] += mix * (1 - play)
    result[1] += mix * play * (1 - shove)
    result[-1] += mix * play * shove
    return result
