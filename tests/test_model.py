import unittest

import numpy as np

from bots.model import MAX_TV, adjust
from bots.solver import Bot
from cfr.holdem import WIDTH
from engine import INITIAL, deal


class Model(unittest.TestCase):
    def test_stats(self):
        b = Bot(2, 0)
        b.observe((6, 0, 0, 12, -1), 0)
        np.testing.assert_array_equal(b.stats, [[1, 1], [0, 1], [0, 1], [1, 1]])

    def test_cap(self):
        b = Bot(2, 0)
        d = deal(3)
        d[:2] = [12, 25]
        w = np.ones(WIDTH) / WIDTH
        for i in range(100):
            z = adjust(w, INITIAL, d, b.eq, b.stats, -1)
            self.assertLessEqual(abs(z - w).sum() / 2, MAX_TV + 1e-10)
            if i < 60:
                np.testing.assert_array_equal(w, z)
            b.observe((6, 0, 0, 12, -1), 0)
        self.assertGreater(abs(z - w).sum(), 0)
