"""Overbet handling, public information boundaries and V9-targeted training."""

import csv
import itertools
import unittest

import numpy as np

from abstraction.cards import actions
from bots import guard
from bots.commitment import MEDIUM, OVER, capture, profile
from bots.legacy import reseed
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, View, deal, step
from eval.guard import panels
from eval.guard_dev import selection
from eval.guard_probe import CFG, winners
from eval.live import EP, GUARD, PRESSURE, VARIABLE, WIDE, attack, params, rollout
from tests.test_live import interval


class Overbet(unittest.TestCase):
    def setUp(self):
        self.flop = step(step(INITIAL, 4, STACK)[0], 0, STACK)[0]
        self.hist = profile()
        for i in range(80):
            capture(self.hist, self.flop, 54 if i % 5 == 0 else 0)

    def test_evidence_and_guards(self):
        h = self.hist
        self.assertEqual(h[1, 0, MEDIUM], 16)
        self.assertEqual(h[1, 0, OVER], 16)
        self.assertEqual(guard.support(profile()), 0)
        self.assertEqual(guard.support(h), 1)
        for i in range(60):
            capture(h, self.flop, 54)
        self.assertEqual(guard.support(h), 0)
        for x in (0, 12, 190, 200):
            test = profile()
            for _ in range(80):
                capture(test, self.flop, x)
            self.assertEqual(guard.support(test), 0)

    def test_prices_and_hidden_cards(self):
        d = deal(70)
        for s in (
            step(INITIAL, 54, STACK)[0],
            self.flop,
            *(step(self.flop, x, STACK)[0] for x in (12, 54, 190, 200)),
        ):
            xs = actions(s)
            w = (xs != -2).astype(float)
            w /= w.sum()
            reseed(1)
            out = guard.adjust(w, s, d, self.hist)
            self.assertAlmostEqual(out.sum(), 1)
            self.assertTrue(np.all(out >= 0))
            self.assertFalse(out[xs == -2].any())
            if s == step(self.flop, 54, STACK)[0]:
                self.assertGreater(out.max(), 0.95)
                private = d.copy()
                private[2:4] = 0
                private[7:] = 0
                reseed(1)
                np.testing.assert_equal(guard.adjust(w, s, private, self.hist), out)
            else:
                np.testing.assert_equal(w, out)

    def test_adapter(self):
        b = Bot(2, 0)
        for i in range(80):
            b.observe((4, 0, 54, -1) if i % 5 == 0 else (4, 0, 0, 8, -1), 0)
        self.assertGreater(guard.support(b.hist), 0)
        self.assertFalse(Bot(2, 0, learn_guard=False).learn_guard)
        for seconds in (0, 0.002):
            b.seconds = seconds
            s, _ = step(self.flop, 54, STACK)
            self.assertIn(b.act(View(s, (0, 1), (12, 21, 28), (4, 0, 54))), actions(s))

    def test_trap_phase_and_legality(self):
        theta = winners(0)[-1][-1].copy()
        theta[23:28] = 1
        args = params()
        d = deal(8)
        self.assertEqual(attack(INITIAL, d, args[2], theta, 0.0), 4)
        s, _ = step(INITIAL, 4, STACK)
        self.assertEqual(attack(s, d, args[2], theta, 0.0), 0)
        for state in (s, step(s, 12, STACK)[0], step(self.flop, 12, STACK)[0], step(self.flop, 200, STACK)[0]):
            step(state, attack(state, d, args[2], theta, 1.0), STACK)


