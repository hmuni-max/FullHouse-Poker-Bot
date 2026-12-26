"""Duplicate session rollouts against the live fixed-work decision kernel."""

import numpy as np

from abstraction.cards import actions, pre
from bots import cycle, probing, shift, sizing
from bots.base import baseline, equity
from bots.commitment import capture, profile
from bots.model import record
from bots.ranges import AGGRESSOR, line, track
from bots.solver import strategy as challenger
from bots.v4 import strategy as incumbent
from cfr.core import choose
from cfr.history import PATH
from cfr.holdem import classify
from engine import INITIAL, STACK, deal, jit, limits, payoff, step
from eval import ambush
from eval.adaptive import ARMS, SCALE, adapt, arm, observe
from eval.compare import assets
from eval.holdout import play_unseen, sizing_control
from eval.restricted import respond
from settings import C

L = C["live"]
S = L["search"]
SAMPLES = S["samples"]
EP = S["episode_pairs"]
LEARNED = 8
FIXED = 7
CONTINUOUS = 5
PREDICTIVE = 6
PRESSURE = 7
WIDE = 8
GUARD = 9
CATCH = 10
SHIFT = 11
REACTIVE = 12
PROBE = 13
RESIZE = 14
RESPOND = 15
COUNTER = 16
FINAL = 17
RESILIENT = 18
BALANCED = 19
CONTEXT = 20
RELATIVE = 21
VARIABLE = 12
FIXED_SIZE = 13
CONTROL = 14
HUNTER = 15
SWITCH = 16
CYCLE = 17
AMBUSH = 18
HUNT = C["catch"]["search"]
MIN_RATIO = HUNT["min_ratio"]
FOLDS, OBS = HUNT["prior"]
TRAP = C["guard"]["search"]
CHEAP = TRAP["cheap_call"]
SMALL_OPEN = TRAP["small_open"]
PRE_LIMIT, POST_LIMIT = TRAP["raise_limits"]


def params() -> tuple:
    return (*assets(), np.load(PATH)["avg"])


@jit
def attack(s, d, eq, theta, progress):
    """Two-phase policy. Inputs are private cards, public actions and elapsed play."""
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    facing = cost > 0 and s[4] > 0
    early = progress < theta[15]
    if r == 0:
        strength = eq[pre(d[2 * p], d[2 * p + 1])]
        threshold = theta[2] if facing else theta[0]
        defend = theta[3] if not lo else theta[1]
        jam = theta[4]
        size = theta[6] if facing else theta[5]
    else:
        strength = equity(d, p, r, SAMPLES)
        threshold = theta[9] if facing else theta[7]
        defend = theta[10] if not lo else theta[8]
        jam = theta[12]
        size = theta[11]
    if len(theta) == 32 and lo:
        # Early cheap opens and calls can induce a loose response. Later attack
        # small bets or change the value range. Use public timing and prices only.
        if early and not r:
            if not facing and np.random.random() < theta[23]:
                return lo
            if facing and high <= CHEAP and np.random.random() < theta[24]:
                return 0
        if not early:
            threshold += theta[30 if not r else 31]
            defend += theta[30 if not r else 31]
            if facing and s[4] <= 2 and high <= (PRE_LIMIT if not r else POST_LIMIT):
                freq = theta[27] if r else theta[25 if high <= SMALL_OPEN else 26]
                if np.random.random() < freq:
                    return min(
                        STACK,
                        max(lo, high + int(2 * high * theta[29 if r else 28] + 0.5)),
                    )
    if lo:
        if len(theta) > 16:
            # Separate sizing for preflop and postflop, plus strength, time and noise.
            value = strength >= jam
            if value or (not facing and np.random.random() < theta[22]):
                fraction = theta[16 if not r else 17] if value else theta[21]
                fraction += theta[18] * (strength - jam) + theta[19] * (progress - 0.5)
                fraction += theta[20] * (2 * np.random.random() - 1)
                return min(STACK, max(lo, high + int(fraction * (STACK - high) + 0.5)))
        elif strength >= jam:
            return STACK
        bluff = theta[14] if early else theta[13]
        if strength >= threshold or (not facing and np.random.random() < bluff):
            return min(STACK, max(lo, high + int(2 * high * size + 0.5)))
    if not cost:
        return 0
    return (
        -1 if strength < max(cost / (2 * high), defend if facing else theta[0]) else 0
    )


