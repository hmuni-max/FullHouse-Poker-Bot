"""Sequential evidence that previously frequent overbets have subsided."""

import math

from bots.commitment import DRIFT, MEDIUM, ramp
from engine import jit
from settings import C

CFG = C["shift"]["model"]
ARM_EVENTS, ARM_RATE = CFG["arm_events"], CFG["arm_rate"]
START, FULL = CFG["thresholds"]
MAXIMUM = CFG["cap"]
REFERENCE, SLOPE, LIMIT = CFG["late_penalty"]
# Approximate Bernoulli log-likelihood increments for weighted raises.
YES = math.log(CFG["value"] / CFG["baseline"])
NO = math.log((1 - CFG["value"]) / (1 - CFG["baseline"]))


@jit
def totals(h) -> tuple[float, float]:
    """Count postflop opportunities facing bets and qualifying raises."""
    return h[1:, 1, 0].sum(), h[1:, 1, MEDIUM].sum()


@jit
def advance(hist, delta, before: tuple[float, float]) -> None:
    """Update a one-sided CUSUM in a pending hand or duplicate pair.

    Decisions in both legs read only hist. The pending counters are updated
    in hand order so public observe() calls reproduce the final state.
    """
    after = totals(delta)
    armed = hist[0, 1, DRIFT] + delta[0, 1, DRIFT]
    if not armed:
        raises = hist[1:, 1, MEDIUM].sum() + after[1]
        count = hist[1:, 1, 0].sum() + after[0]
        if raises >= ARM_EVENTS and raises >= ARM_RATE * count:
            delta[0, 1, DRIFT] = 1.0
        return
    score = hist[0, 0, DRIFT] + delta[0, 0, DRIFT]
    n = after[0] - before[0]
    yes = after[1] - before[1]
    score += YES * yes + NO * (n - yes)
    delta[0, 0, DRIFT] = min(MAXIMUM, max(0.0, score)) - hist[0, 0, DRIFT]


@jit
def retention(hist) -> float:
    """Attenuate only the additional bluff catches, recovering if raises resume."""
    if hist.shape[2] <= DRIFT or hist[0, 0, DRIFT] <= START:
        return 1.0
    # Repeated testing over a long match increases false alarms. Require
    # more evidence as the number of facing opportunities grows.
    n = hist[1:, 1, 0].sum()
    penalty = min(LIMIT, SLOPE * math.log(max(1.0, n / REFERENCE)))
    return 1.0 - ramp(hist[0, 0, DRIFT] - penalty, START, FULL)
