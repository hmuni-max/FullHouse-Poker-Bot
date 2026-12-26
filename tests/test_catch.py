"""Audit the adaptive attacks and the evidence used to call them."""

import csv
import itertools
import unittest

import numpy as np

from bots import guard, sizing
from bots.commitment import MEDIUM, OVER, profile
from bots.legacy import reseed
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, deal, step
from eval.catch import panels
from eval.catch_probe import CFG, winners
from eval.live import EP, GUARD, HUNTER, hunter, params, rollout


class Catcher(unittest.TestCase):
    def setUp(self):
        self.h = profile()
        self.h[0, 0, 0:2] = [150, 100]
        self.h[1, :, 0] = [300, 200]
        self.h[1, :, MEDIUM] = [60, 50]
        self.h[1, :, OVER] = [60, 50]
        self.flop = step(step(INITIAL, 4, STACK)[0], 0, STACK)[0]
        self.facing = step(self.flop, 54, STACK)[0]

    def test_opportunities(self):
        self.assertEqual(guard.bluff_support(profile()), 0)
        self.assertAlmostEqual(guard.bluff_support(self.h), 1)
        self.h[1, 1, MEDIUM] = 0
        self.assertEqual(guard.bluff_support(self.h), 0)
        self.h[1, 1, MEDIUM] = 50
        self.h[0, 0, 6] = 25
        self.assertEqual(guard.bluff_support(self.h), 0)
        self.assertFalse(Bot(2, 0, learn_guard=False).learn_catch)
        self.assertFalse(Bot(2, 0, learn_catch=False).learn_catch)

    def test_price_strength_and_mix(self):
        w = np.array([0.6, 0.4, 0.0, 0.0, 0.0, 0.0])
        z = sizing.empty(True)

        def target(v, raised):
            return guard.catch_distribution(w, self.facing, v, raised, z)

        self.assertGreater(target(0.6, True)[1], target(0.6, False)[1])
        self.assertGreater(target(0.66, True)[1], target(0.32, True)[1])
        self.assertEqual(target(0.84, True)[-1], 0)
        z[1, sizing.SHOVES] = 100
        z[1, sizing.FOLDS] = 90
        a = target(0.84, True)
        self.assertGreater(a[-1], 0)
        self.assertAlmostEqual(a.sum(), 1)
        self.assertTrue(np.all(a >= 0))

    def test_no_hidden_cards_or_large_bet_changes(self):
        d = deal(330)
        w = np.array([0.6, 0.4, 0.0, 0.0, 0.0, 0.0])
        for x in (12, 54, 190, 200):
            s = step(self.flop, x, STACK)[0]
            masked = d.copy()
            masked[2:4] = 0
            masked[7:] = 0
            reseed(1)
            a = guard.adjust(w, s, d, self.h, True, False)
            reseed(1)
            b = guard.adjust(w, s, masked, self.h, True, False)
            np.testing.assert_array_equal(a, b)
            self.assertTrue(np.all(a >= 0))
            self.assertAlmostEqual(a.sum(), 1.0)
            if x != 54:
                np.testing.assert_array_equal(a, w)

    def test_adaptive_bluffs(self):
        t = winners(0)[0][3].copy()
        t[8:10] = 1.1
        t[7] = 1.1
        t[12] = 0
        t[17] = 1.1
        t[18] = 3.0
        d = deal(65)
        counts = np.zeros((4, 4))
        counts[1, 2] = 100
        args = params()
        self.assertEqual(hunter(self.flop, d, args[2], t, 1.0, counts), 0)
        counts[1, 3] = 100
        x = hunter(self.flop, d, args[2], t, 1.0, counts)
        self.assertGreater(x, 0)
        step(self.flop, x, STACK)


class Evidence(unittest.TestCase):
    def test_holdout_deals(self):
        blocks = []
        for key in (
            "train",
            "validation",
            "diagnostic",
            "dev",
            "check",
            "stress",
            "replication",
        ):
            blocks.append((CFG[key], CFG[key] + 1000000))
        for specs, _, n in panels().values():
            self.assertEqual(n % EP, 0)
            blocks.extend((k, k + n) for k in {s[2] for s in specs})
        for (_, end), (start, _) in itertools.pairwise(sorted(blocks)):
            self.assertLessEqual(end, start)

    def test_trace_totals(self):
        with (ROOT / "catch-decisions.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 2 * len(CFG["search"]["initial"]))
        for row in rows:
            n = sum(int(row[k]) for k in ("fold", "call", "raise"))
            self.assertLessEqual(int(row["positive_support"]), n)
            self.assertAlmostEqual(
                float(row["fold_percent"]), 100 * int(row["fold"]) / n, delta=0.00501
            )

    def test_v10_winners(self):
        args = params()
        specs = panels()["attacks"][0]
        self.assertEqual(len(specs), len({s[-1].tobytes() for s in specs}))
        s = CFG["search"]
        with np.load(ROOT / "catch-agents.npz") as f:
            self.assertEqual(
                f["trace"].shape, (len(s["initial"]), s["rounds"], s["population"])
            )
            for i, t in enumerate(f["agents"]):
                j = int(f["validation"][i].argmax())
                np.testing.assert_array_equal(t, f["archive"][i, j])
                np.testing.assert_array_equal(t, specs[i][-1])
                self.assertEqual(specs[i][1], HUNTER)
                x = rollout(
                    HUNTER,
                    GUARD,
                    CFG["validation"] + 100000 * i,
                    s["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * x.mean(), f["validation"][i, j])
