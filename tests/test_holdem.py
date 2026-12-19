import unittest

import numpy as np

from abstraction.cards import actions
from cfr.core import policy
from cfr.holdem import ROOT, WIDTH
from engine import INITIAL, step


class Training(unittest.TestCase):
    def test_tables(self):
        with np.load(ROOT / "blueprint.npz") as f:
            self.assertTrue((f["reg"] >= 0).all())
            self.assertTrue(np.isfinite(f["avg"]).all())
            self.assertGreater((f["avg"].sum(1) > 0).sum(), 100)

    def test_policy(self):
        for s in (INITIAL, step(INITIAL, 200), step(INITIAL, 0)):
            w = policy(np.zeros(WIDTH), actions(s))
            self.assertAlmostEqual(w.sum(), 1)
            self.assertFalse(w[actions(s) == -2].any())