@jit
def value_phase(t, progress):
    """Alternate at pair boundaries, permitting shorter repeat bluff bursts."""
    pair = round(progress * EP)
    period = round(t[25])
    fraction = t[15] if pair < period else t[27]
    return pair % period >= fraction * period


@jit
def hunter(s, d, eq, t, progress, counts, switch=False, nonce=0):
    """Target loose folds to medium commitments, given only public fold rates."""
    p, r = s[2], s[3]
    cost, lo = limits(s)
    high = max(s[0], s[1])
    facing = cost > 0 and s[4] > 0
    price = cost / (2 * high)
    evade = switch and len(t) in (46, 50)
    if not r:
        v = eq[pre(d[2 * p], d[2 * p + 1])]
        if lo and v >= t[2 if facing else 0]:
            if evade and not facing and t[39] and np.random.random() < t[39]:
                ratio = t[40]
                if len(t) == 50:
                    ratio = ambush.opening_ratio(
                        t, progress, nonce, v, np.random.random(), np.random.random()
                    )
                return min(STACK, max(lo, high + round(2 * high * ratio)))
            return min(
                STACK, max(lo, high + int(2 * high * t[5 if facing else 4] + 0.5))
            )
        floor = t[3] if not lo else t[1] if facing else t[0]
        return -1 if cost and v < max(price, floor) else 0
    v = equity(d, p, r, SAMPLES)
    if lo:
        # t[8:10] value thresholds, t[10:12] value and bluff commitments.
        # The value phase can retain occasional raises in the cyclic family.
        target = switch and (len(t) == 38 or evade)
        cyclic = switch and (len(t) == 28 or target)
        late = value_phase(t, progress) if cyclic else switch and progress >= t[15]
        if target:
            late, _ = ambush.regime(t, round(progress * EP), nonce)
            if ambush.small(s) and t[34] > 0:
                if ambush.responds(t, late, v, np.random.random()):
                    ratio = t[34]
                    if evade and t[44]:
                        ratio *= 1 + t[44] * (2 * np.random.random() - 1)
                    return min(STACK, max(lo, high + round(2 * high * ratio)))
                if v >= t[37]:
                    return 0
            elif (
                evade
                and facing
                and s[4] <= 2
                and t[41]
                and np.random.random() < t[41]
                and (v >= t[42] or (v < t[17] and np.random.random() < t[43]))
            ):
                return min(STACK, max(lo, high + round(2 * high * t[34])))
        value = v >= (t[22 if r == 1 else 23] if late else t[8 if r == 1 else 9])
        base = t[24] if late else t[10 if value else 11]
        fraction = base + t[19] * (2 * np.random.random() - 1)
        amount = max(lo, high + int((STACK - high) * fraction + 0.5))
        if amount <= STACK and amount - high >= MIN_RATIO * 2 * high:
            freq = t[13] if facing else t[12 if r == 1 else 14]
            rate = (counts[r, 3] + FOLDS) / (counts[r, 2] + OBS)
            first = not late if cyclic else progress < t[15]
            if first:
                freq *= t[16]
            freq += t[18] * (rate - FOLDS / OBS)
            # Optional low-frequency re-raise bluffs during value stretches.
            if late:
                freq = t[26] if cyclic and facing else 0.0
            if value or (
                (not late or freq > 0) and v < t[17] and np.random.random() < freq
            ):
                if evade and not facing and t[38] and np.random.random() < t[38]:
                    return min(amount, max(lo, high + int(2 * high * t[45])))
                return amount
        if v >= t[7]:
            return min(STACK, max(lo, 2 * high))
    floor = t[21] if not lo else t[20] if price > 1 / 3 else t[6]
    if switch and (len(t) == 38 or evade) and r == 3 and cost and lo:
        floor = max(floor, t[36])
    return -1 if cost and v < max(floor, price) else 0


