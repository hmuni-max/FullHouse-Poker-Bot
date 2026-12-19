"""Price postflop overbets that leave a large part of the stack behind."""

from abstraction.cards import actions
from bots import cycle, probing
from bots.base import equity
from bots.commitment import (
    END,
    LOW,
    MEDIUM,
    MID,
    MODEL,
    OVER,
    POT_HIGH,
    POT_LOW,
    UP,
    ramp,
)
from bots.pressure import evidence
from bots.shift import retention
from bots.sizing import FOLDS, SHOVES
from engine import STACK, jit, limits
from settings import C

COUNTER = C["ambush"]["counter"]
MIN_OPENINGS = C["ambush"]["final"]["min_openings"]
MIN_POT = COUNTER["pot"]
BOTTOM, TOP = COUNTER["equity"]
OCCASIONAL, OFTEN = COUNTER["open_rate"]
FEW, MANY = COUNTER["open_count"]
WEAK_LOW, WEAK_HIGH = COUNTER["weak"]

MIN_N, FULL_N = MODEL["events"]
MIN_SHARE, FULL_SHARE = MODEL["concentration"]
REGULAR, ERRATIC = MODEL["pre_overbets"]
COMMON, EXCESSIVE = MODEL["frequency"]
SAMPLES = MODEL["samples"]
CALL, RAISE = MODEL["equity"]
WEIGHT = MODEL["mix"]
CATCH = C["catch"]["model"]
MIN_OBS, FULL_OBS = CATCH["observations"]
MIN_FREQ, FULL_FREQ = CATCH["frequency"]
MIN_RE, FULL_RE = CATCH["reraises"]
BLEND = CATCH["mix"]
SOLVER = CATCH["solver"]
MARGIN = tuple(CATCH["margin"])
CUSHION = CATCH["opening_cushion"]
WIDTH = CATCH["width"]
FOLD_MIN, FOLD_MAX = CATCH["jam_fold"]
JAM_MIN, JAM_FULL = CATCH["jam_samples"]
RAISE_MIX = CATCH["jam_mix"]
MIN_EDGE, FULL_EDGE = CATCH["jam_edge"]
RARE, REGULAR_PRE = CATCH["pre_overbets"]
PRE_MIN, PRE_FULL = CATCH["pre_samples"]


@jit
def support(hist) -> float:
    """Require repeated medium commitments among postflop overbets."""
    n = hist[1:, :, MEDIUM].sum()
    if n <= MIN_N:
        return 0.0
    share = n / hist[1:, :, OVER].sum()
    rate = n / max(1.0, hist[1:, :, 0].sum())
    pre = hist[0]
    chaotic = pre[:, 6].sum() / max(1.0, pre[:, 1].sum())
    return (
        ramp(n, MIN_N, FULL_N)
        * ramp(share, MIN_SHARE, FULL_SHARE)
        * (1 - ramp(rate, COMMON, EXCESSIVE))
        * (1 - ramp(chaotic, REGULAR, ERRATIC))
    )


@jit
def bluff_support(hist) -> float:
    """Require both frequent overbets and frequent raises after facing a bet."""
    total = hist[1:, :, 0].sum()
    facing = hist[1:, 1, 0].sum()
    common = evidence(
        total, hist[1:, :, MEDIUM].sum(), MIN_OBS, FULL_OBS, MIN_FREQ, FULL_FREQ
    )
    repeated = evidence(
        facing, hist[1:, 1, MEDIUM].sum(), MIN_OBS, FULL_OBS, MIN_RE, FULL_RE
    )
    # Discount broad aggression across streets. The evidence here concerns
    # opponents whose medium overbets are concentrated after the flop.
    raises = hist[0, :, 1].sum()
    pre = hist[0, :, 6].sum() / max(1.0, raises)
    focused = ramp(raises, PRE_MIN, PRE_FULL) * (1 - ramp(pre, RARE, REGULAR_PRE))
    return common * repeated * focused


@jit
def catch_distribution(w, s, strength, raised, signal):
    """Mix the solver with a call around a street- and price-dependent cutoff."""
    cost, _ = limits(s)
    price = cost / (2 * max(s[0], s[1]))
    # A bet on the first action, or after our check, is not a re-raise.
    cutoff = price + MARGIN[s[3] - 1] + (0.0 if raised else CUSHION)
    play = ramp(strength, cutoff - WIDTH, cutoff + WIDTH)
    revised = SOLVER * w
    revised[0] += (1 - SOLVER) * (1 - play)
    pressure = 0.0
    if signal is not None:
        opportunities = signal[1:, SHOVES].sum()
        folds = signal[1:, FOLDS].sum()
        pressure = (
            RAISE_MIX
            * evidence(opportunities, folds, JAM_MIN, JAM_FULL, FOLD_MIN, FOLD_MAX)
            * ramp(strength - cutoff, MIN_EDGE, FULL_EDGE)
        )
    revised[1] += (1 - SOLVER) * play * (1 - pressure)
    revised[-1] += (1 - SOLVER) * play * pressure
    return revised


