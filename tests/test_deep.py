import unittest

import numpy as np

from abstraction.cards import actions
from bots.deep import IT, response, solve
from bots.ranges import posterior, replay
from bots.solver import Bot
from cfr.core import policy
from engine import STACK, View, deal, limits, step
from eval.compare import assets
from tests.test_ranges import state


class Deep(unittest.TestCase):
    def test_reply(self):
        s = state((0, 0))
        self.assertGreater(response(s, 0), 0)
        self.assertEqual(response(step(s, 0, STACK)[0], 0), 0)
        for x in (4, 17, 86, 128, 200):
            y = response(s, x)
            if x == 200:
                self.assertEqual(y, 0)
            else:
                child, _ = step(s, x, STACK)
                self.assertGreaterEqual(y, limits(child)[1])
                step(step(child, y, STACK)[0], 0, STACK)

    def test_distribution(self):
        avg, c, _eq, bands, _table = assets()
        for xs in [(0, 0), (6, 0, 17), (6, 0, 200), (6, 0, 0, 0, 0, 0, 0)]:
            s = state(xs)
            a = replay(xs, s)
            data = posterior(s, deal(37), a, bands, c, 64, 6, avg)
            if s[3] == 3 or max(s[:2]) == 200:
                self.assertFalse(data[:, 2].any())
            else:
                self.assertTrue(data[:, 2].any())
            opts = actions(s)
            w = solve(s, policy(np.ones(len(opts)), opts), avg, data, 4, IT)
            self.assertAlmostEqual(w.sum(), 1)
            self.assertTrue((w >= 0).all())
            self.assertFalse(w[opts == -2].any())

    def test_live(self):
        h = (6, 0, 17)
        s = state(h)
        v = View(s, (11, 25), (4, 8, 23), h)
        a, b = Bot(2, 0, 18), Bot(2, 0, 18)
        for _ in range(6):
            x = a.act(v)
            self.assertEqual(x, b.act(v))
            step(s, x, STACK)