class SearchEvidence(unittest.TestCase):
    def test_search_and_replay(self):
        args = params()
        specs = winners(CFG["validation"])
        with np.load(ROOT / "guard-agents.npz") as f:
            self.assertEqual(list(f["lengths"]), [23] * 3 + [32] * 5)
            for i, (_, _, seed, theta) in enumerate(specs):
                best = np.argmax(f["validation"][i])
                np.testing.assert_array_equal(
                    theta, f["archive"][i, best, : len(theta)]
                )
                y = rollout(
                    VARIABLE,
                    WIDE,
                    seed + 100000 * i,
                    CFG["search"]["validate_pairs"],
                    -1,
                    theta,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * y.mean(), f["validation"][i, best])
            self.assertEqual(
                f["trace"].shape,
                (len(specs), CFG["search"]["rounds"], CFG["search"]["population"]),
            )

    def test_disjoint_deals_and_unique_policies(self):
        test = panels()
        bank = test["attacks"][0]
        self.assertEqual(len(bank), len({x[-1].tobytes() for x in bank}))
        blocks = []
        for lineup, _, n in test.values():
            self.assertEqual(n % EP, 0)
            blocks.extend((start, start + n) for start in {x[2] for x in lineup})
        for key in ("train", "validation", "diagnostic", "dev", "replication"):
            blocks.append((CFG[key], CFG[key] + 1000000))
        blocks.sort()
        for (_, end), (start, _) in itertools.pairwise(blocks):
            self.assertLessEqual(end, start)

    def test_intermediate_scores(self):
        """Audit the development and V8 comparisons separately from final play."""
        self.check_intermediate(
            "guard",
            (
                ("diagnostic", winners(CFG["diagnostic"]), (PRESSURE, WIDE)),
                ("dev", selection(), (WIDE, GUARD)),
                ("ablation", winners(CFG["attacks"]), (PRESSURE, WIDE)),
            ),
        )

    def test_catch_diagnostic_scores(self):
        from eval.catch_dev import selection as pilot
        from eval.catch_probe import CFG as cfg
        from eval.catch_probe import winners as agents
        from eval.catch_stress import opponents as stress
        from eval.live import CATCH, GUARD

        self.check_intermediate(
            "catch",
            (
                ("diagnostic", agents(cfg["diagnostic"]), (WIDE, GUARD)),
                ("dev", pilot(), (GUARD, CATCH)),
                ("check", agents(cfg["check"]), (GUARD, CATCH)),
                ("stress", stress(), (GUARD, CATCH)),
                ("ablation", agents(cfg["attacks"]), (WIDE, GUARD)),
            ),
        )

    def test_cycle_intermediate(self):
        from eval.cycle import FULL
        from eval.cycle_dev import selection as pilot
        from eval.cycle_followup import opponent
        from eval.cycle_more import controls, holdout, stress

        self.check_intermediate(
            "cycle",
            (
                ("check", pilot("check"), FULL),
                ("unseen", holdout(), FULL),
                ("followup", [opponent()], FULL),
                ("stress", stress(), FULL),
                ("control", controls(), FULL),
            ),
        )

    def test_ambush_intermediate(self):
        from eval.ambush_dev import FULL, selection
        from eval.ambush_followup import opponent
        from eval.ambush_more import panels

        cases = panels()
        cases["followup"] = [opponent()]
        del cases["replication"]
        cases["check"] = selection("check")
        self.check_intermediate(
            "ambush", [(key, specs, FULL) for key, specs in cases.items()]
        )

    def check_intermediate(self, prefix, suites):
        args = params()
        for name, specs, modes in suites:
            with (ROOT / f"{prefix}-{name}.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            with np.load(ROOT / f"{prefix}-{name}.npz") as data:
                scores = data["scores"]
            self.assertEqual(len(rows), len(specs) * 3)
            if name == "ablation":
                with np.load(ROOT / f"{prefix}-attacks.npz") as attacks:
                    np.testing.assert_array_equal(
                        scores[:, 1], attacks["scores"][: len(specs), 0]
                    )
            for i, (label, k, seed, theta) in enumerate(specs):
                a, b = scores[i]
                for j, x in enumerate((a, b, b - a)):
                    row = rows[3 * i + j]
                    self.assertEqual(row["opponent"], label)
                    np.testing.assert_allclose(
                        [float(row[c]) for c in ("bb100", "low95", "high95")],
                        interval(x),
                        atol=0.005001,
                    )
                    if j < 2:
                        replay = rollout(k, modes[j], seed, EP, -1, theta, *args)[0]
                        np.testing.assert_array_equal(x[:EP], replay)

    def test_shift_intermediate(self):
        from eval.shift import FULL
        from eval.shift_dev import selection as pilot
        from eval.shift_probe import CFG as cfg
        from eval.shift_probe import control
        from eval.shift_probe import winners as agents
        from eval.shift_stress import opponents as stress

        self.check_intermediate(
            "shift",
            (
                ("dev", pilot(), FULL),
                ("check", agents(cfg["check"]), FULL),
                ("stress", stress(), FULL),
                ("control", [control(s) for s in agents(cfg["attacks"])], FULL),
            ),
        )
