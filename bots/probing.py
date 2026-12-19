"""Adapt small postflop leads to observed responses, without requiring showdowns."""

from abstraction.cards import actions
from bots.commitment import OVER, RESPONSE, ramp
from bots.conditioning import LARGE_BET
from engine import INITIAL, STACK, jit, limits
from settings import C

MODEL = C["ambush"]["model"]
CAP = MODEL["max_open"]
RATIO = MODEL["small_ratio"]
MIN_RAISE, FULL_RAISE = MODEL["responses"]
MIN_RATE, FULL_RATE = MODEL["rates"]
MIN_SD, MAX_SD = MODEL["spread"]
KEEP, PUSH = MODEL["defend"]
WEIGHT = MODEL["weight"]
MIX = MODEL["mix"]
BINS = MODEL["bins"]
RESOLUTION = MODEL["resolution"]
COMMON = tuple(MODEL["common"])
DOMINANCE, FULL_SHARE = MODEL["dominance"]
POT_MARGIN = MODEL["standard"]
JAMS = MODEL["jam_shift"]
COMPARE = MODEL["comparison"]
CHECK = MODEL["check_shift"]
N, RAISE, FOLD = range(RESPONSE, RESPONSE + 3)


@jit
def record(hist, s, x):
    """Group the opponent's first response by observed bet-to-pot ratio."""
    cost, minimum = limits(s)
    paid = s[s[2]]
    if not s[3] or not cost or not minimum or s[4] > 2 or paid > CAP:
        return
    small = cost <= 2 * paid * RATIO
    row = hist[0, int(not small)]
    row[N] += 1
    row[FOLD] += int(x < 0)
    high = max(s[0], s[1])
    if high < x < STACK:
        row[RAISE] += 1
        size = (x - high) / (2 * high)
        j = round(size * RESOLUTION)
        for normal in COMMON:
            if abs(size - normal) <= POT_MARGIN:
                return
        if j < BINS:
            # Three additive moments per price bin allow delayed duplicate updates.
            key = RESPONSE + 3 * j
            prices = hist[1, int(not small)]
            prices[key] += 1
            prices[key + 1] += high
            prices[key + 2] += high * high


@jit
def confidence(hist):
    """Look for a stable raise ratio across different pots, excluding common raises."""
    row = hist[0, 0]
    if row[RAISE] <= MIN_RAISE:
        return 0.0
    bins = hist[1, 0]
    result = 0.0
    for j in range(RESPONSE, RESPONSE + BINS * 3, 3):
        n = bins[j]
        if n <= MIN_RAISE:
            continue
        var = max(0.0, bins[j + 2] / n - (bins[j + 1] / n) ** 2)
        rate = n / row[N]
        confidence = ramp(n, MIN_RAISE, FULL_RAISE) * ramp(rate, MIN_RATE, FULL_RATE)
        confidence *= ramp(n / row[RAISE], DOMINANCE, FULL_SHARE)
        # A similar response to larger leads weakens evidence of targeting.
        big = hist[0, 1, N]
        relative = hist[1, 1, j] / max(1.0, big)
        confidence *= 1.0 - ramp(relative, rate * COMPARE, rate) * ramp(
            big, MIN_RAISE, FULL_RAISE
        )
        result = max(
            result,
            confidence * ramp(var / (bins[j + 1] / n) ** 2, MIN_SD**2, MAX_SD**2),
        )
    return result


@jit
def adjust(w, s, hist, mode, extra=0.0):
    """Redistribute the most attacked sizing while retaining some exploration."""
    if not s[3] or max(s[0], s[1]) > CAP or s[0] != s[1]:
        return w
    c = max(extra, confidence(hist))
    if not c:
        return w
    xs = actions(s)
    if xs[2] <= 0 or xs[3] <= 0:
        return w
    out = w.copy()
    move = MIX * c * out[2]
    out[2] -= move
    if mode >= 4:
        jams = JAMS * c * out[-1]
        checks = CHECK * c * out[1]
        out[-1] -= jams
        out[1] -= checks
        move += jams + checks
    out[3] += move
    return out


