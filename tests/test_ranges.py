import unittest

import numpy as np

from abstraction.cards import actions
from bots.ranges import RAISED, SIZE, matchup, opening, posterior, prior, replay
from cfr.core import policy
from cfr.holdem import ROOT
from engine import INITIAL, STACK, deal, step


def state(xs):
    s = INITIAL
    for x in xs:
        s, _ = step(s, x, STACK)
    return s


class Ranges(unittest.TestCase):
    def test_order(self):
        f = np.load(ROOT / "matchups.npz")
        a = replay((6,), state((6,)))
        b = replay((4, 12), state((4, 12)))
        self.assertEqual(b[0, RAISED], 2)
        self.assertEqual(b[0, SIZE], 1)
        self.assertLess(prior(b, 3), prior(a, 3))
        print("AKo equity", matchup(a, f["table"], 167), matchup(b, f["table"], 167))
        self.assertLess(matchup(b, f["table"], 167), matchup(a, f["table"], 167))
        self.assertRaises(ValueError, replay, (6,), INITIAL)

    def test_hidden(self):
        xs = (6, 0, 0, 12, 0, 0)
        s = state(xs)
        a = replay(xs, s)
        bands = np.load(ROOT / "matchups.npz")["bands"]
        c = np.load(ROOT / "cards.npz")["centers"]
        avg = np.load(ROOT / "blueprint.npz")["avg"]
        d = deal(19)
        u = posterior(s, d, a, bands, c, 100, 8, avg)
        h = deal(19)
        h[2], h[3], h[8] = d[8], d[2], d[3]
        np.testing.assert_equal(u, posterior(s, h, a, bands, c, 100, 8, avg))

    def test_mass(self):
        t = np.load(ROOT / "matchups.npz")["table"]
        np.testing.assert_allclose(t[:, :, 0].sum(1), 1)
        for xs in ((), (6,), (6, 18), (6, 18, 200), (0,)):
            s = state(xs)
            opts = actions(s)
            w = opening(s, replay(xs, s), 167, t, policy(np.ones(len(opts)), opts))
            self.assertAlmostEqual(w.sum(), 1)
            self.assertFalse(w[opts == -2].any())