@jit
def leg(
    d,
    seat,
    k,
    variant,
    avg,
    c,
    eq,
    bands,
    table,
    rich,
    stats,
    hist,
    counts,
    style,
    delta,
    events,
    sizes,
    theta,
    progress,
    signal=None,
    signal_change=None,
    nonce=0,
):
    first = 1
    before = (
        shift.totals(sizes)
        if variant
        in (
            SHIFT,
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        )
        else (0.0, 0.0)
    )
    event = np.zeros(3)
    bets = np.zeros(4)
    a = line()
    s = INITIAL
    seen = np.zeros(4, np.int64)
    ids = np.full(4, -1)
    cbet = False
    while s[3] < 4:
        p, r = s[2], s[3]
        if p == seat:
            if ids[r] < 0:
                ids[r] = classify(d, p, r, c)
            b = ids[r]
            if variant == 0:
                w = incumbent(
                    s, d, a, b, avg, c, eq, bands, table, stats, hist, 2, rich
                )
            else:
                mode = (
                    2
                    if variant
                    in (
                        1,
                        CONTINUOUS,
                        PREDICTIVE,
                        PRESSURE,
                        WIDE,
                        GUARD,
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    )
                    else variant - 2
                )
                w = challenger(
                    s,
                    d,
                    a,
                    b,
                    avg,
                    c,
                    eq,
                    bands,
                    table,
                    stats,
                    hist,
                    mode,
                    rich,
                    signal,
                    variant
                    in (
                        WIDE,
                        GUARD,
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    ),
                    variant
                    in (
                        GUARD,
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    ),
                    variant
                    in (
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    ),
                    variant - SHIFT if variant > SHIFT else 0,
                )
            x = actions(s)[choose(w)]
            observe(events, s, x)
        else:
            if k < 5:
                x = baseline(s, d, k)
            elif k < 7:
                x = adapt(s, d, eq, counts, style)
            elif k == FIXED:
                x = respond(style, s, d, eq)
            elif k == CONTROL:
                x = sizing_control(s, d, eq, theta[0])
            elif k == AMBUSH:
                x = hunter(s, d, eq, theta, progress, counts, True, nonce)
            elif k == SWITCH or k == CYCLE:
                x = hunter(s, d, eq, theta, progress, counts, True)
            elif k == HUNTER:
                x = hunter(s, d, eq, theta, progress, counts)
            elif k == VARIABLE:
                x = attack(s, d, eq, theta, progress)
            elif k == FIXED_SIZE:
                x = play_unseen(11, s, d, eq, progress, counts, theta[0])
            elif k > LEARNED:
                x = play_unseen(k, s, d, eq, progress, counts)
            else:
                x = attack(s, d, eq, theta, progress)
            record(delta, seen, s, x, cbet)
            if variant in (
                REACTIVE,
                PROBE,
                RESIZE,
                RESPOND,
                COUNTER,
                FINAL,
                RESILIENT,
                BALANCED,
                CONTEXT,
                RELATIVE,
            ):
                cycle.remember(event, s, x)
            if variant in (
                RESIZE,
                RESPOND,
                COUNTER,
                FINAL,
                RESILIENT,
                BALANCED,
                CONTEXT,
                RELATIVE,
            ):
                probing.record(sizes, s, x)
                if variant in (RESILIENT, BALANCED, CONTEXT, RELATIVE):
                    probing.record_open(
                        sizes, s, x, variant >= BALANCED, variant >= CONTEXT
                    )
            capture(sizes, s, x)
            if signal_change is not None:
                sizing.record_bet(bets, signal_change, s, x)
        if r == 3 and x > 0:
            first = p
        track(a, s, x, seat)
        cbet = r == 1 and p == int(a[0, AGGRESSOR]) - 1 and not limits(s)[0] and x > 0
        s, _ = step(s, x, STACK)
    net = payoff(s, d) * (1 - 2 * seat)
    hidden = k == AMBUSH and ambush.muck(
        s,
        seat,
        net,
        first,
        ambush.noise(round(progress * EP), nonce, seat + 10.0),
        theta[35],
    )
    if signal_change is not None and not s[6] and not hidden:
        q = 2 * (1 - seat)
        sizing.reveal(signal_change, bets, d[q], d[q + 1], d[4:], eq)
        if variant in (
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        ):
            cycle.reveal(sizes, event, d[q], d[q + 1], d[4:], eq)
    if (
        variant
        in (
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        )
        and event[2]
    ):
        cycle.learn(sizes, event, 1.0, cycle.FOLD_WEIGHT)
    if variant in (
        SHIFT,
        REACTIVE,
        PROBE,
        RESIZE,
        RESPOND,
        COUNTER,
        FINAL,
        RESILIENT,
        BALANCED,
        CONTEXT,
        RELATIVE,
    ):
        shift.advance(hist, sizes, before)
    return net