POLICY = C["resilience"]["model"]
PRE_OPPORTUNITIES = POLICY["pre_opportunities"]
OPEN_LIMIT = POLICY["open_limit"]
RERAISE_FLOOR = POLICY["reraise_floor"]
MODERATE_LIMIT = POLICY["moderate_limit"]
MODERATE_COUNT = POLICY["moderate_count"]
EXTREME_LIMIT = POLICY["extreme_limit"]
POST_COUNT = POLICY["post_count"]
RAISE_START, RAISE_FULL = POLICY["observations"]
RATE_START, RATE_FULL = POLICY["rate"]
MODERATE, EXTREME, RISK = RESPONSE, RESPONSE + 1, RESPONSE + 2
RISK2 = RISK + 1


@jit
def record_open(hist, s, x, measure_risk=False, measure_spread=False):
    """Keep opening overbets separate from huge commitments and re-raises."""
    if s[3] or s[4] or x <= 0:
        return
    high = max(s[0], s[1])
    ratio = (x - high) / (2 * high)
    if ratio > LARGE_BET:
        hist[2, 0, MODERATE if ratio <= MODERATE_LIMIT else EXTREME] += 1
        if measure_risk:
            hist[2, 0, RISK] += (x - high) / (STACK - high)
            if measure_spread:
                hist[2, 0, RISK2] += ((x - high) / (STACK - high)) ** 2


@jit
def pooled(opening):
    """Estimate support for a response across nearby and jittered prices."""
    n = opening[RAISE]
    return ramp(n, RAISE_START, RAISE_FULL) * ramp(
        n / max(1.0, opening[N]), RATE_START, RATE_FULL
    )


@jit
def response_path(hist):
    """Return the response tier and additional support from public frequencies.

    Tier 2 keeps the earlier cycle policy. Tier 5 allows pressure even if
    small preflop overbets would otherwise veto it. Tier 6 applies V14c.
    """
    opening, facing = hist[0, 0], hist[0, 1]
    if (
        facing[0] >= PRE_OPPORTUNITIES
        and opening[0] >= PRE_OPPORTUNITIES
        and opening[1] < OPEN_LIMIT * opening[0]
        and facing[1] > RERAISE_FLOOR * facing[0]
    ):
        return 2, 0.0
    counts = hist[2, 0]
    if (
        counts[MODERATE] >= MODERATE_COUNT
        and counts[EXTREME] <= EXTREME_LIMIT
        and hist[1:, 0, OVER].sum() >= POST_COUNT
    ):
        # Jitter splits raises across price bins. Use pooled responses only
        # if there is independent evidence of pressure on both streets.
        return 5, pooled(opening)
    return 6, 0.0


BALANCE = C["resilience"]["balance"]
SMALL_RISK = BALANCE["small_risk"]
LARGE_RISK = BALANCE["large_risk"]
RAISE_COUNT = BALANCE["raise_count"]
WEAK_START, WEAK_FULL = BALANCE["weak"]


CONTEXT = C["opening"]["evidence"]
FEW_PRICES, MANY_PRICES = CONTEXT["observations"]
GAP_MIN, GAP_FULL = CONTEXT["fold_gap"]
BIG_MIN, BIG_FULL = CONTEXT["larger_fold"]
SMALL_MIN, SMALL_FULL = CONTEXT["small_raise"]
SD_MIN, SD_FULL = CONTEXT["opening_sd_chips"]
SHARE_MIN, SHARE_FULL = CONTEXT["reraise_share"]
LATE_MIN, LATE_FULL = CONTEXT["reraise_sample"]
CLEAR_MIN, CLEAR_FULL = CONTEXT["reraise_gap"]


