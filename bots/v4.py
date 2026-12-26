"""Live adapter for the adversarial checkpoint and conditional range solver."""

import time

import numpy as np

from abstraction.cards import actions
from bots.conditioning import capture, estimate, exploit, preflop, profile
from bots.deep import IT, WORLDS, solve
from bots.legacy import RANGE_N, LegacyBot, S, reseed
from bots.ranges import replay
from cfr.arena import DEST
from cfr.core import choose, policy
from cfr.history import PATH, from_line, index
from cfr.holdem import ROOT, classify
from engine import INITIAL, STACK, VISIBLE, View, deal, jit, step
from settings import C

SAFETY_FLOOR = float(C["model"]["safety_floor"])
EXPLOIT_CAP = float(C["model"]["exploit_cap"])


@jit
def strategy(s, d, a, b, avg, c, eq, bands, table, stats, hist, mode, rich):
    """Shared policy for serving and fixed-work evaluation."""
    h = from_line(s, a)
    w = policy(rich[index(s, h, b)], actions(s))
    if mode == 0:
        return w
    if s[3]:
        data = estimate(s, d, a, hist, bands, c, WORLDS, RANGE_N, avg)
        w = solve(s, w, avg, data, b, IT, rich, h)
    else:
        w = preflop(s, a, hist, b, table, w)
    if mode == 2:
        w = exploit(w, s, d, a, eq, stats, hist)
    return w


class Bot(LegacyBot):
    """Use one instance per opponent. No policy switch based on PFR."""

    def __init__(
        self,
        mode: int = 2,
        seconds: float = S["seconds"],
        seed: int = C["seed"],
        adversarial: bool = False,
        history_blueprint: bool = True,
    ):
        if mode not in (0, 1, 2) or seconds < 0:
            raise ValueError("invalid mode or budget")
        super().__init__(mode, seconds, seed)
        self.hist = profile()
        if history_blueprint:
            self.rich = np.load(DEST if adversarial else PATH)["avg"]
        else:
            from cfr.history import expand

            self.rich = expand(self.avg)
        with np.load(ROOT / "matchups.npz") as f:
            self.bands, self.table = f["bands"], f["table"]
        s, _ = step(step(INITIAL, 0, STACK)[0], 0, STACK)
        a = replay((0, 0), s)
        d = deal(seed)
        strategy(
            s,
            d,
            a,
            0,
            self.avg,
            self.centers,
            self.eq,
            self.bands,
            self.table,
            self.stats,
            self.hist,
            mode,
            self.rich,
        )
        if seconds and mode:
            data = estimate(
                s, d, a, self.hist, self.bands, self.centers, 1, RANGE_N, self.avg
            )
            h = from_line(s, a)
            solve(
                s,
                policy(self.rich[index(s, h, 0)], actions(s)),
                self.avg,
                data,
                0,
                IT,
                self.rich,
                h,
            )

    def observe(self, history: tuple[int, ...], seat: int) -> None:
        """Commit observations only after a complete legal hand."""
        s = INITIAL
        change = profile()
        if seat not in (0, 1):
            raise ValueError("invalid seat")
        for x in history:
            child, _ = step(s, x, STACK)
            if s[2] != seat:
                capture(change, s, x)
            s = child
        if s[3] != 4:
            raise ValueError("incomplete hand")
        super().observe(history, seat)
        self.hist += change
        self.last_key = None

    def act(self, game_state: View) -> int:
        s, hole, board, history = game_state
        if s[3] >= 4 or len(board) != VISIBLE[s[3]] or len(hole) != 2:
            raise ValueError("incorrect view")
        if len(set(hole + board)) != 2 + len(board) or not all(
            0 <= c < 52 for c in hole + board
        ):
            raise ValueError("invalid cards")
        a = replay(history, s)
        d = np.zeros(9, np.int64)
        d[s[2] * 2 : s[2] * 2 + 2] = hole
        d[4 : 4 + len(board)] = board
        reseed(int(self.rng.integers(2**31)))
        end = time.perf_counter() + self.seconds
        token = (hole, board, s[2])
        if token != self.last_key or not s[4]:
            self.bucket_id = classify(d, s[2], s[3], self.centers)
            self.last_key = token
        b = self.bucket_id
        hist = self.hist if self.mode == 2 else profile()
        if self.seconds > 0 and self.mode and s[3]:
            h = from_line(s, a)
            w = policy(self.rich[index(s, h, b)], actions(s))
            data = estimate(
                s, d, a, hist, self.bands, self.centers, WORLDS, RANGE_N, self.avg
            )
            while time.perf_counter() < end:
                data += estimate(
                    s,
                    d,
                    a,
                    hist,
                    self.bands,
                    self.centers,
                    S["batch"],
                    RANGE_N,
                    self.avg,
                )
            w = solve(s, w, self.avg, data, b, IT, self.rich, h)
            if self.mode == 2:
                w0 = w.copy()
                w = exploit(w, s, d, a, self.eq, self.stats, self.hist)
                # Safety floor: keep at least 15% of blueprint strategy
                if SAFETY_FLOOR > 0:
                    w = (1.0 - SAFETY_FLOOR) * w + SAFETY_FLOOR * w0
                # Exploit cap: bound total deviation from blueprint at 30%
                if EXPLOIT_CAP > 0:
                    tv = 0.5 * np.abs(w - w0).sum()
                    if tv > EXPLOIT_CAP:
                        scale = EXPLOIT_CAP / tv
                        w = w0 + scale * (w - w0)
        else:
            w = strategy(
                s,
                d,
                a,
                b,
                self.avg,
                self.centers,
                self.eq,
                self.bands,
                self.table,
                self.stats,
                hist,
                self.mode,
                self.rich,
            )
        return int(actions(s)[choose(w)])
