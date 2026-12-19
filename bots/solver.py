"""Live adapter for the history blueprint, range solver and continuous bet sizing."""

import time

import numpy as np

from abstraction.cards import actions
from bots import cycle, guard, pressure, probing, shift, sizing, wide
from bots.commitment import capture, defend, profile
from bots.conditioning import estimate, exploit, preflop
from bots.deep import IT, WORLDS, solve
from bots.legacy import RANGE_N, LegacyBot, S, reseed
from bots.ranges import RAISED, replay
from cfr.arena import DEST
from cfr.core import choose, policy
from cfr.history import PATH, from_line, index
from cfr.holdem import ROOT, classify
from engine import INITIAL, VISIBLE, View, deal, jit, step
from settings import C


@jit
def strategy(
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
    signal=None,
    learn_wide=False,
    learn_guard=False,
    learn_catch=False,
    cycle_mode=0,
):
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
        w = defend(s, d, a, hist, b, table, w)
        if signal is not None:
            w = sizing.respond(w, s, d, eq, signal)
            w = pressure.adjust(w, s, signal)
            if learn_wide:
                w = wide.adjust(w, s, d, eq, hist, signal)
                if learn_guard:
                    w = guard.adjust(
                        w,
                        s,
                        d,
                        hist,
                        learn_catch,
                        a[s[3], RAISED] > 1,
                        signal,
                        cycle_mode,
                    )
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
        continuous: bool = True,
        learn_sizing: bool = True,
        learn_folds: bool = True,
        learn_wide: bool = True,
        learn_guard: bool = True,
        learn_catch: bool = True,
        learn_shift: bool = True,
        learn_cycle: bool = True,
        learn_probe_response: bool = True,
        learn_counter: bool = True,
        require_openings: bool = True,
        learn_resilience: bool = True,
        selective_counter: bool = True,
        learn_opening_context: bool = True,
        relative_pressure: bool = True,
    ):
        if mode not in (0, 1, 2) or seconds < 0:
            raise ValueError("invalid mode or budget")
        super().__init__(mode, seconds, seed)
        self.continuous = continuous
        self.learn_wide = learn_wide and learn_folds
        self.learn_guard = (
            learn_guard and self.learn_wide and continuous and learn_sizing
        )
        self.learn_catch = learn_catch and self.learn_guard
        self.learn_shift = learn_shift and self.learn_catch and mode == 2
        self.learn_cycle = learn_cycle and self.learn_shift
        self.learn_probe_response = learn_probe_response and self.learn_cycle
        self.cycle_mode = 2 if self.learn_cycle else 0
        if self.learn_probe_response:
            self.cycle_mode = 4
            if learn_counter:
                self.cycle_mode = 5
                if require_openings:
                    self.cycle_mode = (
                        (8 if selective_counter else 7) if learn_resilience else 6
                    )
                    if self.cycle_mode == 8 and learn_opening_context:
                        self.cycle_mode = 10 if relative_pressure else 9
        self.signal = (
            sizing.empty(learn_folds)
            if continuous and learn_sizing and mode == 2
            else None
        )
        self.hist = profile(continuous)
        if history_blueprint:
            self.rich = np.load(DEST if adversarial else PATH)["avg"]
        else:
            from cfr.history import expand

            self.rich = expand(self.avg)
        with np.load(ROOT / "matchups.npz") as f:
            self.bands, self.table = f["bands"], f["table"]
        s = step(step(INITIAL, 0), 0)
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
            self.signal,
            self.learn_wide,
            self.learn_guard,
            self.learn_catch,
            self.cycle_mode,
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

    def observe(
        self,
        history: tuple[int, ...],
        seat: int,
        *,
        opponent_hole: tuple[int, int] | None = None,
        board: tuple[int, ...] | None = None,
    ) -> None:
        """Commit observations only after a complete legal hand."""
        s = INITIAL
        change = profile(self.continuous)
        signal_change = sizing.empty(
            self.signal is not None and self.signal.shape[1] == pressure.COLUMNS
        )
        event = np.zeros(3)
        bets = np.zeros(4)
        if seat not in (0, 1):
            raise ValueError("invalid seat")
        for x in history:
            child = step(s, x)
            if s[2] != seat:
                if self.learn_cycle:
                    cycle.remember(event, s, x)
                if self.learn_probe_response:
                    probing.record(change, s, x)
                    if self.cycle_mode >= 7:
                        probing.record_open(
                            change, s, x, self.cycle_mode >= 8, self.cycle_mode >= 9
                        )
                capture(change, s, x)
                sizing.record_bet(bets, signal_change, s, x)
            s = child
        if s[3] != 4:
            raise ValueError("incomplete hand")
        if opponent_hole is not None or board is not None:
            if (
                s[6]
                or opponent_hole is None
                or board is None
                or len(board) != 5
                or len(opponent_hole) != 2
            ):
                raise ValueError("showdown requires a revealed hand and complete board")
            cards = tuple(opponent_hole) + tuple(board)
            if len(set(cards)) != 7 or not all(
                isinstance(x, (int, np.integer)) and 0 <= x < 52 for x in cards
            ):
                raise ValueError("invalid showdown cards")
            if self.signal is not None:
                sizing.reveal(
                    signal_change,
                    bets,
                    int(cards[0]),
                    int(cards[1]),
                    np.asarray(board, dtype=np.int64),
                    self.eq,
                )
                if self.learn_cycle:
                    cycle.reveal(
                        change,
                        event,
                        int(cards[0]),
                        int(cards[1]),
                        np.asarray(board, dtype=np.int64),
                        self.eq,
                    )
        if self.learn_cycle and event[2]:
            cycle.learn(change, event, 1.0, cycle.FOLD_WEIGHT)
        super().observe(history, seat)
        if self.signal is not None:
            self.signal += signal_change
        if self.learn_shift:
            shift.advance(self.hist, change, (0.0, 0.0))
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
                w = exploit(w, s, d, a, self.eq, self.stats, self.hist)
                w = defend(s, d, a, hist, b, self.table, w)
                if self.signal is not None:
                    w = sizing.respond(w, s, d, self.eq, self.signal)
                    w = pressure.adjust(w, s, self.signal)
                    if self.learn_wide:
                        w = wide.adjust(w, s, d, self.eq, hist, self.signal)
                        if self.learn_guard:
                            w = guard.adjust(
                                w,
                                s,
                                d,
                                hist,
                                self.learn_catch,
                                a[s[3], RAISED] > 1,
                                self.signal,
                                self.cycle_mode,
                            )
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
                self.signal,
                self.learn_wide,
                self.learn_guard,
                self.learn_catch,
                self.cycle_mode,
            )
        return int(actions(s)[choose(w)])
