"""Public adapter and fixed-work kernel shared by live and benchmark play."""

import time

import numpy as np

from abstraction.cards import actions
from bots.deep import IT, WORLDS, solve
from bots.legacy import RANGE_N, LegacyBot, S, reseed, resolve
from bots.model import PFR, SELECTIVE, adjust, bounds
from bots.ranges import AGGRESSOR, opening, posterior, replay
from cfr.core import choose, policy
from cfr.history import PATH, from_line, index
from cfr.holdem import ROOT, classify, key
from engine import INITIAL, STACK, VISIBLE, View, deal, jit, step
from settings import C

SAFETY_FLOOR = float(C["model"]["safety_floor"])
EXPLOIT_CAP = float(C["model"]["exploit_cap"])


@jit
def use_legacy(stats: np.ndarray) -> bool:
    """The narrow prior is unreliable against frequent preflop raisers."""
    return bounds(stats[PFR])[0] > SELECTIVE


@jit
def decide(s, d, a, b, avg, centers, eq, bands, table, stats, mode, rich=None):
    """Modes 0 blueprint, 1 deeper solver, 2 full, 3 range-only ablation."""
    h = from_line(s, a)
    w = policy(avg[key(s, b)] if rich is None else rich[index(s, h, b)], actions(s))
    if mode == 0:
        return w
    if not s[3]:
        w = opening(s, a, b, table, w)
    else:
        data = posterior(s, d, a, bands, centers, WORLDS, RANGE_N, avg)
        if mode == 3:
            w = resolve(s, w, avg, data[:, :2].copy(), SIMPLE_IT)
        else:
            w = solve(s, w, avg, data, b, IT, rich, h)
    if mode == 2:
        w0 = w.copy()
        w = adjust(w, s, d, eq, stats, int(a[0, AGGRESSOR]) - 1)
        # Safety floor: keep at least 15% of blueprint strategy
        if SAFETY_FLOOR > 0:
            w = (1.0 - SAFETY_FLOOR) * w + SAFETY_FLOOR * w0
        # Exploit cap: bound total deviation from blueprint at 30%
        if EXPLOIT_CAP > 0:
            tv = 0.5 * np.abs(w - w0).sum()
            if tv > EXPLOIT_CAP:
                scale = EXPLOIT_CAP / tv
                w = w0 + scale * (w - w0)
    return w


SIMPLE_IT = S["iterations"]


class Bot(LegacyBot):
    """Per-opponent adapter. Supply a public action history with each View."""

    def __init__(
        self,
        mode: int = 2,
        seconds: float = S["seconds"],
        seed: int = C["seed"],
        history_blueprint: bool = True,
    ):
        if mode not in (0, 1, 2) or seconds < 0:
            raise ValueError("invalid mode or budget")
        super().__init__(mode, seconds, seed)
        self.rich = np.load(PATH)["avg"] if history_blueprint else None
        with np.load(ROOT / "matchups.npz") as f:
            self.bands, self.table = f["bands"], f["table"]
        s, _ = step(step(INITIAL, 0, STACK)[0], 0, STACK)
        a = replay((0, 0), s)
        d = deal(seed)
        decide(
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
            mode,
            self.rich,
        )
        if seconds and mode:
            data = posterior(s, d, a, self.bands, self.centers, 1, RANGE_N, self.avg)
            solve(
                s,
                policy(self.avg[key(s, 0)], actions(s)),
                self.avg,
                data,
                0,
                IT,
                self.rich,
                from_line(s, a),
            )

    def act(self, game_state: View) -> int:
        """Choose a legal action using only hole cards, board and public history."""
        s, hole, board, history = game_state
        if s[3] >= 4 or len(board) != VISIBLE[s[3]] or len(hole) != 2:
            raise ValueError("incorrect view")
        if len(set(hole + board)) != 2 + len(board) or not all(
            0 <= c < 52 for c in hole + board
        ):
            raise ValueError("invalid cards")
        a = replay(history, s)
        if self.mode == 2 and use_legacy(self.stats):
            return super().act(game_state)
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
        if self.seconds > 0 and self.mode and s[3]:
            h = from_line(s, a)
            w = policy(
                self.avg[key(s, b)] if self.rich is None else self.rich[index(s, h, b)],
                actions(s),
            )
            data = posterior(
                s, d, a, self.bands, self.centers, WORLDS, RANGE_N, self.avg
            )
            while time.perf_counter() < end:
                data += posterior(
                    s, d, a, self.bands, self.centers, S["batch"], RANGE_N, self.avg
                )
            w = solve(s, w, self.avg, data, b, IT, self.rich, h)
            if self.mode == 2:
                w0 = w.copy()
                w = adjust(w, s, d, self.eq, self.stats, int(a[0, AGGRESSOR]) - 1)
                if SAFETY_FLOOR > 0:
                    w = (1.0 - SAFETY_FLOOR) * w + SAFETY_FLOOR * w0
                if EXPLOIT_CAP > 0:
                    tv = 0.5 * np.abs(w - w0).sum()
                    if tv > EXPLOIT_CAP:
                        scale = EXPLOIT_CAP / tv
                        w = w0 + scale * (w - w0)
        else:
            w = decide(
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
                self.mode,
                self.rich,
            )
        return int(actions(s)[choose(w)])
