import time
import unittest

import numpy as np

from abstraction.cards import actions
from bots.legacy import fast
from bots.solver import Bot
from engine import INITIAL, STACK, View, deal, limits, step


class Solver(unittest.TestCase):
    def test_offtree(self):
        s, _ = step(step(step(INITIAL, 0, STACK)[0], 0, STACK)[0], 17, STACK)
        self.assertNotIn(17, actions(step(step(INITIAL, 0, STACK)[0], 0, STACK)[0]))
        self.assertEqual(limits(s), (15, 32))
        bot = Bot(seconds=0.05)
        start = time.perf_counter()
        x = bot.act(View(s, (0, 1), (2, 3, 4)))
        print("decision seconds", time.perf_counter() - start, "action", x)
        step(s, x, STACK)

    def test_hidden(self):
        s, _ = step(step(INITIAL, 0, STACK)[0], 0, STACK)
        b = Bot(seconds=0)
        d = deal(10)
        w = fast(s, d, b.avg, b.centers, 1)
        e = deal(10)
        e[0], e[1], e[7], e[8] = d[7], d[8], d[0], d[1]
        np.testing.assert_array_equal(w, fast(s, e, b.avg, b.centers, 1))
        self.assertAlmostEqual(w.sum(), 1)
