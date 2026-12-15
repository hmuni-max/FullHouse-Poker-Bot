import unittest

from cfr.kuhn import check


class Kuhn(unittest.TestCase):
    def test_exact(self):
        v, e = check(100000, 7421)
        self.assertLess(abs(v + 1 / 18), 0.01)
        self.assertLess(e, 0.02)
