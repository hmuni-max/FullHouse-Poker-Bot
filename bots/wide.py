"""Value raises and low-risk continuation bets against wide preflop ranges."""

from abstraction.cards import actions, pre
from bots.base import equity
from bots.pressure import FIRST, FOLD_FIRST, FOLD_LATER, LATER, evidence
from engine import jit, limits
from settings import C

# Slots in the configured action abstraction follow fold and check/call.
SMALL, MEDIUM, POT = range(2, 5)
CFG = C["wide"]
OPEN_LOW, OPEN_HIGH = CFG["opening"]
CONTINUE_LOW, CONTINUE_HIGH = CFG["continuing"]
OBS_MIN, OBS_FULL = CFG["observations"]
MIX = CFG["mix"]
OPEN, DEFEND, VALUE = CFG["preflop"]
PRE_LIMIT, POST_LIMIT = CFG["limits"]
SAMPLES = CFG["samples"]
POST_VALUE = CFG["value"]
FOLD_LOW, FOLD_HIGH = CFG["folds"]


@jit
def support(n, yes, start, end):
    """Use the lower Wilson bound to discount small samples."""
    return evidence(n, yes, OBS_MIN, OBS_FULL, start, end)


@jit
def confidence(hist, signal):
    """Require ordinary raises on open opportunities and frequent small-bet defenses."""
    ordinary = hist[0, 0]
    open_rate = support(ordinary[0], ordinary[1] - ordinary[6], OPEN_LOW, OPEN_HIGH)
    if not open_rate:
        return 0.0
    s = signal[0]
    n = s[FIRST] + s[LATER]
    return open_rate * support(
        n, n - s[FOLD_FIRST] - s[FOLD_LATER], CONTINUE_LOW, CONTINUE_HIGH
    )


@jit
def adjust(w, s, d, eq, hist, signal):
    """Avoid deep commitments when the opponent opens and continues very widely."""
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    if not lo or high > (POST_LIMIT if r else PRE_LIMIT) or (r and cost) or s[4] > 1:
        return w
    mix = MIX * confidence(hist, signal)
    if not mix:
        return w
    if not r:
        strength = eq[pre(d[2 * p], d[2 * p + 1])]
        if strength >= VALUE:
            choice = POT
        elif not s[4]:
            choice = SMALL if strength >= OPEN else 0
        else:
            choice = int(not cost or strength >= DEFEND)
    else:
        # Only probe cheaply if opponents have actually been folding postflop.
        counts = signal[1:]
        n = counts[:, FIRST].sum() + counts[:, LATER].sum()
        folds = counts[:, FOLD_FIRST].sum() + counts[:, FOLD_LATER].sum()
        if equity(d, p, r, SAMPLES) >= POST_VALUE:
            choice = MEDIUM
        else:
            mix *= support(n, folds, FOLD_LOW, FOLD_HIGH)
            choice = SMALL
    legal = actions(s)
    if choice >= len(legal) - 1 or legal[choice] == -2:
        return w
    out = (1 - mix) * w
    out[choice] += mix
    return out