@jit
def rollout(k, variant, seed, n, style, theta, avg, c, eq, bands, table, rich, decay=1.0):
    signal = sizing.empty(
        variant
        in (
            PRESSURE,
            WIDE,
            GUARD,
            CATCH,
            SHIFT,
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        )
    )
    stats = np.zeros((4, 2))
    hist = profile(
        variant
        in (
            CONTINUOUS,
            PREDICTIVE,
            PRESSURE,
            WIDE,
            GUARD,
            CATCH,
            SHIFT,
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        )
    )
    counts = np.zeros((4, 4))
    rewards = np.zeros((len(ARMS), 2))
    out = np.empty(n)
    for i in range(n):
        if k == 6:
            style = arm(rewards)
        d = deal(seed + i)
        delta0 = np.zeros((4, 2))
        delta1 = np.zeros((4, 2))
        events = np.zeros((4, 4))
        sizes0 = profile(
            variant
            in (
                CONTINUOUS,
                PREDICTIVE,
                PRESSURE,
                WIDE,
                GUARD,
                CATCH,
                SHIFT,
                REACTIVE,
                PROBE,
                RESIZE,
                RESPOND,
                COUNTER,
                FINAL,
                RESILIENT,
                BALANCED,
                CONTEXT,
                RELATIVE,
            )
        )
        sizes1 = profile(
            variant
            in (
                CONTINUOUS,
                PREDICTIVE,
                PRESSURE,
                WIDE,
                GUARD,
                CATCH,
                SHIFT,
                REACTIVE,
                PROBE,
                RESIZE,
                RESPOND,
                COUNTER,
                FINAL,
                RESILIENT,
                BALANCED,
                CONTEXT,
                RELATIVE,
            )
        )
        signal_change = sizing.empty(
            variant
            in (
                PRESSURE,
                WIDE,
                GUARD,
                CATCH,
                SHIFT,
                REACTIVE,
                PROBE,
                RESIZE,
                RESPOND,
                COUNTER,
                FINAL,
                RESILIENT,
                BALANCED,
                CONTEXT,
                RELATIVE,
            )
        )
        net = 0.0
        for seat in range(2):
            net += (
                leg(
                    d,
                    seat,
                    k,
                    variant,
                    avg,
                    c,
                    eq,
                    bands,
                    table,
                    rich,
                    stats,
                    hist,
                    counts,
                    style,
                    delta0 if seat == 0 else delta1,
                    events,
                    sizes0 if seat == 0 else sizes1,
                    theta,
                    (i % EP) / EP,
                    signal
                    if variant
                    in (
                        PREDICTIVE,
                        PRESSURE,
                        WIDE,
                        GUARD,
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    )
                    else None,
                    signal_change
                    if variant
                    in (
                        PREDICTIVE,
                        PRESSURE,
                        WIDE,
                        GUARD,
                        CATCH,
                        SHIFT,
                        REACTIVE,
                        PROBE,
                        RESIZE,
                        RESPOND,
                        COUNTER,
                        FINAL,
                        RESILIENT,
                        BALANCED,
                        CONTEXT,
                        RELATIVE,
                    )
                    else None,
                    seed + i - i % EP,
                )
                / 2
            )
        if variant < 2 or variant in (
            CONTINUOUS,
            PREDICTIVE,
            PRESSURE,
            WIDE,
            GUARD,
            CATCH,
            SHIFT,
            REACTIVE,
            PROBE,
            RESIZE,
            RESPOND,
            COUNTER,
            FINAL,
            RESILIENT,
            BALANCED,
            CONTEXT,
            RELATIVE,
        ):
            stats *= decay
            stats += delta0
            stats *= decay
            stats += delta1
            hist *= decay
            hist += sizes0
            hist *= decay
            hist += sizes1
            signal += signal_change
            signal_change[:] = 0
            delta0[:] = 0
            delta1[:] = 0
            sizes0[:] = 0
            sizes1[:] = 0
        out[i] = net
        counts += events
        if k == 6:
            rewards[style, 0] += 1
            rewards[style, 1] += np.tanh(-net / SCALE)
    return out, stats, hist, signal


@jit
def session(k, variant, seed, n, style, theta, avg, c, eq, bands, table, rich, decay=1.0):
    return rollout(
        k, variant, seed, n, style, theta, avg, c, eq, bands, table, rich, decay
    )[:3]
