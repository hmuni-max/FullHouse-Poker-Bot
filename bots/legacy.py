"""Local Bayesian game with a single opponent reply and showdown leaves."""

import time

import numpy as np

from abstraction.cards import K, actions
from bots.base import equity, sample
from bots.model import adjust, record
from cfr.core import choose, policy, update
from cfr.holdem import ROOT, WIDTH, classify, key
from engine import INITIAL, STACK, VISIBLE, View, deal, jit, limits, rank, step
from settings import C

S = C["solve"]
WORLDS = S["worlds"]
RANGE_N = S["range_samples"]
IT = S["iterations"]
PRIOR = float(S["prior"])
MIX = S["mix"]
FLOOR = S["range_floor"]
POWER = S["range_power"]

SAFETY_FLOOR = float(C["model"]["safety_floor"])
EXPLOIT_CAP = float(C["model"]["exploit_cap"])


@jit
def worlds(s, d, centers, n):
    """Estimate mass and signed showdown expectation by opponent strength."""
    p, r = s[2], s[3]
    out = np.zeros((K, 2))
    odds = limits(s)[0] / (2 * max(s[0], s[1]))
    for _ in range(n):
        h = sample(d, p, r)
        strength = equity(h, 1 - p, r, RANGE_N)
        k = 0
        while (
            k < K - 1
            and strength > (centers[r - 1, k].mean() + centers[r - 1, k + 1].mean()) / 2
        ):
            k += 1
        weight = FLOOR + (1 - FLOOR) * strength ** (POWER * odds * 2)
        a, b = rank(h, p), rank(h, 1 - p)
        out[k, 0] += weight
        out[k, 1] += weight * (int(a > b) - int(a < b))
    return out


@jit
def resolve(s, base, avg, data, it):
    """Solve root vs fold/continue. A continuation checks down remaining cards."""
    xs = actions(s)
    total = data[:, 0].sum()
    own = base * PRIOR
    accum = np.zeros(WIDTH)
    other = np.zeros((WIDTH, K, 2))
    for j, x in enumerate(xs):
        if x <= 0:
            continue
        child, _ = step(s, x, STACK)
        opts = actions(child)
        for k in range(K):
            if not data[k, 0]:
                continue
            w = policy(avg[key(child, k)], opts)
            other[j, k, 0] = PRIOR * w[0]
            other[j, k, 1] = PRIOR * (1 - w[0])
    for i in range(1, it + 1):
        w = policy(own, xs)
        accum += w * i
        values = np.zeros(WIDTH)
        for j, x in enumerate(xs):
            if x == -2:
                continue
            if x == -1:
                values[j] = -s[s[2]] / 2
            elif x == 0:
                values[j] = max(s[0], s[1]) / 2 * data[:, 1].sum() / total
            else:
                for k in range(K):
                    mass, net = data[k, 0], data[k, 1]
                    if not mass:
                        continue
                    a, b = other[j, k, 0], other[j, k, 1]
                    f = a / (a + b) if a + b > 0 else 0.5
                    fold = max(s[0], s[1]) / 2
                    call = x / 2 * net / mass
                    ev = f * fold + (1 - f) * call
                    values[j] += ev * mass / total
                    other[j, k, 0] = max(0.0, a + w[j] * (ev - fold))
                    other[j, k, 1] = max(0.0, b + w[j] * (ev - call))
        update(own, w, values, xs)
    return base * (1 - MIX) + MIX * accum / accum.sum()


@jit
def blueprint(s, d, avg, centers):
    return policy(avg[key(s, classify(d, s[2], s[3], centers))], actions(s))


@jit
def fast(s, d, avg, centers, mode):
    base = blueprint(s, d, avg, centers)
    if mode and s[3]:
        return resolve(s, base, avg, worlds(s, d, centers, WORLDS), IT)
    return base


@jit
def reseed(seed: int) -> None:
    np.random.seed(seed)


class LegacyBot:
    """Call act with a redacted View. seconds=0 uses fixed-work evaluation."""

    def __init__(
        self, mode: int = 1, seconds: float = S["seconds"], seed: int = C["seed"]
    ):
        self.mode, self.seconds = mode, seconds
        self.avg = np.load(ROOT / "blueprint.npz")["avg"]
        self.centers = np.load(ROOT / "cards.npz")["centers"]
        self.last_key = None
        self.stats = np.zeros((4, 2))
        self.decay = float(C["model"]["decay"])
        self.eq = np.load(ROOT / "cards.npz")["eq"]
        self.rng = np.random.default_rng(seed)
        s, _ = step(step(INITIAL, 0, STACK)[0], 0, STACK)
        d = deal(seed)
        fast(s, d, self.avg, self.centers, 1)
        resolve(
            s,
            blueprint(s, d, self.avg, self.centers),
            self.avg,
            worlds(s, d, self.centers, 1),
            IT,
        )
        choose(np.ones(1))
        reseed(seed)

    def observe(self, history: tuple[int, ...], seat: int) -> None:
        """Supply one complete hand after play, with our seat."""
        s = INITIAL
        seen = np.zeros(4, np.int64)
        raiser = -1
        cbet = False
        self.stats *= self.decay
        for x in history:
            if s[2] != seat:
                record(self.stats, seen, s, x, cbet)
            if not s[3] and x > 0:
                raiser = s[2]
            cbet = s[3] == 1 and s[2] == raiser and not limits(s)[0] and x > 0
            s, _ = step(s, x, STACK)

    def act(self, game_state: View) -> int:
        s, hole, board, _ = game_state
        if s[3] >= 4 or len(board) != VISIBLE[s[3]] or len(hole) != 2:
            raise ValueError("incorrect view")
        if len(set(hole + board)) != 2 + len(board) or not all(
            0 <= c < 52 for c in hole + board
        ):
            raise ValueError("invalid cards")
        d = np.zeros(9, np.int64)
        d[s[2] * 2 : s[2] * 2 + 2] = hole
        d[4 : 4 + len(board)] = board
        reseed(int(self.rng.integers(2**31)))
        end = time.perf_counter() + self.seconds
        token = (hole, board, s[2])
        if token != self.last_key or not s[4]:
            self.bucket_id = classify(d, s[2], s[3], self.centers)
            self.last_key = token
        w = policy(self.avg[key(s, self.bucket_id)], actions(s))
        if self.seconds > 0 and self.mode and s[3]:
            data = worlds(s, d, self.centers, WORLDS)
            while time.perf_counter() < end:
                data += worlds(s, d, self.centers, S["batch"])
            w = resolve(s, w, self.avg, data, IT)
        elif self.mode and s[3]:
            w = resolve(s, w, self.avg, worlds(s, d, self.centers, WORLDS), IT)
        if self.mode == 2:
            h = INITIAL
            raiser = -1
            for x in game_state.history:
                if h[3]:
                    break
                if x > 0:
                    raiser = h[2]
                h, _ = step(h, x, STACK)
            w0 = w.copy()
            w = adjust(w, s, d, self.eq, self.stats, raiser)
            # Safety floor: keep at least 15% of blueprint strategy
            if SAFETY_FLOOR > 0:
                w = (1.0 - SAFETY_FLOOR) * w + SAFETY_FLOOR * w0
            # Exploit cap: bound total deviation from blueprint at 30%
            if EXPLOIT_CAP > 0:
                tv = 0.5 * np.abs(w - w0).sum()
                if tv > EXPLOIT_CAP:
                    scale = EXPLOIT_CAP / tv
                    w = w0 + scale * (w - w0)
        return int(actions(s)[choose(w)])
