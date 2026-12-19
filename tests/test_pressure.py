"""Public-history pressure, legacy parity and V7-targeted response selection."""

import csv
import unittest
from unittest.mock import patch

import numpy as np

from abstraction.cards import actions
from bots import pressure, sizing
from bots.commitment import profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, View, deal, step
from eval.live import EP, PREDICTIVE, PRESSURE, VARIABLE, S, leg, params, rollout
from eval.live_ladder import N
from eval.pressure import FULL, LABELS, panels
from eval.pressure_check import opponents
from tests.test_live import interval


class FoldModel(unittest.TestCase):
    def test_observation_buckets(self):
        b = Bot(2, 0, learn_wide=False)
        b.observe((4, -1), 0)
        b.observe((5, 8, -1), 1)
        b.observe((190, -1), 0)
        b.observe((4, 0, 6, -1), 0)
        np.testing.assert_equal(b.signal[0, 8:], [2, 1, 1, 1, 0])
        self.assertEqual(b.signal[1, pressure.NORMAL], 1)
        saved = b.signal.copy()
        with self.assertRaises(ValueError):
            b.observe((4, 0, 6), 0)
        np.testing.assert_equal(b.signal, saved)

    def test_guard_and_legal_actions(self):
        model = sizing.empty(True)
        model[0, 8:] = [200, 155, 60, 0, 0]
        model[1, 8:] = [70, 57, 80, 63, 42]
        w = np.array([0.2, 0.7, 0.1, 0.0, 0.0, 0.0])
        np.testing.assert_equal(pressure.adjust(w, INITIAL, model), w)
        model[0, pressure.FOLD_LATER] = 45
        y = pressure.adjust(w, INITIAL, model)
        self.assertAlmostEqual(y.sum(), 1.0)
        self.assertGreater(y[2], 0.8)
        for action in (9, 54, 190, 199, 200):
            s = step(INITIAL, action)
            np.testing.assert_equal(pressure.adjust(w, s, model), w)
        model[1, pressure.NORMAL] = 0
        np.testing.assert_equal(pressure.adjust(w, INITIAL, model), w)
        self.assertEqual(pressure.evidence(3, 3), 0.0)

    def test_public_replay(self):
        theta = np.load(ROOT / "commit-agents.npz")["agents"][0]
        self.check_replay(
            pressure.CFG["dev"], theta, PRESSURE, Bot(2, 0, learn_wide=False)
        )

    def test_wide_public_replay(self):
        from bots.wide import CFG
        from eval.live import WIDE

        theta = np.load(ROOT / "pressure-agents.npz")["agents"][1]
        self.check_replay(CFG["dev"], theta, WIDE, Bot(2, 0, learn_guard=False))

    def test_guard_public_replay(self):
        from eval.guard_probe import CFG, winners
        from eval.live import GUARD

        theta = winners(CFG["dev"])[5][-1]
        self.check_replay(CFG["dev"], theta, GUARD, Bot(2, 0, learn_catch=False))

    def test_catch_public_replay(self):
        from eval.catch_probe import CFG, winners
        from eval.live import CATCH, HUNTER

        theta = winners(CFG["dev"])[3][-1]
        self.check_replay(
            CFG["dev"], theta, CATCH, Bot(2, 0, learn_shift=False), HUNTER
        )

    def test_shift_public_replay(self):
        from bots.commitment import DRIFT
        from eval.live import SHIFT, SWITCH
        from eval.shift_probe import CFG, winners

        b = Bot(2, 0, learn_cycle=False)
        self.check_replay(CFG["dev"], winners(0)[3][-1], SHIFT, b, SWITCH)
        self.assertGreater(b.hist[0, 0, DRIFT], 0)

    def test_cycle_public_replay(self):
        from bots.commitment import OBS
        from eval.cycle_probe import CFG, winners
        from eval.live import CYCLE, PROBE

        b = Bot(2, 0, learn_probe_response=False)
        self.check_replay(CFG["dev"], winners(0)[0][-1], PROBE, b, CYCLE)
        self.assertGreater(b.hist[0, 0, OBS:].sum(), 0)

    def check_replay(self, seed, theta, mode, b, kind=VARIABLE):
        args = params()
        scores = []
        public = np.zeros((4, 4))
        for pair in range(EP):
            d = deal(seed + pair)
            events = np.zeros((4, 4))
            histories = []
            changes = sizing.empty(True)
            sizes = profile()
            delta = np.zeros_like(b.stats)
            net = 0.0
            for seat in (0, 1):
                with patch("eval.live.step", wraps=step) as move:
                    net += (
                        leg.py_func(
                            d,
                            seat,
                            kind,
                            mode,
                            *args,
                            b.stats,
                            b.hist,
                            public,
                            -1,
                            delta,
                            events,
                            sizes,
                            theta,
                            pair / EP,
                            b.signal,
                            changes,
                        )
                        / 2
                    )
                histories.append(tuple(call.args[1] for call in move.call_args_list))
            public += events
            scores.append(net)
            expected = b.signal + changes
            for seat, h in enumerate(histories):
                if h[-1] == -1:
                    b.observe(h, seat)
                else:
                    q = 2 * (1 - seat)
                    b.observe(
                        h, seat, opponent_hole=tuple(d[q : q + 2]), board=tuple(d[4:])
                    )
            np.testing.assert_allclose(b.signal, expected, atol=1e-10)
        x, stats, hist, signal = rollout(kind, mode, seed, EP, -1, theta, *args)
        np.testing.assert_array_equal(x, scores)
        np.testing.assert_allclose(stats, b.stats)
        np.testing.assert_allclose(hist, b.hist)
        np.testing.assert_allclose(signal, b.signal)
        if not b.learn_shift:
            self.assertGreater(signal[0, pressure.FOLD_LATER], 0)
        h = (4, 0)
        s = step(step(INITIAL, 4), 0)
        for seconds in (0, 0.002):
            b.seconds = seconds
            self.assertIn(b.act(View(s, (1, 11), (12, 22, 31), h)), actions(s))


