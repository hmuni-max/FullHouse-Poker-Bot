"""First-opportunity statistics. Columns are successes and trials."""

import numpy as np

from abstraction.cards import actions, pre, translate
from bots.base import equity
from engine import INITIAL, jit, limits
from settings import B, C

M_CFG = C["model"]
MINIMUM, Z, MAX_TV, LOOSE, PASSIVE, AGGRESSIVE, OVERFOLD, TIGHT, VALUE, CATCH = (
    float(M_CFG[k])
    for k in (
        "minimum",
        "z",
        "cap",
        "loose",
        "passive",
        "aggressive",
        "overfold",
        "tight",
        "value",
        "catch",
    )
)
SELECTIVE = M_CFG["selective"]
STRONG = M_CFG["strong"]
CONTINUE = M_CFG["continue_min"]
TRAP = M_CFG["trap"]
VPIP, PFR, AGG, FCB = range(4)


@jit
def record(stats, seen, s, x, cbet):
    if not s[3]:
        if not seen[VPIP]:
            stats[VPIP, 1] += 1
            seen[VPIP] = 1
        if seen[VPIP] == 1 and (x > 0 or (x == 0 and limits(s)[0] > 0)):
            stats[VPIP, 0] += 1
            seen[VPIP] = 2
        if not seen[PFR]:
            stats[PFR, 1] += 1
            seen[PFR] = 1
        if x > 0 and seen[PFR] == 1:
            stats[PFR, 0] += 1
            seen[PFR] = 2
    else:
        if not seen[AGG]:
            stats[AGG, 1] += 1
            stats[AGG, 0] += int(x > 0)
            seen[AGG] = 1
        if cbet and not seen[FCB]:
            stats[FCB, 1] += 1
            stats[FCB, 0] += int(x < 0)
            seen[FCB] = 1


@jit
def bounds(row):
    n = row[1]
    if n < MINIMUM:
        return 0.0, 1.0
    p = row[0] / n
    mid = p + Z * Z / (2 * n)
    delta = Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n))
    return (mid - delta) / (1 + Z * Z / n), (mid + delta) / (1 + Z * Z / n)


@jit
def adjust(w, s, d, eq, stats, pre_aggressor):
    """Move at most MAX_TV probability mass from disfavoured actions."""
    loose = bounds(stats[VPIP])[0] > LOOSE
    tight = bounds(stats[VPIP])[1] < TIGHT
    aggressive = bounds(stats[PFR if not s[3] else AGG])[0] > AGGRESSIVE
    passive = bounds(stats[PFR if not s[3] else AGG])[1] < PASSIVE
    folds = bounds(stats[FCB])[0] > OVERFOLD
    cost, lo = limits(s)
    p = s[2]
    xs = actions(s)
    j = -1
    selective = bounds(stats[PFR])[1] < SELECTIVE
    if not (loose or tight or aggressive or folds or selective):
        return w
    strength = (
        eq[pre(d[2 * p], d[2 * p + 1])] if not s[3] else equity(d, p, s[3], int(B[0]))
    )
    if lo and folds and s[3] == 1 and p == pre_aggressor and not cost:
        j = translate(s, 2 * max(s[0], s[1]))
    elif aggressive:
        if strength > VALUE and lo:
            j = len(xs) - 1
        elif cost:
            j = 1 if strength > max(CATCH, cost / (2 * max(s[0], s[1]))) else 0
        else:
            j = 1
    elif loose and passive and not cost:
        j = len(xs) - 1 if strength > VALUE and lo else 1
    elif tight or selective:
        if s == INITIAL:
            j = translate(s, 4) if tight or strength > VALUE else 1
        elif cost:
            if strength > TRAP and lo:
                j = len(xs) - 1
            elif strength < (STRONG if not lo or s[4] > 1 else CONTINUE):
                j = 0
            else:
                j = 1
        elif strength >= STRONG and lo:
            j = translate(s, 3 * max(s[0], s[1]))
        else:
            j = 1
    if j < 0:
        return w
    out = w.copy()
    left = MAX_TV
    # Cut expensive bluffs first, or remove folds first when value betting.
    for i in range(len(xs)):
        src = len(xs) - 1 - i if j <= 1 else i
        if src == j:
            continue
        move = min(left, out[src])
        out[src] -= move
        out[j] += move
        left -= move
    return out
