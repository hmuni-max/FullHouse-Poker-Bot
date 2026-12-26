import unittest

import numpy as np

from abstraction.cards import actions
from bots.conditioning import capture, estimate, preflop, profile, width
from bots.ranges import replay
from cfr.core import policy
from engine import INITIAL, STACK, deal, step
from eval.compare import assets


class Conditioning(unittest.TestCase):
    def test_width(self):
        h = profile()
        for i in range(400):
            capture(h, INITIAL, 4 if i < 300 else 0)
            capture(h, step(INITIAL, 4, STACK)[0], 12 if i < 40 else 0)
        w = [width(h, 0, 1, 0.5), width(h, 0, 1, 2.0), width(h, 0, 2, 1.0)]
        print("range widths", w)
        self.assertGreater(w[0], w[1])
        self.assertGreater(w[1], w[2])
        np.testing.assert_array_equal(h[0, :, 0], [400, 400])
        saved = h.copy()
        capture(h, step(INITIAL, 200, STACK)[0], 0)
        np.testing.assert_equal(saved, h)

    def test_legal(self):
        _, _, _, _, t = assets()
        for x in (4, 17, 200):
            s, _ = step(INITIAL, x, STACK)
            a = replay((x,), s)
            xs = actions(s)
            w = preflop(s, a, profile(), 56, t, policy(np.ones(len(xs)), xs))
            self.assertAlmostEqual(w.sum(), 1)
            self.assertFalse(w[xs == -2].any())

    def test_hidden(self):
        avg, c, _, bands, _ = assets()
        s, _ = step(step(INITIAL, 6, STACK)[0], 0, STACK)
        a = replay((6, 0), s)
        d = deal(44)
        x = estimate(s, d, a, profile(), bands, c, 40, 6, avg)
        e = deal(44)
        e[0], e[1], e[7], e[8] = d[7], d[8], d[0], d[1]
        np.testing.assert_equal(x, estimate(s, e, a, profile(), bands, c, 40, 6, avg))
