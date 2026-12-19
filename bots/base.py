"""Opponent policies. Each receives a deal but accesses only visible cards."""

import numpy as np

from engine import STACK, VISIBLE, State, jit, limits, rank
from settings import B, C

H = C["heuristic"]
PAIR, WEIGHT, OFFSET, HIGH, LOW, SUITED, CONNECTED, GAP = (
    float(H[k])
    for k in (
        "pair_base",
        "pair_weight",
        "base",
        "high",
        "low",
        "suited",
        "connected",
        "gap",
    )
)


@jit
def sample(d: np.ndarray, p: int, r: int) -> np.ndarray:
    """Uniform hidden hand and runout, without replacement."""
    out = np.empty(9, np.int64)
    seen = 0
    for i in range(4 + VISIBLE[r]):
        if i < 4 and i // 2 != p:
            continue
        out[i] = d[i]
        seen |= 1 << d[i]
    for i in range(2 + 5 - VISIBLE[r]):
        x = np.random.randint(52)
        while seen & (1 << x):
            x = np.random.randint(52)
        seen |= 1 << x
        out[2 * (1 - p) + i if i < 2 else i + 2 + VISIBLE[r]] = x
    return out


@jit
def equity(d: np.ndarray, p: int, r: int, count: int) -> float:
    acc = 0.0
    for _ in range(count):
        h = sample(d, p, r)
        a, b = rank(h, p), rank(h, 1 - p)
        acc += (a > b) + 0.5 * (a == b)
    return acc / count


@jit
def heuristic(x: int, y: int) -> float:
    """Preflop ranking proxy."""
    a, b = max(x % 13, y % 13), min(x % 13, y % 13)
    if a == b:
        return PAIR + WEIGHT * a
    return (
        OFFSET
        + HIGH * a
        + LOW * b
        + SUITED * (x // 13 == y // 13)
        + CONNECTED * (a - b <= GAP)
    )


@jit
def baseline(s: State, d: np.ndarray, k: int) -> int:
    cost, lo = limits(s)
    high = max(s[0], s[1])
    bet = min(STACK, max(lo, 3 * high)) if lo else 0
    if k == 0:
        z = np.random.randint(int(cost > 0) + 1 + int(lo > 0))
        if z == 0:
            return 0
        if z == 2 or not cost:
            return np.random.randint(lo, STACK + 1)
        return -1
    if k == 1:
        return 0
    if k == 2:
        return bet
    p, r = s[2], s[3]
    strength = (
        heuristic(d[p * 2], d[p * 2 + 1])
        if k == 3 and not r
        else equity(d, p, r, int(B[0]))
    )
    odds = cost / (2 * high)
    if k == 3:
        if not r and s[4] < 2 and high == 2:
            return bet if strength >= B[1] else (-1 if cost else 0)
        if strength >= B[2] and lo:
            return bet
        if cost and strength < max(B[1], odds + B[4]):
            return -1
    elif strength > B[3] and lo:
        return bet
    return -1 if cost and strength < odds + B[4] else 0
