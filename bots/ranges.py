"""Public line summaries and a likelihood model over compatible hole cards."""

import numpy as np

from abstraction.cards import pre, translate
from abstraction.matchups import BANDS
from bots.base import equity, sample
from cfr.holdem import key
from engine import INITIAL, STACK, State, jit, limits, rank, step
from settings import C

G = C["ranges"]
(
    OPEN,
    THREE,
    FOUR,
    FLAT,
    LIMP,
    NOISE,
    SLOPE,
    PRESSURE,
    BET,
    CALL,
    POST_SLOPE,
    FLOOR,
    MARGIN,
    REALIZE,
    PRE_MIX,
    STEAL,
    BLUFF,
    LARGE,
    SMALL,
    RAISE,
    PREMIUM,
) = (
    float(G[k])
    for k in (
        "open",
        "three",
        "four",
        "flat",
        "limp",
        "noise",
        "slope",
        "pressure",
        "bet",
        "call",
        "post_slope",
        "post_floor",
        "margin",
        "realize",
        "pre_mix",
        "steal",
        "bluff",
        "large",
        "small",
        "raise",
        "premium",
    )
)
PAST = G["prior_samples"]
COUNT, AGGRESSOR, RAISED, CALLED, CHECKED, SIZE, PRICE = range(7)


@jit
def line() -> np.ndarray:
    """Rows per street. Aggressor is seat plus one, zero when unopened."""
    return np.zeros((4, 7))


@jit
def track(a: np.ndarray, s: State, x: int, hero: int) -> None:
    row = a[s[3]]
    cost = limits(s)[0]
    high = max(s[0], s[1])
    if x > 0:
        row[COUNT] += 1
        row[AGGRESSOR] = s[2] + 1
    if s[2] == hero or x < 0:
        return
    if x > 0:
        row[RAISED] = row[COUNT]
        row[SIZE] = (x - high) / (2 * high)
    elif cost:
        row[CALLED] += 1
        row[PRICE] = cost / (2 * high)
    else:
        row[CHECKED] = 1


def replay(history: tuple[int, ...], s: State) -> np.ndarray:
    """Reject inconsistent nonempty public histories from adapters."""
    a = line()
    h = INITIAL
    for x in history:
        if h[3] == 4:
            raise ValueError("action after terminal")
        track(a, h, x, s[2])
        h, _ = step(h, x, STACK)
    if history and h != s:
        raise ValueError("history disagrees with state")
    return a


@jit
def prior(a: np.ndarray, k: int) -> float:
    """Relative likelihood of the preflop line in percentile band k."""
    row = a[0]
    q = (k + 0.5) / BANDS
    if row[RAISED]:
        width = OPEN if row[RAISED] == 1 else (THREE if row[RAISED] == 2 else FOUR)
        width /= 1 + PRESSURE * max(0.0, row[SIZE] - 1)
        v = 1 / (1 + np.exp((q - width) / SLOPE))
    elif row[CALLED]:
        width = LIMP if not row[COUNT] else FLAT * (1 - row[PRICE])
        v = 1 / (1 + np.exp((q - width) / SLOPE)) / (1 + np.exp((FOUR - q) / SLOPE))
    elif row[CHECKED]:
        v = 1 / (1 + np.exp((THREE - q) / SLOPE))
    else:
        return 1.0
    return NOISE + (1 - NOISE) * v


@jit
def evidence(row: np.ndarray, e: float) -> float:
    """Street-specific soft evidence based only on that street's board."""
    v = 1.0
    if row[RAISED]:
        threshold = BET + PRESSURE * (
            row[SIZE] / (1 + row[SIZE]) + 0.5 * (row[RAISED] > 1)
        )
        v *= 1 / (1 + np.exp((threshold - e) / POST_SLOPE))
    if row[CALLED]:
        v *= 1 / (1 + np.exp((CALL + row[PRICE] * PRESSURE - e) / POST_SLOPE))
        if not row[RAISED]:
            v *= 1 / (1 + np.exp((e - BET - PRESSURE) / POST_SLOPE))
    if row[CHECKED] and not row[RAISED]:
        v *= 1 / (1 + np.exp((e - BET) / POST_SLOPE))
    return FLOOR + (1 - FLOOR) * v


