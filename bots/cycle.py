"""Separate overbet openings from raises, with local sizing and recent evidence."""

from abstraction.cards import actions
from bots.commitment import (
    BANDWIDTH,
    BINS,
    DRIFT,
    END,
    GRID,
    LEGACY,
    MEDIUM,
    OBS,
    POT_LOW,
    ramp,
)
from bots.commitment import LOW as LOW_SIZE
from bots.sizing import shown_equity
from engine import STACK, jit
from settings import C

MODEL = C["cycle"]["model"]
MIN_N, FULL_N = MODEL["sample"]
LO, HI = MODEL["opening"]
WEAK, STRONG = MODEL["raise"]
LOW, HIGH = MODEL["ratio"]
RADIUS = MODEL["radius"]
PRIOR = MODEL["prior"]
PROBE = MODEL["probe"]
LIMIT = MODEL["pot_limit"]
START, MAXIMUM = MODEL["recent"]
FLOOR = MODEL["raise_floor"]


SOFT, VALUE = MODEL["showdown"]
FOLD_WEIGHT = MODEL["fold_weight"]
WIDTH = MODEL["width"]
BASE_PRIOR = MODEL["base_prior"]
BASE_RATE = MODEL["base_rate"]
LOCAL_PRIOR = MODEL["local_prior"]
RARE, FREQUENT = MODEL["weak"]
PRESSURE = MODEL["pressure"]
COUNTER, FULL_COUNTER = MODEL["counter"]
MIN_LOCAL, FULL_LOCAL = MODEL["support"]
MIN_HAND, FULL_HAND = MODEL["response"]
MIX = MODEL["mix"]
LOW_BASE, HIGH_BASE = MODEL["early"]


@jit
def remember(event, s, x):
    """Record the first medium overbet. Folds to a raise provide partial evidence."""
    r = s[3]
    if not r:
        return
    if event[0]:
        if x < 0 and r == event[0]:
            event[2] = 1.0
        return
    high = max(s[0], s[1])
    if x <= high or x - high < 2 * high * POT_LOW:
        return
    fraction = (x - high) / (STACK - high)
    if LOW_SIZE <= fraction <= END:
        event[0] = r
        event[1] = fraction


@jit
def learn(delta, event, weak, weight):
    """Spread evidence linearly between adjacent effective-stack bins."""
    z = (event[1] - LOW_SIZE) * BINS / (END - LOW_SIZE)
    j = min(BINS - 1, max(0, int(z)))
    for i in range(2):
        amount = weight * (1.0 - abs(z - (j + i)))
        delta[0, 0, OBS + j + i] += amount
        delta[0, 1, OBS + j + i] += amount * weak


@jit
def reveal(delta, event, a, b, board, eq):
    if event[0]:
        strength = shown_equity(a, b, board, int(event[0]), eq)
        learn(delta, event, 1.0 - ramp(strength, SOFT, VALUE), 1.0)


@jit
def evidence(hist, fraction):
    """Shrink the local estimate toward broader public outcomes."""
    z = (fraction - LOW_SIZE) * BINS / (END - LOW_SIZE)
    samples = weak = all_samples = all_weak = 0.0
    for j in range(BINS + 1):
        dist = abs(z - j)
        kernel = max(0.0, 1.0 - dist / WIDTH)
        n = hist[0, 0, OBS + j]
        y = hist[0, 1, OBS + j]
        samples += n * kernel
        weak += y * kernel
        all_samples += n
        all_weak += y
    base = (all_weak + BASE_PRIOR * BASE_RATE) / (all_samples + BASE_PRIOR)
    rate = (weak + LOCAL_PRIOR * base) / (samples + LOCAL_PRIOR)
    return rate, samples, base


@jit
def tail(row, x):
    z = min(GRID, max(0, x * GRID))
    j = min(int(z), GRID - 1)
    return row[LEGACY + 1 + j] + (z - j) * (row[LEGACY + 2 + j] - row[LEGACY + 1 + j])


@jit
def density(hist, facing, x):
    """Regularized probability of a commitment in a neighborhood of x."""
    # The stored smooth tail transitions across [fraction, fraction+bandwidth].
    x += BANDWIDTH / 2
    count = total = 0.0
    for street in range(1, 4):
        row = hist[street, facing]
        count += tail(row, x - RADIUS) - tail(row, x + RADIUS)
        total += row[LEGACY]
    return (count + PRIOR / 2) / (total + PRIOR)


@jit
def reliability(hist, x, raised, keep):
    """Require stronger evidence to pay an opening overbet than a re-raise."""
    n = hist[1:, 1, 0].sum()
    weight = ramp(n, MIN_N, FULL_N)
    opening = hist[1:, 0, MEDIUM].sum() / max(1.0, hist[1:, 0, 0].sum())
    rate = hist[1:, 1, MEDIUM].sum() / max(1.0, n)
    ratio = density(hist, 1, x) / density(hist, 0, x)
    local = ramp(ratio, LOW, HIGH)
    current = 1.0 - ramp(hist[0, 0, DRIFT], START, MAXIMUM)
    if raised:
        aggressive = ramp(rate, WEAK, STRONG)
        adjusted = (FLOOR + (1 - FLOOR) * local) * aggressive * current
    else:
        adjusted = ramp(opening, LO, HI) * current
    weak, _, _ = evidence(hist, x)
    confidence = ramp(weak, RARE, FREQUENT)
    adjusted = max(adjusted, confidence * keep)
    return (1.0 - weight) * keep + weight * adjusted


@jit
def probe(w, s, hist, confidence):
    """Risk a small bet before committing a stack against frequent overbet raises."""
    if not confidence or max(s[0], s[1]) > LIMIT:
        return w
    xs = actions(s)
    if xs[2] <= 0:
        return w
    out = w.copy()
    amount = PROBE * confidence * out[-1]
    out[-1] -= amount
    out[2] += amount
    # A very high observed weak-hand rate warrants checking to induce bets.
    _, _, base = evidence(hist, LOW_SIZE)
    confidence *= 1.0 - ramp(base, LOW_BASE, HIGH_BASE)
    # Cheap pressure replaces a portion of passive checks.
    amount = PRESSURE * confidence * out[1]
    out[1] -= amount
    out[2] += amount
    return out


@jit
def counter(target, s, hist, fraction, strength):
    """Contest likely bluffs with a bounded small raise, using local evidence."""
    weak, n, _ = evidence(hist, fraction)
    confidence = ramp(n, MIN_LOCAL, FULL_LOCAL) * ramp(weak, COUNTER, FULL_COUNTER)
    weight = MIX * confidence * ramp(strength, MIN_HAND, FULL_HAND)
    if weight and actions(s)[2] > 0:
        target *= 1.0 - weight
        target[2] += weight
    return target
