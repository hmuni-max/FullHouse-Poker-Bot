"""HU rules. Actions -1 fold, 0 check/call, positive cumulative commitment."""

from typing import NamedTuple

import numpy as np
from numba import njit

jit = njit(cache=True)
STACK = 200
INITIAL = (
    1,
    2,
    0,
    0,
    0,
    2,
    0,
)  # paid0, paid1, actor, street, acts, increment, winner+1
VISIBLE = (0, 3, 4, 5, 5)
State = tuple[int, ...]


class View(NamedTuple):
    """Only the acting player's cards and public information."""

    state: State
    hole: tuple[int, int]
    board: tuple[int, ...]
    history: tuple[int, ...] = ()


@jit
def deal(seed: int) -> np.ndarray:
    np.random.seed(seed)
    return draw()


@jit
def draw() -> np.ndarray:
    d = np.arange(52)
    for i in range(9):
        j = np.random.randint(i, 52)
        d[i], d[j] = d[j], d[i]
    return d[:9].copy()


@jit
def limits(s: State) -> tuple[int, int]:
    """Call cost and smallest legal raise-to (zero if closed)."""
    a, b, p, r, _n, last, _w = s
    high = max(a, b)
    return high - s[p], min(STACK, high + last) if high < STACK and r < 4 else 0


@jit
def step(s: State, x: int) -> State:
    a, b, p, r, n, last, _w = s
    cost, lo = limits(s)
    if r >= 4:
        raise ValueError("terminal")
    if x == -1 and cost:
        return a, b, p, 4, n, last, 2 - p
    high = max(a, b)
    if x == 0:
        if n or high == STACK:
            return high, high, 1, 4 if high == STACK else r + 1, 0, 2, 0
        return high, high, 1 - p, r, 1, last, 0
    if not lo or x < lo or x > STACK:
        raise ValueError("illegal action")
    return (x if p == 0 else a), (x if p == 1 else b), 1 - p, r, n + 1, x - high, 0


def tables():
    top = np.zeros((6, 8192), np.int64)
    straight = np.zeros(8192, np.int64)
    for m in range(8192):
        ranks = [1 << i for i in reversed(range(13)) if m >> i & 1]
        for k in range(1, 6):
            if len(ranks) >= k:
                top[k, m] = sum(ranks[:k])
        if m & 4111 == 4111:
            straight[m] = 4
        for i in range(9):
            if (m >> i) & 31 == 31:
                straight[m] = 5 + i
    return top, straight


TOP, STRAIGHT = tables()
UNIT = 1 << 26


@jit
def rank(d: np.ndarray, p: int = 0) -> int:
    """Seven-card rank using suit masks and parallel multiplicity counts."""
    a = b = c = e = one = two = three = four = 0
    for i in range(7):
        card = d[2 * p + i if i < 2 else i + 2]
        bit = 1 << (card % 13)
        four |= three & bit
        three |= two & bit
        two |= one & bit
        one |= bit
        if card < 13:
            a |= bit
        elif card < 26:
            b |= bit
        elif card < 39:
            c |= bit
        else:
            e |= bit
    for m in (a, b, c, e):
        if TOP[5, m]:
            if STRAIGHT[m]:
                return 8 * UNIT + STRAIGHT[m]
            return 5 * UNIT + TOP[5, m]
    if four:
        return 7 * UNIT + four * 8192 + TOP[1, one ^ four]
    if three:
        t = TOP[1, three]
        if two ^ t:
            return 6 * UNIT + t * 8192 + TOP[1, two ^ t]
    if STRAIGHT[one]:
        return 4 * UNIT + STRAIGHT[one]
    if three:
        return 3 * UNIT + three * 8192 + TOP[2, one ^ three]
    if TOP[2, two]:
        pairs = TOP[2, two]
        return 2 * UNIT + pairs * 8192 + TOP[1, one ^ pairs]
    if two:
        return UNIT + two * 8192 + TOP[3, one ^ two]
    return TOP[5, one]


@jit
def payoff(s: State, d: np.ndarray) -> float:
    """Net BB for seat zero. Unmatched chips returned automatically."""
    if s[3] != 4:
        raise ValueError("unfinished")
    sign = 3 - 2 * s[6]
    if not s[6]:
        a, b = rank(d, 0), rank(d, 1)
        sign = int(a > b) - int(a < b)
    return sign * min(s[0], s[1]) / 2
