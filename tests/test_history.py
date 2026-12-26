import unittest

import numpy as np

from abstraction.cards import actions
from bots.ranges import line, track
from cfr.core import policy
from cfr.history import PATH, SIZE, START, advance, expand, from_line, index
from cfr.holdem import ROOT, WIDTH, key
from engine import INITIAL, STACK, step


class History(unittest.TestCase):
    def test_public(self):
        for xs in (
            (4, 0, 0, 8, 0, 0, 0),
            (0, 4, 12, 0, 18, 45, 0),
            (6, 0, 0, 0, 0, 18, 0),
        ):
            s = INITIAL
            h = START
            a = line()
            for x in xs:
                child, _ = step(s, x, STACK)
                track(a, s, x, 0)
                h = advance(s, h, x, child)
                s = child
                self.assertEqual(h, from_line(s, a))
                self.assertLess(index(s, h, 9), SIZE)

    def test_separate(self):
        s = step(step(INITIAL, 6), 0)
        t = step(step(step(INITIAL, 0), 6), 0)
        self.assertEqual(s, t)
        self.assertNotEqual(index(s, (1, 1, 0, 0), 0), index(t, (2, 2, 0, 0), 0))

    def test_prior(self):
        old = np.load(ROOT / "blueprint.npz")["avg"]
        prior = expand(old)
        self.assertEqual(prior.shape, (SIZE, WIDTH))
        xs = actions(INITIAL)
        for b in range(169):
            np.testing.assert_allclose(
                policy(old[key(INITIAL, b)], xs),
                policy(prior[index(INITIAL, START, b)], xs),
            )

    def test_checkpoint(self):
        with np.load(PATH) as f:
            self.assertTrue(np.isfinite(f["avg"]).all())
            self.assertTrue((f["reg"] >= 0).all())
            self.assertGreater(np.count_nonzero(f["raw"].sum(1)), 10000)