@jit
def matchup(a: np.ndarray, table: np.ndarray, b: int) -> float:
    mass = net = 0.0
    for k in range(BANDS):
        w = prior(a, k)
        mass += w * table[b, k, 0]
        net += w * table[b, k, 1]
    return net / mass


@jit
def opening(
    s: State, a: np.ndarray, b: int, table: np.ndarray, w: np.ndarray
) -> np.ndarray:
    """Regularize sparse preflop rows with range equity and pot odds."""
    e = matchup(a, table, b)
    cost, lo = limits(s)
    high = max(s[0], s[1])
    target = np.zeros_like(w)
    if not a[0, COUNT] and high == 2:
        freq = 1.0 if e >= SMALL else STEAL
        target[translate(s, 4)] = freq
        target[1] = 1 - freq
    elif not lo:
        target[int(e >= cost / (2 * high) + MARGIN)] = 1.0
    elif e < cost / (2 * high) + REALIZE:
        target[0 if cost else 1] = 1.0
    else:
        freq = 1.0 if e >= PREMIUM else (LARGE if e >= RAISE else BLUFF)
        target[translate(s, 3 * high)] = freq
        target[1] = 1 - freq
    return (1 - PRE_MIX) * w + PRE_MIX * target


D = C["deep"]
LEAF = D["leaf_fraction"]
NEXT = D["next_samples"]


@jit
def nearest(centers, r, e):
    k = 0
    while (
        k < len(centers[0]) - 1
        and e > (centers[r - 1, k].mean() + centers[r - 1, k + 1].mean()) / 2
    ):
        k += 1
    return k


@jit
def future(h, p, r, centers, avg, paid, sign):
    """Blueprint check/bet and fold/continue rollout at a reference SPR.
    Return the change from checkdown in units of one matched contribution.
    """
    if r == 3 or paid == STACK:
        return 0.0
    nxt = (paid, paid, 1, r + 1, 0, 2, 0)
    size = min(STACK, paid + max(2, int(2 * paid * LEAF + 0.5)))
    facing, _ = step(nxt, size, STACK)
    b0 = nearest(centers, r + 1, equity(h, 0, r + 1, NEXT))
    b1 = nearest(centers, r + 1, equity(h, 1, r + 1, NEXT))
    lead = avg[key(nxt, b1)]
    defend = avg[key(facing, b0)]
    if not lead.sum() or not defend.sum():
        return 0.0
    bet = 1 - lead[1] / lead.sum()
    fold = defend[0] / defend.sum()
    return bet * (
        fold * ((2 * p - 1) - sign) + (1 - fold) * sign * (size - paid) / paid
    )


@jit
def posterior(s, d, a, bands, centers, n, samples, avg):
    """Importance-sample compatible hands, accumulating mass and net wins."""
    p, r = s[2], s[3]
    q = 1 - p
    out = np.zeros((len(centers[0]), 3))
    for _ in range(n):
        h = sample(d, p, r)
        weight = prior(a, bands[pre(h[2 * q], h[2 * q + 1])])
        for street in range(1, r):
            weight *= evidence(a[street], equity(h, q, street, PAST))
        strength = equity(h, q, r, samples)
        weight *= evidence(a[r], strength)
        k = nearest(centers, r, strength)
        x, y = rank(h, p), rank(h, q)
        out[k, 0] += weight
        sign = int(x > y) - int(x < y)
        out[k, 1] += weight * sign
        out[k, 2] += weight * future(h, p, r, centers, avg, max(s[0], s[1]), sign)
    return out
