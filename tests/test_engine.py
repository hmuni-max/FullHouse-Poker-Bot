import unittest
from collections import Counter
from itertools import combinations

import numpy as np

from engine import INITIAL, UNIT, deal, limits, payoff, rank, step


def five(cards):
    rs = [x % 13 for x in cards]
    groups = sorted(((n, r) for r, n in Counter(rs).items()), reverse=True)
    shape = [n for n, r in groups]
    flush = len({x // 13 for x in cards}) == 1
    hi = max(rs)
    if set(rs) == {12, 0, 1, 2, 3}:
        hi = 3
    straight = len(groups) == 5 and (hi - min(rs) == 4 or hi == 3)
    cat = (
        8
        if straight and flush
        else 7
        if shape[0] == 4
        else 6
        if shape == [3, 2]
        else 5
        if flush
        else 4
        if straight
        else 3
        if shape[0] == 3
        else 2
        if shape[:2] == [2, 2]
        else int(shape[0] == 2)
    )
    return cat, ([hi] if straight else [r for n, r in groups])


class Rules(unittest.TestCase):
    def test_button(self):
        bb = step(INITIAL, 0)
        self.assertEqual(bb[:3], (2, 2, 1))
        self.assertEqual(step(bb, 0)[2:5], (1, 1, 0))
        self.assertEqual(INITIAL[:2], (1, 2))

    def test_raise(self):
        s = step(INITIAL, 8)
        self.assertEqual(limits(s), (6, 14))
        self.assertRaises(ValueError, step, s, 13)
        s = step(step(s, 150), 200)
        self.assertEqual(limits(s), (50, 0))
        self.assertEqual(step(s, 0)[3], 4)

    def test_split(self):
        d = np.array([13, 14, 26, 27, 8, 9, 10, 11, 12])
        self.assertEqual(payoff(step(step(INITIAL, 200), 0), d), 0)
        self.assertEqual(payoff(step(step(INITIAL, 200), -1), d), 1)
        self.assertEqual(payoff(step(INITIAL, -1), d), -0.5)

    def test_reference(self):
        rows = []
        for i in range(2000):
            d = deal(i)
            self.assertEqual(len(set(d)), 9)
            ref = max(map(five, combinations(d.tolist()[:2] + d.tolist()[4:], 5)))
            rows.append((rank(d, 0), ref))
        self.assertEqual([v for _, v in sorted(rows)], sorted(v for _, v in rows))
        self.assertTrue(all(x // UNIT == v[0] for x, v in rows))