@jit
def price_response(hist) -> float:
    """Support larger leads only when opponents attack small leads but fold to larger ones.

    Both sets of observations must come from public responses to postflop
    leads in small pots. A big preflop bet alone provides no such evidence.
    """
    small, large = hist[0, 0], hist[0, 1]
    count = min(small[N], large[N])
    if count <= FEW_PRICES:
        return 0.0
    folds = large[FOLD] / large[N]
    gap = folds - small[FOLD] / small[N]
    # When preflop re-raises also tend to be oversized, the opponent
    # may simply bet big for value. Require more postflop evidence.
    broad = ramp(large[6] / max(1.0, large[1]), SHARE_MIN, SHARE_FULL)
    # Distinguish a recurring price from a broad range of commitments.
    # Only the very first action contributes, so high is always the big blind.
    openings = hist[2, 0]
    n = openings[MODERATE] + openings[EXTREME]
    if n >= MODERATE_COUNT:
        var = max(0.0, openings[RISK2] / n - (openings[RISK] / n) ** 2)
        spread = (STACK - max(INITIAL[:2])) * var**0.5
        broad = max(broad, ramp(spread, SD_MIN, SD_FULL))
    clear = ramp(count, LATE_MIN, LATE_FULL) * ramp(gap, CLEAR_MIN, CLEAR_FULL)
    return (
        (1.0 - broad * (1.0 - clear))
        * ramp(count, FEW_PRICES, MANY_PRICES)
        * ramp(folds, BIG_MIN, BIG_FULL)
        * ramp(gap, GAP_MIN, GAP_FULL)
        * ramp(small[RAISE] / small[N], SMALL_MIN, SMALL_FULL)
    )


REL = C["mixing"]["model"]
START_N, FULL_N = REL["samples"]
LOW_FOLD, HIGH_FOLD = REL["small_fold"]
PRICE_MIN, PRICE_FULL = REL["fold"]
EDGE_MIN, EDGE_FULL = REL["gap"]
ATTACK_MIN, ATTACK_FULL = REL["raise"]
BROAD_MIN, BROAD_FULL = REL["max_reraise_share"]


@jit
def response_gap(hist) -> float:
    """Let strong evidence of relative price sensitivity survive a noisy open."""
    a, b = hist[0, 0], hist[0, 1]
    n = min(a[N], b[N])
    if n <= START_N:
        return 0.0
    small = a[FOLD] / a[N]
    large = b[FOLD] / b[N]
    return (
        ramp(n, START_N, FULL_N)
        * (1 - ramp(small, LOW_FOLD, HIGH_FOLD))
        * ramp(large, PRICE_MIN, PRICE_FULL)
        * ramp(large - small, EDGE_MIN, EDGE_FULL)
        * ramp(a[RAISE] / a[N], ATTACK_MIN, ATTACK_FULL)
        * (1 - ramp(b[6] / max(1.0, b[1]), BROAD_MIN, BROAD_FULL))
    )


@jit
def balance(hist, rare, min_openings, use_context=False, relative=False):
    """Discount a preflop sizing veto by average commitment on overbets.

    A capped opener may still make repeated large re-raises. In that case
    use the independent postflop evidence, even without any preflop outlier.
    """
    mode, _ = response_path(hist)
    if mode == 2:
        return 2, 0.0, 1.0
    if hist[1:, 0, OVER].sum() >= POST_COUNT:
        counts = hist[2, 0]
        n = counts[MODERATE] + counts[EXTREME]
        if n >= MODERATE_COUNT:
            weight = 1.0 - ramp(counts[RISK] / n, SMALL_RISK, LARGE_RISK)
            if use_context and weight < 1.0:
                # Interpolate only the part vetoed by preflop commitment.
                support = price_response(hist)
                if relative:
                    support = max(support, response_gap(hist))
                weight += (1.0 - weight) * support
            if weight > 0.0:
                return 5, pooled(hist[0, 0]), weight
        elif (
            hist[1:, 0, 6].sum() < min_openings
            and hist[1:, 1, 6].sum() >= RAISE_COUNT
            and hist[0, :, 6].sum() <= rare * max(1.0, hist[0, :, 1].sum())
        ):
            return 5, pooled(hist[0, 0]), 1.0
    return 6, 0.0, 1.0
