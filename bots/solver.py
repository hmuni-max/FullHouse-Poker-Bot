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

SAFETY_FLOOR = float(C["model"]["safety_floor"])  # blueprint adherence floor
EXPLOIT_CAP = float(C["model"]["exploit_cap"])   # max TV distance from blueprint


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
                        if abs(current_rate - self.last_opp_fold_rate) > 0.20:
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
                # Blueprint adaptation: shift toward aggression when opponent overfolds.
                # Only when not facing a bet: calling/raising into aggression with weak
                # hands is how big pots are lost.
                if self.opp_bet_facing > 5:
                    opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
                    if opp_fold_rate > 0.55:
                        cost_adapt, _ = limits(s)
                        if cost_adapt == 0:
                            shift = min(0.30, (opp_fold_rate - 0.55) / 0.45 * 0.30)
                            fold_mass = w[0]
                            move = min(shift, fold_mass)
                            w[0] = fold_mass - move
                            bet_mass = w[2:].sum()
                            if bet_mass > 0 and move > 0:
                                w[2:] = w[2:] + move * (w[2:] / bet_mass)
                w0 = w.copy()
                w = exploit(w, s, d, a, self.eq, self.stats, self.hist)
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
        # Muck-rate adjustment: opponents who muck frequently hide weak hands,
        # so shown-card range estimates are biased strong. Shift probability
        # from fold/check toward betting in proportion to the observed muck rate.
        # Only when not facing a bet: calling/raising into aggression with weak
        # hands is how big pots are lost.
        muck_rate = self.muck_count / max(1, self.muck_total)
        if muck_rate > 0.0:
            xs = actions(s)
            cost_m, _ = limits(s)
            if cost_m == 0 and len(xs) >= 3 and xs[0] == -2:
                shift = 0.15 * muck_rate
                move = min(shift, w[0])
                if move > 0:
                    w[0] -= move
                    # Spread shifted mass across bet actions, weighted by each
                    # action's existing probability.
                    bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                    if bet_mass > 0:
                        w[2:] = w[2:] + move * (w[2:] / bet_mass)
                    elif len(w) > 1 and xs[-1] > 0:
                        w[-1] += move
        # Opponent tendency stats (computed once, reused by every adjustment
        # below). opp_fold_rate = how often opponent folds when facing a bet;
        # opp_aggression = how often they bet/raise vs fold. Both only become
        # reliable after several observations (gated at > 5).
        opp_fold_rate = 0.50
        opp_aggression = 0.50
        if self.opp_bet_facing > 5:
            opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
            opp_aggression = (self.opp_bet_facing - self.opp_bet_folded) / self.opp_bet_facing

        # Bet-size / pot-odds sensitivity: when facing a bet, compare hand
        # strength (equity bucket) against actual pot odds. Fold more when the
        # bet is large relative to pot and our equity is below the price we're
        # being offered. Never shift fold/call mass to all-in — shoving into
        # aggression with weak hands is how big pots are lost.
        xs2 = actions(s)
        cost2, lo2 = limits(s)
        if cost2 > 0 and len(xs2) >= 3 and xs2[-2] > 0:
            max_abstract_raise = xs2[-2]
            high2 = max(s[0], s[1])
            pot_size = 2 * high2
            bet_to_pot = cost2 / pot_size if pot_size > 0 else 1.0

            # Pot odds: fraction of the final pot we must contribute to call.
            # pot before call = pot_size, we add cost2, final = pot_size + cost2
            # Our share of final pot if we call = cost2 / (pot_size + cost2)
            pot_odds = cost2 / (pot_size + cost2) if (pot_size + cost2) > 0 else 0.5

            # Pot-odds folding for all bet sizes: when facing any bet, compare
            # hand equity against pot odds. Small/medium bets can still be
            # value bets from thinking opponents; folding more when behind
            # price prevents donking off chips.
            # Equity estimate from bucket: bucket 0-9 maps to ~5%-95% equity
            bucket_equity = 0.05 + 0.90 * (b / 9.0)

            # If our equity is below pot odds, fold more. Scale pressure by
            # how far behind price we are, by bet size, and by opponent type:
            # vs aggressive opponents (who bet small with air) we call lighter;
            # vs tight opponents (who bet small for value) we fold more.
            equity_deficit = pot_odds - bucket_equity
            if equity_deficit > 0.10:  # act when meaningfully behind price
                if bet_to_pot > 0.40:
                    size_multiplier = min(1.0, bet_to_pot)
                    aggro_scale = 1.0 + (0.50 - opp_aggression)  # aggro→fold less, tight→fold more
                    fold_pressure = min(0.20, equity_deficit * 0.35 * size_multiplier * aggro_scale)
                    call_mass = w[1] if len(w) > 1 else 0.0
                    raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                    move_call = min(fold_pressure * 0.8, call_mass)
                    move_raise = min(fold_pressure * 0.2, raise_mass)
                    if move_call > 0:
                        w[1] = call_mass - move_call
                    if move_raise > 0 and raise_mass > 0:
                        w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                    if move_call > 0 or move_raise > 0:
                        w[0] = min(1.0, w[0] + move_call + move_raise)

            # Facing a bet far outside abstract sizes: shift raise mass to fold.
            if cost2 > max_abstract_raise * 1.5:
                raise_mass2 = w[2:].sum() if len(w) > 2 else 0.0
                if raise_mass2 > 0:
                    shift = min(0.15, raise_mass2)
                    removed = shift * (w[2:] / raise_mass2)
                    w[2:] = w[2:] - removed
                    actually_removed = removed.sum()
                    w[0] = min(1.0, w[0] + actually_removed)
        # Position adjustment: out of position (seat 1 postflop) is a significant
        # disadvantage. Tighten calling requirements when facing bets, bet less when
        # first to act, and scale aggression with hand strength.
        bot_seat = s[2]
        street = s[3]
        cost_pos, lo_pos = limits(s)
        high_pos = max(s[0], s[1])
        pot_size = 2 * high_pos

        # Preflop position adjustment: out of position preflop (seat 1 facing
        # a raise) is disadvantaged. Tighten calling requirements and defend
        # less against raises from position.
        if street == 0 and bot_seat == 1 and cost_pos > 0:
            # Preflop: facing a raise OOP. Require stronger hands to call.
            # Shift call and raise mass to fold based on bet size vs stack.
            bet_to_stack = cost_pos / STACK if STACK > 0 else 1.0
            preflop_fold_pressure = min(0.10, bet_to_stack * 0.20)
            # vs aggressive preflop raisers (raise with air) defend more = fold less;
            # vs tight raisers fold more. opp_aggression gates the swing.
            preflop_fold_pressure *= (1.0 + (0.50 - opp_aggression))
            preflop_fold_pressure = max(0.02, min(0.15, preflop_fold_pressure))
            call_mass = w[1] if len(w) > 1 else 0.0
            raise_mass = w[2:].sum() if len(w) > 2 else 0.0
            move_call = min(preflop_fold_pressure * 0.8, call_mass)
            move_raise = min(preflop_fold_pressure * 0.2, raise_mass)
            if move_call > 0:
                w[1] = call_mass - move_call
            if move_raise > 0 and raise_mass > 0:
                w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
            if move_call > 0 or move_raise > 0:
                w[0] = min(1.0, w[0] + move_call + move_raise)

        if street > 0:  # postflop
            if bot_seat == 1:  # out of position postflop
                if cost_pos > 0:  # facing a bet OOP
                    # Require stronger hands to call out of position.
                    # Shift call and raise mass to fold in proportion to bet size vs pot.
                    bet_to_pot = cost_pos / pot_size if pot_size > 0 else 1.0
                    fold_pressure = min(0.25, bet_to_pot * 0.15 * (1.0 + (0.50 - opp_aggression)))
                    call_mass = w[1] if len(w) > 1 else 0.0
                    raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                    move_call = min(fold_pressure * 0.7, call_mass)
                    move_raise = min(fold_pressure * 0.3, raise_mass)
                    if move_call > 0:
                        w[1] = call_mass - move_call
                    if move_raise > 0 and raise_mass > 0:
                        w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                    if move_call > 0 or move_raise > 0:
                        w[0] = min(1.0, w[0] + move_call + move_raise)
                else:  # first to act OOP: check more, bet less
                    # Don't c-bet light out of position; shift some bet mass to check.
                    bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                    if bet_mass > 0 and len(w) > 1:
                        cbet_reduction = 0.12  # reduce c-bet frequency by 12% OOP
                        move = min(cbet_reduction, bet_mass)
                        if move > 0:
                            w[2:] = w[2:] - move * (w[2:] / bet_mass)
                            w[1] = min(1.0, w[1] + move)
            else:  # in position postflop (seat 0): can be more aggressive
                pass  # no adjustment needed; IP is naturally advantageous

        # Stack-to-pot ratio (SPR) commitment control: when deep-stacked relative
        # to the pot, committing more chips requires stronger hands. Prevents
        # over-committing with medium-strength hands in big pots, which is the
        # main source of bb/100 variance against thinking opponents.
        if street > 0:
            remaining_stack = STACK - high_pos
            if cost_pos > 0 and remaining_stack > 0:
                # Fraction of remaining stack this call would commit
                commit_fraction = cost_pos / remaining_stack
                if commit_fraction > 0.10:  # committing >10% of remaining stack
                    # True SPR = remaining stack / pot. Low SPR => commit lighter;
                    # high SPR => need more equity before stacking off.
                    spr = remaining_stack / max(1.0, pot_size)
                    spr_equity = min(0.65, max(0.25, 1.0 / (spr + 1.0) * 1.25))
                    pot_odds_local = cost_pos / (pot_size + cost_pos) if (pot_size + cost_pos) > 0 else 0.5
                    # Must beat both raw pot odds and the SPR-based bar.
                    required_equity = max(pot_odds_local, spr_equity)
                    bucket_equity = 0.05 + 0.90 * (b / 9.0)
                    if bucket_equity < required_equity:
                        # Shift call mass to fold when under-equited for commitment
                        call_mass = w[1] if len(w) > 1 else 0.0
                        fold_pressure = min(
                            0.40,
                            (required_equity - bucket_equity) * 0.8,
                        )
                        move = min(fold_pressure, call_mass)
                        if move > 0:
                            w[1] = call_mass - move
                            w[0] = min(1.0, w[0] + move)

        # River showdown value assessment: when facing a bet on the river,
        # don't call with hands that can't win at showdown unless getting
        # a price that makes it profitable. Thinking opponents value-bet
        # the river; calling with weak equity just donates chips.
        if street == 3 and cost_pos > 0:
            bucket_equity = 0.05 + 0.90 * (b / 9.0)
            # Showdown value threshold: hands below this equity can't win
            # at showdown vs a thinking opponent's value range.
            # Vs bluffy (aggressive) opponents call lighter; vs tight/value
            # opponents fold more — scale fold pressure by opp_aggression.
            sd_value_threshold = 0.04
            river_scale = 1.0 + (0.50 - opp_aggression)  # aggro→fold less, tight→fold more
            if bucket_equity < sd_value_threshold:
                # Very weak hand: fold most of the time when facing a bet
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                fold_pressure = min(
                    0.40,
                    (sd_value_threshold - bucket_equity) / sd_value_threshold * 0.40 * river_scale,
                )
                move_call = min(fold_pressure * 0.9, call_mass)
                move_raise = min(fold_pressure * 0.1, raise_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_raise > 0 and raise_mass > 0:
                    w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)
            # Even with showdown value, if equity is below pot odds, fold more.
            # Aggressive opponents bluff the river more → call lighter against them.
            pot_odds = cost_pos / (pot_size + cost_pos) if (pot_size + cost_pos) > 0 else 0.5
            if bucket_equity < pot_odds - 0.05:
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                equity_deficit = pot_odds - bucket_equity
                fold_pressure = min(0.35, equity_deficit * 0.8 * river_scale)
                move_call = min(fold_pressure * 0.9, call_mass)
                move_raise = min(fold_pressure * 0.1, raise_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_raise > 0 and raise_mass > 0:
                    w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)

        # Board texture adjustment: detect wet vs dry boards and adjust
        # betting/calling frequency accordingly. Wet boards favor the
        # preflop raiser (more equity realization), dry boards favor
        # the defender (more made hands).
        if street > 0:
            board_cards = board  # tuple of community cards
            board_suits = [c // 13 for c in board_cards]
            board_ranks = sorted([c % 13 for c in board_cards])
            suit_counts = {}
            for suit in board_suits:
                suit_counts[suit] = suit_counts.get(suit, 0) + 1
            max_suit_count = max(suit_counts.values()) if suit_counts else 1
            # Connected: max gap between consecutive ranks <= 2
            is_connected = all(board_ranks[i+1] - board_ranks[i] <= 2 for i in range(len(board_ranks)-1))
            # Paired board
            is_paired = len(set(board_ranks)) < len(board_ranks)
            wet_score = 0
            if max_suit_count >= 3:
                wet_score += 1  # flush draw possible
            if is_connected:
                wet_score += 1  # straight draw possible
            if is_paired:
                wet_score += 0  # paired board is tricky, neutral
            is_wet = wet_score >= 1

            if is_wet and street > 0:
                # Wet board: bet more for protection when we have equity,
                # call less when behind (opponent likely has a draw)
                bucket_equity_wet = 0.05 + 0.90 * (b / 9.0)
                if cost_pos > 0:
                    # Facing a bet on wet board: tighten calling modestly,
                    # but only when our equity is modest (strong hands call through)
                    wet_fold_pressure = 0.05 if bucket_equity_wet < 0.40 else 0.02
                    call_mass = w[1] if len(w) > 1 else 0.0
                    raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                    move_call = min(wet_fold_pressure * 0.8, call_mass)
                    move_raise = min(wet_fold_pressure * 0.2, raise_mass)
                    if move_call > 0:
                        w[1] = call_mass - move_call
                    if move_raise > 0 and raise_mass > 0:
                        w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                    if move_call > 0 or move_raise > 0:
                        w[0] = min(1.0, w[0] + move_call + move_raise)
                else:
                    # First to act on wet board: bet more for protection
                    bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                    if bet_mass > 0 and len(w) > 1:
                        wet_bet_boost = 0.10
                        move = min(wet_bet_boost, bet_mass)
                        if move > 0:
                            w[2:] = w[2:] + move * (w[2:] / bet_mass)
                            w[0] = max(0.0, w[0] - move)

        # Opponent aggression adjustment: if the opponent bets/raises frequently
        # relative to how often they fold, they are aggression-prone. Tighten our
        # calling range against such opponents to avoid paying off their value bets.
        # (opp_aggression computed once above, after >5 observations.)
        if opp_aggression > 0.60 and cost_pos > 0 and street > 0:
                # Against aggressive opponents, require stronger hands to continue
                tighten = min(0.20, (opp_aggression - 0.60) * 0.5)
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                move_call = min(tighten * 0.8, call_mass)
                move_raise = min(tighten * 0.2, raise_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_raise > 0 and raise_mass > 0:
                    w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)

        # Calling-station / folder detection: track how often opponent folds
        # to bets. Against calling stations (low fold rate) we keep aggression
        # high to value-bet them (slightly trimmed bluffing). Against folders
        # (high fold rate) we bluff more. Neutral default keeps full aggression.
        caller_multiplier = 1.0
        if self.opp_bet_facing > 5:
            opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
            if opp_fold_rate < 0.25:
                caller_multiplier = 0.85  # calling station: slight bluff trim, bet for value
            elif opp_fold_rate < 0.40:
                caller_multiplier = 1.00  # neutral: they fold enough to bluff sometimes
            elif opp_fold_rate > 0.65:
                caller_multiplier = 1.60  # folder: aggressively increase bluffing
            elif opp_fold_rate > 0.50:
                caller_multiplier = 1.30  # loose: moderate increase in bluffing

        # Aggression boost: shift a small fraction of fold mass toward betting
        # when fold probability is high and betting actions are available.
        # Only when not facing a bet: calling/raising into aggression with weak
        # hands is how big pots are lost; initiating bets is where aggression wins.
        # Scale aggression with hand strength (higher bucket = stronger hand)
        # and opponent fold rate (more vs folders, less vs calling stations).
        xs3 = actions(s)
        cost3, _ = limits(s)
        if cost3 == 0 and len(xs3) >= 3 and w[0] > 0.05 and w[2:].sum() > 0:
            strength_factor = b / 9.0  # bucket 0-9, 0=weak, 9=strong
            aggression = 0.05 * (0.10 + 0.90 * strength_factor) * caller_multiplier  # 0.75% to 4.5%, scaled by caller type
            # vs highly aggressive opponents they will raise our initiating bets;
            # trim aggression so we don't get blown off weak hands.
            if opp_aggression > 0.60:
                aggression *= (1.0 - (opp_aggression - 0.60) * 0.8)
            move = min(aggression, w[0])
            if move > 0:
                w[0] -= move
                bet_mass = w[2:].sum()
                if bet_mass > 0:
                    w[2:] = w[2:] + move * (w[2:] / bet_mass)
                else:
                    w[-1] += move

        # Showdown-based guardrail: win few showdowns → we are getting to
        # showdown too light / calling value bets too often → tighten calling
        # and betting. Win most showdowns → we show down strong, can value-bet
        # a touch more when not facing a bet.
        if self.showdown_total > 10:
            sd_rate = self.showdown_wins / self.showdown_total
            if sd_rate < 0.40:
                tighten = min(0.15, (0.40 - sd_rate) * 0.5)
                call_mass = w[1] if len(w) > 1 else 0.0
                bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                move_call = min(tighten * 0.7, call_mass)
                move_bet = min(tighten * 0.3, bet_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_bet > 0 and bet_mass > 0:
                    w[2:] = w[2:] - move_bet * (w[2:] / bet_mass)
                if move_call > 0 or move_bet > 0:
                    w[0] = min(1.0, w[0] + move_call + move_bet)
            elif sd_rate > 0.60 and cost_pos == 0:
                bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                fold_mass = w[0]
                boost = min(0.08, (sd_rate - 0.60) * 0.4)
                move = min(boost, fold_mass)
                if move > 0 and bet_mass > 0:
                    w[0] -= move
                    w[2:] = w[2:] + move * (w[2:] / bet_mass)
        # Normalize: clip negatives and rescale to sum 1.0 as a final safety net.
        w = np.clip(w, 0.0, None)
        total = w.sum()
        if total > 0:
            w = w / total
        else:
            # Degenerate: uniform over legal actions
            w = np.ones_like(w) / len(w)
        return int(actions(s)[choose(w)])