@jit
def adjust(w, s, d, hist, catch=False, raised=False, signal=None, cycle_mode=0):
    """Tighten only against the observed overbet band and keep strong value hands."""
    player, street = s[2], s[3]
    cost, lo = limits(s)
    extra = 0.0
    override = False
    selective = cycle_mode >= 8
    scale = 1.0
    if selective and street:
        cycle_mode, extra, scale = probing.balance(
            hist, RARE, MIN_OPENINGS, cycle_mode >= 9, cycle_mode >= 10
        )
        override = cycle_mode == 5
    elif cycle_mode >= 7 and street:
        cycle_mode, extra = probing.response_path(hist)
        override = cycle_mode == 5
    # A single habitual raise ratio also occurs in ordinary value betting.
    # Require independent evidence of very large opening bets before
    # interpreting the pattern as a change in the overbet strategy.
    if cycle_mode >= 6 and street and hist[1:, 0, 6].sum() < MIN_OPENINGS:
        cycle_mode = 2
    if cycle_mode >= 5 and street and not override:
        # Preserve the older stack-based defense against opponents who
        # frequently make exceptionally large raises even before the flop.
        pre = hist[0]
        if pre[:, 6].sum() > RARE * max(1.0, pre[:, 1].sum()):
            cycle_mode = 2
    if cycle_mode >= 2 and street and not cost and lo and hist.shape[2] > OVER:
        out = cycle.probe(w, s, hist, support(hist) * bluff_support(hist))
        if cycle_mode >= 3:
            adjusted = probing.adjust(out, s, hist, cycle_mode, extra)
            if scale < 1.0:
                return out + scale * (adjusted - out)
            return adjusted
        return out
    if not street or not cost or not lo or hist.shape[2] <= OVER:
        return w
    if cycle_mode >= 4 and raised:
        c = scale * max(extra, probing.confidence(hist))
        if c:
            strength = equity(d, player, street, SAMPLES)
            target = -1 if strength >= probing.PUSH else int(strength >= probing.KEEP)
            mix = c * probing.WEIGHT
            counter = 0.0
            fraction = cost / (STACK - s[player])
            if cycle_mode >= 5 and cost > MIN_POT * 2 * s[player] and fraction < END:
                # A medium raise means less when opening overbets are rare.
                # Back off against broad large-bet activity, especially with
                # evidence that the ordinary V13 bluff catch remains useful.
                total = hist[1:, 0, 0].sum()
                rate = hist[1:, 0, MEDIUM].sum() / max(1.0, total)
                active = ramp(total, FEW, MANY) * ramp(rate, OCCASIONAL, OFTEN)
                weak, _, _ = cycle.evidence(hist, fraction)
                mix *= 1.0 - active * ramp(weak, WEAK_LOW, WEAK_HIGH)
                if BOTTOM < strength < TOP and actions(s)[2] > 0:
                    counter = 1.0 - active
                    if selective and override:
                        counter *= ramp(weak, probing.WEAK_START, probing.WEAK_FULL)
            result = (1 - mix) * w
            result[target] += mix * (1.0 - counter)
            result[2] += mix * counter
            return result
    paid = s[player]
    fraction = cost / (STACK - paid)
    weight = (
        WEIGHT
        * ramp(fraction, LOW, MID)
        * (1 - ramp(fraction, UP, END))
        * ramp(cost / (2 * paid), POT_LOW, POT_HIGH)
    )
    if not weight:
        return w
    weight *= support(hist)
    if not weight:
        return w
    strength = equity(d, player, street, SAMPLES)
    choice = len(w) - 1 if strength >= RAISE else int(strength >= CALL)
    out = (1 - weight) * w
    out[choice] += weight
    if catch and choice == 0:
        keep = retention(hist)
        if cycle_mode:
            keep = cycle.reliability(hist, fraction, raised, keep)
        mix = weight * BLEND * bluff_support(hist) * keep
        if mix:
            target = catch_distribution(w, s, strength, raised, signal)
            if cycle_mode:
                target = cycle.counter(target, s, hist, fraction, strength)
            out += mix * target
            out[0] -= mix
    return out
