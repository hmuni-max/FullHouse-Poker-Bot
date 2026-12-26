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
    if r == 3:
        return equity_river(d, p)
    if r == 2:
        return equity_turn(d, p)
    if r == 1:
        return equity_flop(d, p, count)
    acc = 0.0
    for _ in range(count):
        h = sample(d, p, r)
        a, b = rank(h, p), rank(h, 1 - p)
        acc += (a > b) + 0.5 * (a == b)
    return acc / count


@jit
def equity_river(d: np.ndarray, p: int) -> float:
    """Exact river equity: enumerate all C(47,2) opponent hole combinations.

    On the river all 5 board cards are known and only 2 opponent hole cards
    are unknown, so exact enumeration over 1,081 combinations is trivial and
    eliminates Monte Carlo sampling noise in the street where close calls
    matter most.
    """
    q = 1 - p
    our_h0 = d[2 * p]
    our_h1 = d[2 * p + 1]
    b0 = d[4]
    b1 = d[5]
    b2 = d[6]
    b3 = d[7]
    b4 = d[8]

    seen = (
        (1 << our_h0)
        | (1 << our_h1)
        | (1 << b0)
        | (1 << b1)
        | (1 << b2)
        | (1 << b3)
        | (1 << b4)
    )

    # Build our hand array once (fixed across all opponent combinations)
    our_hand = np.zeros(9, np.int64)
    our_hand[2 * p] = our_h0
    our_hand[2 * p + 1] = our_h1
    our_hand[4] = b0
    our_hand[5] = b1
    our_hand[6] = b2
    our_hand[7] = b3
    our_hand[8] = b4
    a = rank(our_hand, p)

    wins = 0.0
    total = 0
    for i in range(52):
        if seen & (1 << i):
            continue
        for j in range(i + 1, 52):
            if seen & (1 << j):
                continue
            total += 1
            opp_hand = np.zeros(9, np.int64)
            opp_hand[2 * q] = i
            opp_hand[2 * q + 1] = j
            opp_hand[4] = b0
            opp_hand[5] = b1
            opp_hand[6] = b2
            opp_hand[7] = b3
            opp_hand[8] = b4
            b_rank = rank(opp_hand, q)
            if a > b_rank:
                wins += 1.0
            elif a == b_rank:
                wins += 0.5
    return wins / total if total > 0 else 0.5


@jit
def equity_turn(d: np.ndarray, p: int) -> float:
    """Exact turn equity: enumerate all C(46,2) opponent hole combinations
    and all 44 possible river cards. Fully deterministic — no sampling noise."""
    q = 1 - p
    our_h0 = d[2 * p]
    our_h1 = d[2 * p + 1]
    b0 = d[4]
    b1 = d[5]
    b2 = d[6]
    b3 = d[7]

    seen = (
        (1 << our_h0)
        | (1 << our_h1)
        | (1 << b0)
        | (1 << b1)
        | (1 << b2)
        | (1 << b3)
    )

    our_hand = np.zeros(9, np.int64)
    our_hand[2 * p] = our_h0
    our_hand[2 * p + 1] = our_h1
    our_hand[4] = b0
    our_hand[5] = b1
    our_hand[6] = b2
    our_hand[7] = b3

    wins = 0.0
    total = 0
    for i in range(52):
        if seen & (1 << i):
            continue
        for j in range(i + 1, 52):
            if seen & (1 << j):
                continue
            opp_seen = seen | (1 << i) | (1 << j)
            opp_hand = np.zeros(9, np.int64)
            opp_hand[2 * q] = i
            opp_hand[2 * q + 1] = j
            opp_hand[4] = b0
            opp_hand[5] = b1
            opp_hand[6] = b2
            opp_hand[7] = b3
            for k in range(52):
                if opp_seen & (1 << k):
                    continue
                total += 1
                our_hand[8] = k
                opp_hand[8] = k
                a = rank(our_hand, p)
                b = rank(opp_hand, q)
                if a > b:
                    wins += 1.0
                elif a == b:
                    wins += 0.5
    return wins / total if total > 0 else 0.5


@jit
def equity_flop(d: np.ndarray, p: int, count: int) -> float:
    """Flop equity: exactly enumerate all C(47,2) opponent hole combinations,
    then Monte Carlo the turn+river runout for each. Dramatically reduces
    sampling noise vs joint sampling of holes and runout."""
    q = 1 - p
    our_h0 = d[2 * p]
    our_h1 = d[2 * p + 1]
    b0 = d[4]
    b1 = d[5]
    b2 = d[6]

    seen = (1 << our_h0) | (1 << our_h1) | (1 << b0) | (1 << b1) | (1 << b2)

    our_hand = np.zeros(9, np.int64)
    our_hand[2 * p] = our_h0
    our_hand[2 * p + 1] = our_h1
    our_hand[4] = b0
    our_hand[5] = b1
    our_hand[6] = b2

    wins = 0.0
    total = 0
    for i in range(52):
        if seen & (1 << i):
            continue
        for j in range(i + 1, 52):
            if seen & (1 << j):
                continue
            opp_seen = seen | (1 << i) | (1 << j)
            opp_hand = np.zeros(9, np.int64)
            opp_hand[2 * q] = i
            opp_hand[2 * q + 1] = j
            opp_hand[4] = b0
            opp_hand[5] = b1
            opp_hand[6] = b2
            for _ in range(count):
                # Sample turn and river without replacement from remaining cards
                t = np.random.randint(52)
                while opp_seen & (1 << t):
                    t = np.random.randint(52)
                r_seen = opp_seen | (1 << t)
                river = np.random.randint(52)
                while r_seen & (1 << river):
                    river = np.random.randint(52)
                total += 1
                our_hand[7] = t
                our_hand[8] = river
                opp_hand[7] = t
                opp_hand[8] = river
                a = rank(our_hand, p)
                b = rank(opp_hand, q)
                if a > b:
                    wins += 1.0
                elif a == b:
                    wins += 0.5
    return wins / total if total > 0 else 0.5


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