class Evidence(unittest.TestCase):
    def test_search(self):
        agents = np.load(ROOT / "pressure-agents.npz")
        args = params()
        self.assertEqual(len(agents["agents"]), len(S["initial"]) + 1)
        np.testing.assert_array_equal(
            agents["archive"][-1, 0], np.load(ROOT / "commit-agents.npz")["agents"][0]
        )
        for i, theta in enumerate(agents["agents"]):
            best = int(agents["validation"][i].argmax())
            np.testing.assert_equal(theta, agents["archive"][i, best])
            x = rollout(
                VARIABLE,
                PREDICTIVE,
                pressure.CFG["validation"] + 100000 * i,
                S["validate_pairs"],
                -1,
                theta,
                *args,
            )[0]
            self.assertAlmostEqual(-100 * x.mean(), agents["validation"][i, best])

    def test_unique_policies(self):
        specs, _, _ = panels()["attacks"]
        unique = {theta.tobytes() for _, _, _, theta in specs}
        self.assertEqual(len(unique), len(specs))
        with np.load(ROOT / "pressure-agents.npz") as fitted:
            for winner in fitted["agents"]:
                self.assertIn(winner.tobytes(), unique)
            for archive, scores in zip(fitted["archive"], fitted["validation"]):
                changed = np.flatnonzero((archive != archive[0]).any(axis=1))
                if len(changed):
                    best = changed[scores[changed].argmax()]
                    self.assertIn(archive[best].tobytes(), unique)

    def test_fresh_scores(self):
        self.check_scores("pressure", panels, opponents, FULL, LABELS, PREDICTIVE)

    def test_wide_scores(self):
        from eval import wide, wide_check

        self.check_scores(
            "wide", wide.panels, wide_check.opponents, wide.FULL, wide.LABELS, PRESSURE
        )

    def test_guard_scores(self):
        from eval import guard, guard_check
        from eval.live import WIDE

        self.check_scores(
            "guard", guard.panels, guard_check.opponents, guard.FULL, guard.LABELS, WIDE
        )

    def test_catch_scores(self):
        from eval import catch, catch_check
        from eval.live import GUARD

        self.check_scores(
            "catch",
            catch.panels,
            catch_check.opponents,
            catch.FULL,
            catch.LABELS,
            GUARD,
        )

    def test_shift_scores(self):
        from eval import shift, shift_check
        from eval.live import CATCH

        self.check_scores(
            "shift",
            shift.panels,
            shift_check.opponents,
            shift.FULL,
            shift.LABELS,
            CATCH,
        )

    def test_cycle_scores(self):
        from eval import cycle, cycle_more
        from eval.live import SHIFT

        self.check_scores(
            "cycle", cycle.panels, cycle_more.opponents, cycle.FULL, cycle.LABELS, SHIFT
        )

    def test_ambush_scores(self):
        from eval import ambush_main, ambush_more
        from eval.live import PROBE

        self.check_scores(
            "ambush",
            ambush_main.panels,
            ambush_more.opponents,
            ambush_main.FULL,
            ambush_main.LABELS,
            PROBE,
        )

    def test_resilience_scores(self):
        from eval import resilience
        from eval.live import FINAL
        from eval.resilience_check import replication

        self.check_scores(
            "resilience",
            resilience.panels,
            replication,
            resilience.FULL,
            resilience.LABELS,
            FINAL,
        )

    def check_scores(self, prefix, build, replicate, modes_full, labels, reference):
        args = params()
        with (ROOT / f"{prefix}-models.csv").open() as stream:
            models = {(r["panel"], r["opponent"]): r for r in csv.DictReader(stream)}
        diagnostics = np.load(ROOT / f"{prefix}-models.npz")
        suites = build()
        suites["replication"] = (replicate(), modes_full, N)
        for key, (specs, modes, n) in suites.items():
            scores = np.load(ROOT / f"{prefix}-{key}.npz")["scores"]
            with (ROOT / f"{prefix}-{key}.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(scores.shape, (len(specs), len(modes), n))
            self.assertEqual(len(rows), len(specs) * (len(modes) + 1))
            for i, (name, k, seed, theta) in enumerate(specs):
                a = scores[i]
                for j, x in enumerate((*a, a[1] - a[0])):
                    row = rows[i * (len(modes) + 1) + j]
                    self.assertEqual(row["opponent"], name)
                    self.assertEqual(
                        row["policy"], labels[j] if j < len(modes) else "gain"
                    )
                    self.assertEqual(int(row["sessions"]), n // EP)
                    np.testing.assert_allclose(
                        [float(row[c]) for c in ("bb100", "low95", "high95")],
                        interval(x),
                        atol=0.005001,
                    )
                    if j < len(modes):
                        replay, _, _, model = rollout(
                            k, modes[j], seed + n - EP, EP, -1, theta, *args
                        )
                        np.testing.assert_array_equal(x[-EP:], replay)
                        if modes[j] == reference and key != "replication":
                            data = diagnostics[key][i]
                            np.testing.assert_allclose(
                                data[-1],
                                (*sizing.estimate_signal(model), model[:, 0].sum()),
                            )
                            summary = models[key, name]
                            np.testing.assert_allclose(
                                data.mean(0),
                                [
                                    float(summary[k])
                                    for k in (
                                        "slope",
                                        "strength",
                                        "weight",
                                        "observations",
                                    )
                                ],
                                atol=0.0000051,
                            )
