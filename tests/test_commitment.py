"""Regression tests for large bets that leave chips behind."""

import csv
import unittest

import numpy as np

from abstraction.cards import actions
from bots.commitment import CFG, capture, defend, influence, profile, range_rate
from bots.ranges import replay
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, View, deal, step
from eval.commit_check import selection
from eval.commitment import FULL, LABELS, panels
from eval.live import CONTINUOUS, EP, VARIABLE, S, attack, params, session
from tests.test_live import interval


class Sizing(unittest.TestCase):
    def test_range_curve(self):
        h = profile()
        for x in (100, 140, 190, 200):
            capture(h, INITIAL, x)

        def f(x):
            return range_rate(h[0, 0], x)

        rates = [f(x) for x in np.linspace(0, 1, 1001)]
        self.assertGreater(rates[0], rates[-1])
        self.assertTrue(np.all(np.diff(rates) < 1e-12))
        self.assertLess(max(abs(np.diff(rates))), 0.002)
        self.assertAlmostEqual(f(0.925), (f(0.9) + f(0.95)) / 2)
        self.assertGreater(f(0.95), range_rate(h[0, 1], 0.95))

    def test_actual_price(self):
        # The last chip can close raising without switching off range inference.
        self.assertAlmostEqual(influence(197, 199), influence(198, 200))
        self.assertGreater(influence(188, 190), 0.9)
        self.assertEqual(influence(2, 4), 0)
        table = params()[4]
        h = profile()
        d = deal(42)
        for x in (4, 50, 110, 160, 190, 199, STACK):
            s = step(INITIAL, x)
            a = replay((x,), s)
            xs = actions(s)
            w = (xs != -2).astype(float)
            w /= w.sum()
            for b in (0, 167, 168):
                y = defend(s, d, a, h, b, table, w)
                self.assertAlmostEqual(y.sum(), 1)
                self.assertTrue((y >= 0).all())
                self.assertFalse(y[xs == -2].any())
                if x == 190:
                    self.assertGreater(np.abs(y - w).sum(), 0.2)

    def test_adapter(self):
        bot = Bot(2, 0, 42)
        bot.observe((4, 190, -1), 0)
        h = profile()
        capture(h, step(INITIAL, 4), 190)
        np.testing.assert_allclose(bot.hist, h)
        for x in (190, 199, 200):
            s = step(step(INITIAL, 4), x)
            self.assertIn(bot.act(View(s, (2, 31), (), (4, x))), actions(s))

    def test_timed_postflop(self):
        bot = Bot(2, 0.002, 96)
        history = (4, 0, 190)
        state = INITIAL
        for x in history:
            state = step(state, x)
        action = bot.act(View(state, (0, 13), (3, 12, 18), history))
        self.assertIn(action, (-1, 0, 200))


class Evidence(unittest.TestCase):
    def test_validation_winners(self):
        args = params()
        saved = np.load(ROOT / "commit-agents.npz")
        for i, theta in enumerate(saved["agents"]):
            winner = saved["validation"][i].argmax()
            np.testing.assert_array_equal(theta, saved["archive"][i, winner])
            values, _, hist = session(
                VARIABLE,
                CONTINUOUS,
                CFG["validation"] + i * 100000,
                S["validate_pairs"],
                -1,
                theta,
                *args,
            )
            self.assertAlmostEqual(-100 * values.mean(), saved["validation"][i, winner])
            self.assertGreater(hist[:, :, 10:].sum(), 0)
            # Same premium hand across different points of a session.
            d = deal(37)
            d[0], d[1] = 12, 25
            bets = {attack(INITIAL, d, args[2], theta, t / 100) for t in range(100)}
            self.assertGreater(len(bets), 1)
            self.assertTrue(all(4 <= x <= STACK for x in bets))

    def test_scores(self):
        args = params()
        suites = panels()
        suites["commit-replication"] = ([selection()], FULL, CFG["replication_pairs"])
        for name, (panel, modes, n) in suites.items():
            with (ROOT / (name + ".csv")).open() as stream:
                rows = list(csv.DictReader(stream))
            scores = np.load(ROOT / (name + ".npz"))["scores"]
            self.assertEqual(scores.shape, (len(panel), len(modes), n))
            self.assertEqual(len(rows), len(panel) * (len(modes) + 1))
            for i, (label, kind, seed, theta) in enumerate(panel):
                samples = scores[i]
                for j, values in enumerate((*samples, samples[1] - samples[0])):
                    row = rows[i * (len(modes) + 1) + j]
                    self.assertEqual(row["opponent"], label)
                    self.assertEqual(
                        row["policy"], LABELS[j] if j < len(modes) else "gain"
                    )
                    self.assertEqual(int(row["sessions"]), n // EP)
                    np.testing.assert_allclose(
                        [float(row[x]) for x in ("bb100", "low95", "high95")],
                        interval(values),
                        atol=0.005001,
                    )
                    if j < len(modes):
                        actual = session(
                            kind, modes[j], seed + n - EP, EP, -1, theta, *args
                        )[0]
                        np.testing.assert_array_equal(actual, values[-EP:])
