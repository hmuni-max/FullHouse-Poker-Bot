import unittest

import numpy as np

from bots.base import equity
from engine import deal
from eval.match import pairs


class Ladder(unittest.TestCase):
    def test_duplicate(self):
        self.assertFalse(pairs(100, 12, 1, 1).any())

    def test_seed(self):
        for k in range(5):
            np.testing.assert_array_equal(pairs(100, 2, k, 0), pairs(100, 2, k, 0))

    def test_hidden(self):
        d = deal(3)
        a = equity(d, 0, 0, 100)
        e = deal(3)
        e[2:] = e[2:][::-1]
        self.assertEqual(a, equity(e, 0, 0, 100))
