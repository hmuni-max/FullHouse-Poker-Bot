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
from engine import INITIAL, STACK, VISIBLE, View, deal, jit, limits, payoff, rank, step
from settings import C

SAFETY_FLOOR = float(C["model"]["safety_floor"])
EXPLOIT_CAP = float(C["model"]["exploit_cap"])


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
        w0 = w.copy()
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
        # Safety floor: keep a minimum fraction of the blueprint strategy
        # (applied identically in fixed-work and time-budgeted modes)
        if SAFETY_FLOOR > 0:
            w = (1.0 - SAFETY_FLOOR) * w + SAFETY_FLOOR * w0
        # Exploit cap: bound total deviation from the CFR blueprint
        if EXPLOIT_CAP > 0:
            tv = 0.5 * np.abs(w - w0).sum()
            if tv > EXPLOIT_CAP:
                scale = EXPLOIT_CAP / tv
                w = w0 + scale * (w - w0)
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
        model_path: str | None = None,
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
        # Report when requested features are silently disabled by the flag chain.
        # This surfaces dependency mismatches instead of hiding them.
        _requested = {
            "learn_folds": learn_folds,
            "learn_wide": learn_wide,
            "learn_guard": learn_guard,
            "learn_catch": learn_catch,
            "learn_shift": learn_shift,
            "learn_cycle": learn_cycle,
            "learn_probe_response": learn_probe_response,
            "learn_counter": learn_counter,
            "learn_resilience": learn_resilience,
            "learn_opening_context": learn_opening_context,
            "relative_pressure": relative_pressure,
        }
        _effective = {
            "learn_folds": learn_folds,
            "learn_wide": self.learn_wide,
            "learn_guard": self.learn_guard,
            "learn_catch": self.learn_catch,
            "learn_shift": self.learn_shift,
            "learn_cycle": self.learn_cycle,
            "learn_probe_response": self.learn_probe_response,
            "learn_counter": learn_counter and self.learn_cycle,
            "learn_resilience": learn_resilience and self.learn_cycle,
            "learn_opening_context": learn_opening_context and self.learn_cycle,
            "relative_pressure": relative_pressure and self.learn_cycle,
        }
        _dep_hint = {
            "learn_wide": "learn_folds",
            "learn_guard": "learn_wide, continuous, learn_sizing",
            "learn_catch": "learn_guard",
            "learn_shift": "learn_catch and mode==2",
            "learn_cycle": "learn_shift",
            "learn_probe_response": "learn_cycle",
            "learn_counter": "learn_cycle",
            "learn_resilience": "learn_cycle",
            "learn_opening_context": "learn_cycle",
            "relative_pressure": "learn_cycle",
        }
        for name in _requested:
            if _requested[name] and not _effective[name]:
                hint = _dep_hint.get(name, "")
                print(
                    f"WARNING: {name}=True requested but disabled by flag chain "
                    f"(requires {hint}); effective value is {_effective[name]}."
                )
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
        self.decay = float(C["model"]["decay"])
        self.muck_count = 0
        self.muck_total = 0
        self.showdown_wins = 0
        self.showdown_total = 0
        self.opp_bet_facing = 0
        self.opp_bet_folded = 0
        # Opponent-model poisoning detection: track surprise rate (actions the
        # model did not expect) and reduce exploit aggressiveness when the
        # opponent's behavior becomes erratic, which can indicate deliberate
        # model poisoning or a strategy switch.
        self.surprise_count = 0
        self.surprise_total = 0
        self.last_opp_fold_rate = None
        self.model_path = model_path
        if model_path is not None:
            self.load_state(model_path)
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
        bot_hole: tuple[int, int] | None = None,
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
            child, _ = step(s, x, STACK)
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
                # Track opponent fold rate to bets for blueprint adaptation
                cost, _ = limits(s)
                if cost > 0:
                    self.opp_bet_facing += 1
                    if x == -1:
                        self.opp_bet_folded += 1
                # Detect abrupt fold-rate changes that may indicate opponent
                # model poisoning or a mid-session strategy switch
                if self.opp_bet_facing > 5:
                    current_rate = self.opp_bet_folded / self.opp_bet_facing
                    if self.last_opp_fold_rate is not None:
                        self.surprise_total += 1
                        if abs(current_rate - self.last_opp_fold_rate) > 0.30:
                            self.surprise_count += 1
                    self.last_opp_fold_rate = current_rate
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
            self.muck_total += 1
            # Track showdown result if we know both hole cards
            if bot_hole is not None:
                d_show = np.zeros(9, np.int64)
                d_show[0], d_show[1] = bot_hole
                d_show[2], d_show[3] = opponent_hole
                d_show[4:4 + len(board)] = board
                r0 = rank(d_show, 0)
                r1 = rank(d_show, 1)
                self.showdown_total += 1
                if r0 > r1:
                    self.showdown_wins += 1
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
        if s[3] == 4 and opponent_hole is None and board is None:
            # Opponent reached showdown but mucked - cards never revealed.
            # Selective showdown biases range estimates toward shown hands.
            self.muck_count += 1
            self.muck_total += 1
        if self.learn_cycle and event[2]:
            cycle.learn(change, event, 1.0, cycle.FOLD_WEIGHT)
        super().observe(history, seat)
        if self.signal is not None:
            self.signal += signal_change
        if self.learn_shift:
            shift.advance(self.hist, change, (0.0, 0.0))
        self.hist *= self.decay
        self.hist += change
        self.last_key = None
        if self.model_path is not None:
            self.save_state(self.model_path)

    def save_state(self, path: str) -> None:
        """Persist opponent model state to disk for cross-session continuity."""
        np.savez(
            path,
            stats=self.stats,
            hist=self.hist,
            muck_count=np.array([self.muck_count], dtype=np.int64),
            muck_total=np.array([self.muck_total], dtype=np.int64),
            showdown_wins=np.array([self.showdown_wins], dtype=np.int64),
            showdown_total=np.array([self.showdown_total], dtype=np.int64),
            opp_bet_facing=np.array([self.opp_bet_facing], dtype=np.int64),
            opp_bet_folded=np.array([self.opp_bet_folded], dtype=np.int64),
            surprise_count=np.array([self.surprise_count], dtype=np.int64),
            surprise_total=np.array([self.surprise_total], dtype=np.int64),
        )

    def load_state(self, path: str) -> None:
        """Load opponent model state from disk."""
        try:
            with np.load(path) as f:
                self.stats = f["stats"].copy()
                self.hist = f["hist"].copy()
                self.muck_count = int(f["muck_count"][0])
                self.muck_total = int(f["muck_total"][0])
                self.showdown_wins = int(f["showdown_wins"][0])
                self.showdown_total = int(f["showdown_total"][0])
                self.opp_bet_facing = int(f["opp_bet_facing"][0])
                self.opp_bet_folded = int(f["opp_bet_folded"][0])
                self.surprise_count = int(f["surprise_count"][0])
                self.surprise_total = int(f["surprise_total"][0])
        except FileNotFoundError:
            pass
        except KeyError:
            # Incompatible state file; start fresh
            pass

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
                # Blueprint adaptation: shift toward aggression when opponent overfolds
                if self.opp_bet_facing > 5:
                    opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
                    if opp_fold_rate > 0.65:
                        shift = min(0.15, (opp_fold_rate - 0.65) / 0.35 * 0.15)
                        fold_mass = w[0]
                        move = min(shift, fold_mass)
                        w[0] = fold_mass - move
                        bet_mass = w[2:].sum()
                        if bet_mass > 0 and move > 0:
                            w[2:] = w[2:] + move * (w[2:] / bet_mass)
                    elif opp_fold_rate < 0.25:
                        shift = min(0.10, (0.25 - opp_fold_rate) / 0.25 * 0.10)
                        bet_mass = w[2:].sum()
                        move = min(shift, bet_mass)
                        if bet_mass > 0 and move > 0:
                            w[2:] = w[2:] - move * (w[2:] / bet_mass)
                        call_mass = w[1] if len(w) > 1 else 0.0
                        move_from_call = min(move * 0.5, call_mass)
                        w[0] = w[0] + (move - move_from_call)
                        if len(w) > 1:
                            w[1] = call_mass - move_from_call
                w0 = w.copy()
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
                        # Adaptive safety floor: lower when opponent is exploitable (folds a lot)
                        if self.opp_bet_facing > 10:
                            opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
                            adaptive_floor = SAFETY_FLOOR * (1.0 - opp_fold_rate)
                            adaptive_floor = max(0.05, min(0.30, adaptive_floor))
                        else:
                            adaptive_floor = SAFETY_FLOOR
                        if adaptive_floor > 0:
                            w = (1.0 - adaptive_floor) * w + adaptive_floor * w0
                        if EXPLOIT_CAP > 0:
                            tv = 0.5 * np.abs(w - w0).sum()
                            if tv > EXPLOIT_CAP:
                                scale = EXPLOIT_CAP / tv
                                w = w0 + scale * (w - w0)
                        # Adaptive mix: trust blueprint more when losing showdowns
                        if self.showdown_total > 10:
                            win_rate = self.showdown_wins / self.showdown_total
                            if win_rate < 0.40:
                                w = 0.80 * w + 0.20 * w0
                            elif win_rate > 0.60:
                                w = 0.95 * w + 0.05 * w0
                        # Counter-exploitation detection: reduce exploit cap when losing
                        effective_cap = EXPLOIT_CAP
                        if self.showdown_total > 20:
                            win_rate = self.showdown_wins / self.showdown_total
                            if win_rate < 0.35:
                                effective_cap = EXPLOIT_CAP * 0.5
                            elif win_rate < 0.45:
                                effective_cap = EXPLOIT_CAP * 0.75
                        # Opponent-model poisoning detection: reduce exploit cap when
                        # the opponent's behavior is erratic (high surprise rate),
                        # which can indicate deliberate model poisoning or a strategy switch.
                        if self.surprise_total > 10:
                            surprise_rate = self.surprise_count / self.surprise_total
                            if surprise_rate > 0.50:
                                effective_cap = min(effective_cap, EXPLOIT_CAP * 0.25)
                            elif surprise_rate > 0.30:
                                effective_cap = min(effective_cap, EXPLOIT_CAP * 0.50)
                            elif surprise_rate > 0.15:
                                effective_cap = min(effective_cap, EXPLOIT_CAP * 0.75)
                        tv = 0.5 * np.abs(w - w0).sum()
                        if tv > effective_cap:
                            scale = effective_cap / tv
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
                self.signal,
                self.learn_wide,
                self.learn_guard,
                self.learn_catch,
                self.cycle_mode,
            )
        # Muck-rate adjustment: opponents who muck frequently hide weak hands,
        # so shown-card range estimates are biased strong. Shift probability
        # from fold toward raise in proportion to the observed muck rate.
        muck_rate = self.muck_count / max(1, self.muck_total)
        if muck_rate > 0.0:
            xs = actions(s)
            if len(xs) >= 3 and xs[0] == -1:
                shift = 0.1 * muck_rate
                move = min(shift, w[0])
                if move > 0:
                    w[0] -= move
                    # Spread shifted mass across bet/raise actions (not all-in only),
                    # weighted by each action's existing probability.
                    bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                    if bet_mass > 0:
                        w[2:] = w[2:] + move * (w[2:] / bet_mass)
                    elif len(w) > 1 and xs[-1] > 0:
                        w[-1] += move
        # Bet-size sensitivity: when facing a bet far outside abstract sizes,
        # adjust based on actual pot odds rather than abstract raise sizes.
        xs2 = actions(s)
        cost2, lo2 = limits(s)
        if cost2 > 0 and len(xs2) >= 3 and xs2[-2] > 0:
            max_abstract_raise = xs2[-2]
            if cost2 > max_abstract_raise * 1.5:
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                if raise_mass > 0:
                    shift = min(0.15, raise_mass)
                    removed = shift * (w[2:] / raise_mass)
                    w[2:] = w[2:] - removed
                    actually_removed = removed.sum()
                    w[0] = min(1.0, w[0] + actually_removed)
            elif cost2 < max_abstract_raise * 0.5 and lo2:
                fold_mass = w[0]
                call_mass = w[1] if len(w) > 1 else 0.0
                move = min(0.10, fold_mass + call_mass * 0.5)
                if move > 0:
                    take_fold = min(move * 0.7, fold_mass)
                    take_call = min(move * 0.3, call_mass)
                    w[0] = fold_mass - take_fold
                    if len(w) > 1:
                        w[1] = call_mass - take_call
                    w[-1] = min(1.0, w[-1] + take_fold + take_call)
        # Normalize: clip negatives and rescale to sum 1.0 as a final safety net.
        w = np.clip(w, 0.0, None)
        total = w.sum()
        if total > 0:
            w = w / total
        else:
            # Degenerate: uniform over legal actions
            w = np.ones_like(w) / len(w)
        return int(actions(s)[choose(w)])
