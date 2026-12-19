import unittest

import numpy as np

from abstraction.cards import K, actions, bucket, feature, pre, translate
from engine import INITIAL, deal, limits, step


class Cards(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(len({pre(x, y) for x in range(52) for y in range(x)}), 169)

    def test_translation(self):
        s = INITIAL
        for _ in range(100):
            xs = actions(s)
            for i, x in enumerate(xs):
                if x != -2:
                    self.assertEqual(i, translate(s, x))
                    step(s, x)
            if not limits(s)[1]:
                break
            s = step(s, limits(s)[1])
        self.assertEqual(actions(INITIAL)[translate(INITIAL, 7)], 6)

    def test_quantiles(self):
        q = feature(deal(10), 1, 1)
        self.assertTrue((np.diff(q) >= 0).all())
        self.assertEqual(bucket(q, np.stack([q] * K)), 0)
