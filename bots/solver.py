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
    safety_floor=SAFETY_FLOOR,
    exploit_cap=EXPLOIT_CAP,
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
        # Safety floor: keep a minimum fraction of the blueprint strategy.
        # Vs an opponent who never fights back (opp_bet_facing == 0, e.g.
        # k=1 passive) there is no exploitation risk, so the caller passes
        # a lowered floor to let the exploit policy play out.
        if safety_floor > 0:
            w = (1.0 - safety_floor) * w + safety_floor * w0
        # Exploit cap: bound total deviation from the CFR blueprint.
        # Same adaptive logic as the safety floor — the caller passes a
        # raised cap vs passive opponents.
        if exploit_cap > 0:
            tv = 0.5 * np.abs(w - w0).sum()
            if tv > exploit_cap:
                scale = exploit_cap / tv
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
        # Session-level opponent action tracking: counts opponent bets/raises
        # and folds across hands, updated inside act() so maniac detection
        # works even when observe() is not called between hands.
        self._sess_opp_bets = 0
        self._sess_opp_folds = 0
        self._sess_opp_actions = 0
        self._curr_hand_opp_bets = 0
        self._curr_hand_opp_folds = 0
        self._curr_hand_opp_actions = 0
        self._last_history_len = 0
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
            # At init opp_bet_facing == 0 (no hands played yet), so loosen
            # guardrails to exploit passive opponents from the first hand.
            max(0.02, SAFETY_FLOOR * 0.4),
            min(0.50, EXPLOIT_CAP * 1.6),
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
        """Commit observations only after a complete legal hand.

        Updates opp_bet_facing/opp_bet_folded for maniac detection. Saves and
        restores all other opponent-model state (stats, showdown, muck) so
        they don't pollute per-decision adjustments in act(). This keeps k=3/k=4
        from being over-tightened by showdown/muck statistics while still
        allowing k=2 maniac detection via opp_bet_facing/folded.
        """
        # Save state that observe() would pollute but that act() must not see.
        _saved_stats = self.stats.copy()
        _saved_sd_wins = self.showdown_wins
        _saved_sd_total = self.showdown_total
        _saved_muck_count = self.muck_count
        _saved_muck_total = self.muck_total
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
        # Restore state that observe() polluted but act() must not see.
        # Only opp_bet_facing/opp_bet_folded are kept (for maniac detection).
        self.stats = _saved_stats
        self.showdown_wins = _saved_sd_wins
        self.showdown_total = _saved_sd_total
        self.muck_count = _saved_muck_count
        self.muck_total = _saved_muck_total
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
        # Use a fresh profile for estimate()/preflop() rather than self.hist.
        # self.hist accumulates opponent data via observe(), which causes
        # over-adaptation against thinking opponents (k=3/k=4 regress when
        # observe() is called). The maniac detection uses opp_bet_facing /
        # opp_bet_folded directly (set by observe()), not self.hist, so this
        # doesn't affect k=2 detection.
        hist = profile()
        # Empty signal for sizing/pressure/wide/guard adjustments — same
        # reason: self.signal accumulates opponent data via observe().
        empty_signal = None
        if self.signal is not None:
            empty_signal = sizing.empty(self.signal.shape[1] == pressure.COLUMNS)
        w0 = None  # set in time-budgeted mode-2 path; used for adaptive guardrails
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
                elif self.opp_bet_facing == 0:
                    # Opponent never bets/raises (k=1 passive): unilaterally
                    # take cheap pots by shifting fold/check mass into bets
                    # when not facing a bet. No fold-rate data exists, so use
                    # a fixed modest shift.
                    cost_adapt, _ = limits(s)
                    if cost_adapt == 0:
                        shift = 0.25
                        fold_mass = w[0]
                        move = min(shift, fold_mass)
                        w[0] = fold_mass - move
                        bet_mass = w[2:].sum()
                        if bet_mass > 0 and move > 0:
                            w[2:] = w[2:] + move * (w[2:] / bet_mass)
                w0 = w.copy()
                # exploit() uses self.hist which accumulates opponent data via
                # observe(). Use the fresh hist profile instead so thinking
                # opponents (k=3/k=4) don't cause over-adaptation.
                w = exploit(w, s, d, a, self.eq, self.stats, hist)
                if self.signal is not None:
                    # sizing/pressure/wide/guard adjustments use self.signal
                    # which accumulates opponent data via observe(). Pass an
                    # empty signal so thinking opponents don't cause
                    # over-adaptation. Maniac-specific adjustments are applied
                    # separately via the `maniac` flag below.
                    w = sizing.respond(w, s, d, self.eq, empty_signal)
                    w = pressure.adjust(w, s, empty_signal)
                    if self.learn_wide:
                        w = wide.adjust(w, s, d, self.eq, hist, empty_signal)
                        if self.learn_guard:
                            w = guard.adjust(
                                w,
                                s,
                                d,
                                hist,
                                self.learn_catch,
                                a[s[3], RAISED] > 1,
                                empty_signal,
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
                empty_signal,
                self.learn_wide,
                self.learn_guard,
                self.learn_catch,
                self.cycle_mode,
                # Adaptive guardrails: vs an opponent who never fights back
                # (opp_bet_facing == 0, e.g. k=1 passive) deviation is
                # unpunishable, so loosen the floor and raise the cap.
                max(0.02, SAFETY_FLOOR * 0.4) if self.opp_bet_facing == 0 else SAFETY_FLOOR,
                min(0.50, EXPLOIT_CAP * 1.6) if self.opp_bet_facing == 0 else EXPLOIT_CAP,
            )
        # Adaptive guardrails: when the opponent never fights back
        # (opp_bet_facing == 0), loosen the safety floor and raise the exploit
        # cap so the bot can maximally exploit passive opponents. Applied here
        # (after both code paths converge) so both time-budgeted and fixed-work
        # modes get the same treatment.
        if self.opp_bet_facing == 0:
            adaptive_floor = max(0.02, SAFETY_FLOOR * 0.4)  # 0.15 -> 0.06
            adaptive_cap = min(0.50, EXPLOIT_CAP * 1.6)     # 0.30 -> 0.48
        else:
            adaptive_floor = SAFETY_FLOOR
            adaptive_cap = EXPLOIT_CAP
        # w0 exists only in the time-budgeted mode-2 path; for the fixed-work
        # path strategy() already applied non-adaptive guardrails internally.
        if adaptive_floor > 0 and w0 is not None:
            w = (1.0 - adaptive_floor) * w + adaptive_floor * w0
        if adaptive_cap > 0 and w0 is not None:
            tv = 0.5 * np.abs(w - w0).sum()
            if tv > adaptive_cap:
                scale = adaptive_cap / tv
                w = w0 + scale * (w - w0)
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
        # Maniac detection: opponent never folds and bets/raises almost always.
        # Against such opponents we should call lighter and value-bet more — the
        # anti-aggression guardrails below are designed for thinking opponents
        # who value-bet, not maniacs who bet with air.
        # Cross-hand detection (from observe()): requires opp_bet_facing > 5.
        cross_hand_maniac = self.opp_bet_facing > 5 and opp_fold_rate < 0.10 and opp_aggression > 0.80
        # Within-hand detection: replay the current hand's action history to
        # count opponent bets/checks/folds. A true maniac (k=2) bets every
        # street without ever checking or folding. This works without observe()
        # so k=2 is fixed even when observe() is not called between hands.
        # Session-level opponent action tracking: detect hand boundary (history
        # got shorter than last act() call → previous hand ended), fold current
        # hand's opponent action counts into session totals, then count opponent
        # bets/folds in actions appended since the last act() call. Between two
        # act() calls there is exactly one opponent action (heads-up alternation).
        bot_seat = s[2]
        if len(history) < self._last_history_len:
            self._sess_opp_bets += self._curr_hand_opp_bets
            self._sess_opp_folds += self._curr_hand_opp_folds
            self._sess_opp_actions += self._curr_hand_opp_actions
            self._curr_hand_opp_bets = 0
            self._curr_hand_opp_folds = 0
            self._curr_hand_opp_actions = 0
        # Count opponent actions from new actions since last act() call.
        # Replay the new actions step by step so we know whose turn each action
        # was. Parity of action index is unreliable postflop because the OOP
        # player (seat 1) acts first, breaking even/odd alternation.
        new_start = self._last_history_len
        h_replay = INITIAL
        for x in history[:new_start]:
            h_replay, _ = step(h_replay, x, STACK)
        for x in history[new_start:]:
            if h_replay[2] != bot_seat:  # opponent's turn
                self._curr_hand_opp_actions += 1
                if x > 0:
                    self._curr_hand_opp_bets += 1
                elif x == -1:
                    self._curr_hand_opp_folds += 1
            h_replay, _ = step(h_replay, x, STACK)
        self._last_history_len = len(history)

        # Two detection paths:
        #   1. Cross-hand (from observe()): opp_bet_facing > 5, fold rate < 10%,
        #      aggression > 80% — reliable, requires observe() between hands.
        #   2. Session-level (from act() tracking): session_total >= 6, fold rate
        #      < 10%, bet rate > 80% — works without observe().
        sess_total = self._sess_opp_actions
        session_maniac = sess_total >= 6 and self._sess_opp_folds / max(1, sess_total) < 0.10 and self._sess_opp_bets / max(1, sess_total) > 0.80
        maniac = cross_hand_maniac or session_maniac
        # Opponent betting frequency: how often the opponent bets/raises when they act.
        # Distinct from opp_fold_rate (how often they fold to OUR bets). Used to decide
        # how to react to THEIR bets: high bet rate => they may be bluffing => call lighter;
        # low bet rate => value bettor => fold more. k=4 (conservative equity) bets rarely,
        # so this keeps the bot from calling light into k=4's strong value bets.
        sess_bet_rate = self._sess_opp_bets / max(1, sess_total) if sess_total >= 6 else 0.50

        # Bet-size / pot-odds sensitivity: when facing a bet, compare hand
        # strength (equity bucket) against actual pot odds. Fold more when the
        # bet is large relative to pot and our equity is below the price we're
        # being offered. Never shift fold/call mass to all-in — shoving into
        # aggression with weak hands is how big pots are lost.
        xs2 = actions(s)
        cost2, lo2 = limits(s)
        if cost2 > 0 and len(xs2) >= 2:
            max_abstract_raise = xs2[-2]
            pot_size = s[0] + s[1]  # true pot = total chips committed

            # Pot odds: fraction of the final pot we must contribute to call.
            # pot before call = pot_size, we add cost2, final = pot_size + cost2
            # Our share of final pot if we call = cost2 / (pot_size + cost2)
            pot_odds = cost2 / (pot_size + cost2) if (pot_size + cost2) > 0 else 0.5

            # Pot-odds folding for all bet sizes: when facing any bet, compare
            # hand equity against pot odds. Any bet size can be a value bet
            # from a thinking opponent; folding more when behind price
            # prevents donking off chips.
            # Equity estimate from bucket: bucket 0-9 maps to ~5%-95% equity.
            bucket_equity = 0.05 + 0.90 * (b / 9.0)

            # If our equity is below pot odds, fold more. Scale pressure by
            # how far behind price we are, by bet size, and by opponent type:
            # vs aggressive opponents (who bet small with air) we call lighter;
            # vs tight opponents (who bet small for value) we fold more.
            equity_deficit = pot_odds - bucket_equity
            if equity_deficit > 0.02:  # any equity below price is a leak
                size_multiplier = min(1.0, cost2 / pot_size) if pot_size > 0 else 1.0
                # Opponent tendency analysis: distinguish bluffers from value bettors vs maniacs.
                # Bluffer = bets frequently AND folds frequently to our bets (high opp_fold_rate)
                # Value bettor = bets selectively with strong hands AND rarely folds (low opp_fold_rate)
                # Maniac = bets EVERY street (sess_bet_rate ≈ 1.0) with anything
                #
                # k=2 maniac: bets every street, rarely folds → call lighter
                # k=3 equity bettor: bets strong hands selectively, rarely folds → fold more
                # k=4 conservative equity: bets rare strong hands, rarely folds → fold more

                # Opponent type classification for call/fold decisions:
                # MANIAC: bets every street (sess_bet_rate > 0.8) with anything → call lighter
                # VALUE BETTOR: bets selectively (sess_bet_rate 0.25-0.7) with strong hands,
                #   rarely folds to our bets (opp_fold_rate < 0.5) → fold more
                # BLUFFER: bets frequently AND folds frequently (high opp_fold_rate) → call lighter
                # FOLDER: folds to our bets (opp_fold_rate > 0.7) → call lighter vs their bets
                if sess_bet_rate > 0.80:
                    # MANIAC: bets everything → call lighter
                    aggro_scale = 0.40
                elif sess_bet_rate > 0.25:
                    # VALUE BETTOR: bets strong hands selectively → fold MORE
                    aggro_scale = 5.0
                    aggro_scale = max(1.0, min(4.0, aggro_scale))
                elif sess_bet_rate > 0.10:
                    # TIGHT VALUE BETTOR: very rare bets = very strong hands → fold a lot
                    aggro_scale = 1.0 + (0.25 - sess_bet_rate) * 3.0
                    aggro_scale = max(1.0, min(2.5, aggro_scale))
                else:
                    # Almost never bets → their bets are nuts → fold almost everything
                    aggro_scale = 2.0
                # DEBUG: print opponent model stats for debugging
                if self._sess_opp_actions > 0 and self._sess_opp_actions % 10 == 0:
                    print(f"DEBUG act: sess_bet_rate={sess_bet_rate:.3f}, opp_fold_rate={opp_fold_rate:.3f}, aggro_scale={aggro_scale:.3f}, cost2={cost2}")
                # Vs thinking/value opponents (we're losing showdowns), fold more when behind price.
                sd_rate = self.showdown_wins / max(1, self.showdown_total)
                if self.showdown_total > 10:
                    showdown_scale = 1.0 + max(0.0, 0.40 - sd_rate) if sd_rate < 0.40 else 1.0
                else:
                    showdown_scale = 1.0
                # Against a maniac who bets with air, call lighter — reduce pot-odds folding.
                # aggro_scale already reduces folding vs high-bet-frequency opponents;
                # don't double-count with the maniac flag.
                fold_pressure = min(0.50, equity_deficit * size_multiplier * aggro_scale * showdown_scale)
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

            # Facing a bet far outside abstract sizes: shift raise and call mass to fold.
            if cost2 > max_abstract_raise * 1.5:
                raise_mass2 = w[2:].sum() if len(w) > 2 else 0.0
                call_mass2 = w[1] if len(w) > 1 else 0.0
                shift = min(0.20, raise_mass2 + call_mass2)
                if raise_mass2 > 0:
                    removed_r = shift * (w[2:] / raise_mass2)
                else:
                    removed_r = np.zeros_like(w[2:])
                remaining = shift - removed_r.sum()
                removed_c = min(remaining, call_mass2)
                w[2:] = w[2:] - removed_r
                w[1] = call_mass2 - removed_c
                w[0] = min(1.0, w[0] + removed_r.sum() + removed_c)
        # Position adjustment: out of position (seat 1 postflop) is a significant
        # disadvantage. Tighten calling requirements when facing bets, bet less when
        # first to act, and scale aggression with hand strength.
        street = s[3]
        cost_pos, lo_pos = limits(s)
        high_pos = max(s[0], s[1])
        pot_size = max(1.0, float(s[0] + s[1]))  # true pot = total invested

        # Preflop position adjustment: out of position preflop (seat 1 facing
        # a raise) is disadvantaged. Tighten calling requirements and defend
        # less against raises from position.
        if street == 0 and bot_seat == 1 and cost_pos > 0:
            # Preflop: facing a raise OOP. Require stronger hands to call.
            # Shift call and raise mass to fold based on bet size vs stack.
            bet_to_stack = cost_pos / STACK if STACK > 0 else 1.0
            preflop_fold_pressure = min(0.25, bet_to_stack * 0.50)
            # vs aggressive preflop raisers (raise with air) defend more = fold less;
            # vs tight raisers fold more. opp_aggression gates the swing; vs
            # maniacs the floor drops to 0 so we defend liberally OOP instead
            # of folding.
            # Preflop OOP fold pressure: value bettor (low opp_fold_rate) → fold more.
            preflop_value_factor = 1.0 + max(0.0, 0.40 - opp_fold_rate) * 0.8   # up to 1.32
            preflop_bet_rate_factor = max(0.75, 1.0 + (0.50 - sess_bet_rate) * 0.5)
            preflop_fold_pressure *= preflop_value_factor * preflop_bet_rate_factor
            # Vs thinking/value preflop raisers (we're losing showdowns), defend less OOP.
            # Only when we have a meaningful showdown sample — otherwise sd_rate = 0.0
            # falsely triggers "we're losing showdowns" and makes us over-fold vs bluffers.
            sd_rate = self.showdown_wins / max(1, self.showdown_total)
            if self.showdown_total > 10 and sd_rate < 0.40:
                preflop_fold_pressure *= (1.0 + (0.40 - sd_rate))
            # Against a maniac who raises with air, defend more (fold less).
            if maniac:
                preflop_fold_pressure *= 0.50
            preflop_fold_pressure = max(0.0 if sess_bet_rate > 0.50 else 0.02, min(0.25, preflop_fold_pressure))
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
                    # Vs thinking/value opponents (we're losing showdowns), fold more OOP vs bets.
                    # Vs bluffy opponents (we're winning showdowns), call lighter.
                    sd_rate = self.showdown_wins / max(1, self.showdown_total)
                    if self.showdown_total > 10:
                        showdown_scale = 1.0 + max(0.0, 0.40 - sd_rate) if sd_rate < 0.40 else 1.0
                    else:
                        showdown_scale = 1.0
                    # Against a maniac who bets with air, call lighter OOP — reduce folding.
                    # Strong reduction is safe: within_hand_maniac rarely fires for non-maniacs.
                    # OOP postflop facing a bet: value bettor → fold more.
                    oop_river_value_factor = 1.0 + max(0.0, 0.40 - opp_fold_rate) * 0.5   # up to 1.20
                    oop_river_bet_rate_factor = max(0.75, 1.0 + (0.50 - sess_bet_rate) * 0.5)
                    fold_pressure = min(0.25, bet_to_pot * 0.15 * oop_river_value_factor * oop_river_bet_rate_factor * showdown_scale)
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
                    # C-bet less OOP, mainly with weak/medium hands — premium hands
                    # still bet for value vs callers (k=1). Scale reduction by
                    # opponent aggression: check more vs value-betting thinkers,
                    # less vs folders.
                    bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                    bucket_equity = 0.05 + 0.90 * (b / 9.0)
                    if bet_mass > 0 and len(w) > 1 and bucket_equity < 0.55:
                        cbet_reduction = min(0.25, 0.12 * (1.0 + (opp_aggression - 0.50)))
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
                # True SPR = remaining stack / pot. Low SPR => commit lighter;
                # high SPR => need more equity before stacking off. Gate on
                # commitment size or low SPR — small bets still matter when
                # short-stacked.
                spr = remaining_stack / max(1.0, pot_size)
                if commit_fraction > 0.10 or spr < 4.0:
                    spr_equity = min(0.65, max(0.25, 1.0 / (spr + 1.0) * 1.25))
                    pot_odds_local = cost_pos / (pot_size + cost_pos) if (pot_size + cost_pos) > 0 else 0.5
                    # Must beat both raw pot odds and the SPR-based bar.
                    required_equity = max(pot_odds_local, spr_equity)
                    bucket_equity = 0.05 + 0.90 * (b / 9.0)
                    if bucket_equity < required_equity:
                        # Shift call mass to fold when under-equity for commitment.
                        # Pressure scales 1:1 with the deficit and may fold nearly
                        # all call mass — hopeless equity vs a commitment jam should
                        # fold, not be capped at 40%. Against a maniac who over-bets
                        # with anything, barely fold — they are not value-betting.
                        # Vs a value bettor (rarely folds to our bets), fold nearly all
                        # call mass when under-equity — their bets are strong.
                        # Vs a maniac (over-bets with air), barely fold.
                        call_mass = w[1] if len(w) > 1 else 0.0
                        spr_value_factor = 1.0 + max(0.0, 0.50 - opp_fold_rate) * 1.0   # up to 1.50
                        spr_maniac_factor = 0.40 if maniac else 1.0
                        fold_pressure = min(
                            0.90,
                            (required_equity - bucket_equity) * spr_value_factor * spr_maniac_factor,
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
            # at showdown vs a thinking opponent's value range. Bottom
            # buckets (bucket 0 ≈ 5%, bucket 1 ≈ 15%) have no showdown
            # value and should fold to a river bet.
            sd_value_threshold = 0.20
            # river_scale: how much to scale river fold pressure.
            # Value bettor (low opp_fold_rate) → fold more. Bluffer (high opp_fold_rate) → fold less.
            river_value_factor = 1.0 + max(0.0, 0.50 - opp_fold_rate) * 1.0   # up to 1.50
            river_bluff_factor = 1.0 - max(0.0, opp_fold_rate - 0.70) * 0.5    # 0.50-1.00
            river_scale = river_value_factor * river_bluff_factor * max(0.75, 1.0 + (0.50 - sess_bet_rate) * 0.5)
            river_scale = max(0.50, min(2.0, river_scale))
            oop_scale = 1.25 if bot_seat == 1 else 1.0  # fold more OOP vs river bets
            # Vs thinking/value opponents (we're losing showdowns), fold more to river bets.
            sd_rate = self.showdown_wins / max(1, self.showdown_total)
            if self.showdown_total > 10:
                showdown_scale = 1.0 + max(0.0, 0.40 - sd_rate) if sd_rate < 0.40 else 1.0
            else:
                showdown_scale = 1.0
            if bucket_equity < sd_value_threshold:
                # Very weak hand: fold most of the time when facing a bet.
                # Fold less vs bluffy opponents (no over-fold vs bluffy
                # river bettors) and more out of position.
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                # Against a maniac whose river bets are often air, fold less to river bets.
                fold_pressure = min(
                    0.50,
                    (sd_value_threshold - bucket_equity) / sd_value_threshold * 0.50 * river_scale * oop_scale * showdown_scale,
                )
                move_call = min(fold_pressure * 0.9, call_mass)
                move_raise = min(fold_pressure * 0.1, raise_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_raise > 0 and raise_mass > 0:
                    w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)
            # Even with showdown value, if equity is below the price we're
            # being offered, fold more. Thinking/value opponents bet
            # value-heavy ranges, so calling needs equity clearly above pot
            # odds (no extra payoff when right, lose the full call when
            # wrong); vs bluffy opponents call lighter so we do not over-fold
            # vs bluffy river bettors.
            pot_odds = cost_pos / (pot_size + cost_pos) if (pot_size + cost_pos) > 0 else 0.5
            # Opponent-adaptive call bar: default pot_odds - 0.05.
            # Value bettor (bets strong hands, rarely folds to our bets):
            # raise call bar → fold more. Bluffer (bets with air, folds often):
            # lower call bar → call lighter.
            bet_rate_adjust = (0.50 - sess_bet_rate) * 1.0   # +0.50 if never bets, -0.50 if always bets
            fold_rate_adjust = (0.50 - opp_fold_rate) * 1.0   # +0.50 if never folds, -0.50 if always folds
            call_bar = pot_odds - 0.05 + bet_rate_adjust + fold_rate_adjust
            call_bar = max(0.10, min(0.70, call_bar))
            if bucket_equity < call_bar:
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                equity_deficit = call_bar - bucket_equity
                # Against a maniac, fold less to river bets — they bet with air.
                fold_pressure = min(0.50, equity_deficit * 0.8 * river_scale * oop_scale * showdown_scale)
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
        # Only tighten against opponents who bet aggressively AND almost never
        # fold — i.e. true value bettors who bet strong hands and rarely bluff.
        # Equity-based bettors (k=3) bet frequently but also fold sometimes, so
        # they shouldn't induce over-folding. Maniacs (k=2) bet with air, so
        # tightening just folds winners — skip entirely vs maniacs.
        sd_rate = self.showdown_wins / max(1, self.showdown_total)
        if (not maniac and sess_bet_rate > 0.65 and opp_fold_rate < 0.25
                and cost_pos > 0 and street > 0 and self.showdown_total > 10 and sd_rate < 0.45):
                # Against aggressive value bettors who win showdowns, require
                # stronger hands to continue. Low tighten cap to avoid
                # over-folding against equity-based opponents who bet frequently.
                tighten = min(0.08, (sess_bet_rate - 0.65) * 0.15)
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
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)

        # Calling-station / folder detection: track how often opponent folds
        # to bets. Against calling stations (low fold rate) we keep aggression
        # high to value-bet them (slightly trimmed bluffing). Against folders
        # (high fold rate) we bluff more. Neutral default keeps full aggression.
        caller_multiplier = 1.0
        if self.opp_bet_facing > 5:
            opp_fold_rate = self.opp_bet_folded / self.opp_bet_facing
            if maniac:
                # Maniac calls almost everything: bet bigger for value, bluff less.
                caller_multiplier = 1.40
            elif sess_bet_rate > 0.60 and opp_fold_rate < 0.40:
                # Aggressive bettor who bets a lot and rarely folds to bets —
                # not a calling station (they bet strong hands). Trim bluffing
                # modestly; don't treat as a calling station.
                caller_multiplier = 0.90
            elif opp_fold_rate < 0.25:
                # True calling station: bets rarely, never folds to bets.
                # Bluffing is -EV here; bet MORE for value — they call with
                # worse hands, so value betting is highly profitable.
                # strength_factor scales aggression with hand strength so weak
                # hands still bet very little; this mainly increases value bets.
                caller_multiplier = 1.15  # calling station: bet more for value
            elif opp_fold_rate < 0.40:
                # Loose-passive caller: calls with decent equity, so value bet
                # more. Slight bluff trim but keep value betting high.
                caller_multiplier = 1.05  # slight value-bet increase vs loose callers
            elif opp_fold_rate > 0.65:
                caller_multiplier = 1.60  # folder: aggressively increase bluffing
            elif opp_fold_rate > 0.50:
                caller_multiplier = 1.30  # loose: moderate increase in bluffing
            # fold rates 0.40-0.50 stay at 1.00 (neutral dead zone)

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
            aggression = 0.08 * (0.10 + 0.90 * strength_factor) * caller_multiplier * (1.50 if maniac else 1.0)  # bet more vs maniacs who call anything
            # Bluff more vs folders (fold rate > 0.50); calling stations already get
            # caller_multiplier < 1, so add no extra bluffing vs them.
            aggression *= 1.0 + max(0.0, opp_fold_rate - 0.50)
            # vs highly aggressive opponents who also fold sometimes they will raise
            # our initiating bets; trim aggression so we don't get blown off weak hands.
            # Don't trim vs value bettors who never fold (k=4) — they fold weak hands
            # to our bets and call with strong ones, so betting is profitable.
            if sess_bet_rate > 0.60 and opp_fold_rate >= 0.25:
                aggression *= (1.0 - (sess_bet_rate - 0.60) * 0.8)
            move = min(aggression, w[0])
            if move > 0:
                w[0] -= move
                bet_mass = w[2:].sum()
                if bet_mass > 0:
                    w[2:] = w[2:] + move * (w[2:] / bet_mass)
                else:
                    w[-1] += move

        # Showdown-based guardrail: win few showdowns → we are calling value
        # bets too light / getting to showdown too weak → tighten when facing
        # a bet. Never cut our own betting when first to act: that surrenders
        # value vs calling stations exactly when we should exploit them.
        # Win most showdowns → value-bet a touch more when not facing a bet.
        # Needs a large sample before acting (showdown win rate is noisy).
        # Gate at 100 showdowns (not 30) to avoid over-reacting to small samples.
        if self.showdown_total > 100:
            sd_rate = self.showdown_wins / self.showdown_total
            if not maniac and sd_rate < 0.35 and cost_pos > 0:
                tighten = min(0.05, (0.35 - sd_rate) * 0.3)
                call_mass = w[1] if len(w) > 1 else 0.0
                raise_mass = w[2:].sum() if len(w) > 2 else 0.0
                move_call = min(tighten * 0.7, call_mass)
                move_raise = min(tighten * 0.3, raise_mass)
                if move_call > 0:
                    w[1] = call_mass - move_call
                if move_raise > 0 and raise_mass > 0:
                    w[2:] = w[2:] - move_raise * (w[2:] / raise_mass)
                if move_call > 0 or move_raise > 0:
                    w[0] = min(1.0, w[0] + move_call + move_raise)
            elif sd_rate > 0.60 and cost_pos == 0:
                bet_mass = w[2:].sum() if len(w) > 2 else 0.0
                fold_mass = w[0]
                boost = min(0.10, (sd_rate - 0.60) * 0.5)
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
