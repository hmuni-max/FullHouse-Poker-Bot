"""Guard against mistaking random sizing or frequent folds for a wide calling range."""

import unittest

import numpy as np

from abstraction.cards import actions
from bots import pressure, sizing, wide
from bots.commitment import profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, View, deal, step
from eval.live import PRESSURE, VARIABLE, S, params, rollout
from eval.wide import panels


class Wide(unittest.TestCase):
    def test_both_tendencies_required(self):
        h = profile()
        obs = sizing.empty(True)
        self.assertEqual(wide.confidence(h, obs), 0)
        h[0, 0, 0:2] = [200, 190]
        self.assertEqual(wide.confidence(h, obs), 0)
        obs[0, pressure.FIRST] = 100
        obs[0, pressure.FOLD_FIRST] = 70
        self.assertEqual(wide.confidence(h, obs), 0)
        obs[0, pressure.FOLD_FIRST] = 10
        self.assertEqual(wide.confidence(h, obs), 1)
        h[0, 0, 6] = 140
        self.assertEqual(wide.confidence(h, obs), 0)

    def test_preserve_defense(self):
        h = profile()
        obs = sizing.empty(True)
        h[0, 0, :2] = [100, 100]
        obs[0, pressure.FIRST] = 100
        eq = params()[2]
        d = deal(778)
        d[:2] = (12, 25)
        for x in (4, 8, 9, 50, 190, 199, 200):
            state = step(INITIAL, x)
            legal = actions(state)
            w = (legal != -2).astype(float)
            w /= w.sum()
            new = wide.adjust(w, state, d, eq, h, obs)
            if x > wide.PRE_LIMIT:
                np.testing.assert_array_equal(w, new)
            else:
                self.assertGreater(new[4], 0.9)
            self.assertAlmostEqual(new.sum(), 1)
            self.assertFalse(new[legal == -2].any())
        flop = step(step(INITIAL, 4, STACK)[0], 0, STACK)[0]
        state, _ = step(flop, 8, STACK)
        np.testing.assert_array_equal(w, wide.adjust(w, state, d, eq, h, obs))

    def test_adapter(self):
        b = Bot(2, 0)
        for _ in range(60):
            b.observe((4, -1), 1)
            b.observe((4, 0, 0, 8, -1), 0)
        self.assertGreater(wide.confidence(b.hist, b.signal), 0.9)
        for seconds in (0, 0.002):
            b.seconds = seconds
            flop = step(step(INITIAL, 4), 0)
            self.assertIn(b.act(View(flop, (12, 25), (4, 5, 6), (4, 0))), actions(flop))

    def test_retrained(self):
        args = params()
        bank = panels()["attacks"][0]
        policies = {spec[-1].tobytes() for spec in bank}
        self.assertEqual(len(policies), len(bank))
        with np.load(ROOT / "wide-agents.npz") as data:
            self.assertEqual(len(data["agents"]), len(S["initial"]) + 2)
            for i, (source, j) in enumerate((("pressure", 1), ("commit", 0))):
                theta = np.load(ROOT / f"{source}-agents.npz")["agents"][j]
                np.testing.assert_equal(
                    data["archive"][len(S["initial"]) + i, 0], theta
                )
            for i, theta in enumerate(data["agents"]):
                best = int(data["validation"][i].argmax())
                np.testing.assert_array_equal(theta, data["archive"][i, best])
                self.assertIn(theta.tobytes(), policies)
                results = rollout(
                    VARIABLE,
                    PRESSURE,
                    wide.CFG["validation"] + 100000 * i,
                    S["validate_pairs"],
                    -1,
                    theta,
                    *args,
                )[0]
                self.assertAlmostEqual(
                    -100 * results.mean(), data["validation"][i, best]
                )
