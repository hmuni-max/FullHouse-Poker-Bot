"""Independent confidence interval and duplicate-score checks."""

import csv
import math
import unittest

import numpy as np

from bots.legacy import LegacyBot
from bots.solver import Bot, use_legacy
from cfr.holdem import ROOT
from engine import INITIAL, View, deal
from eval.compare import MODES, NAMES, E, P, assets, hand


class Comparison(unittest.TestCase):
    def test_gate(self):
        b = Bot(2, 0, 45)
        old = LegacyBot(2, 0, 45)
        self.assertFalse(use_legacy(b.stats))
        b.stats[1] = [45, 50]
        self.assertFalse(use_legacy(b.stats))
        b.stats[1] = [180, 200]
        self.assertTrue(use_legacy(b.stats))
        old.stats[:] = b.stats
        v = View(INITIAL, (4, 8), ())
        for _ in range(12):
            self.assertEqual(b.act(v), old.act(v))

    def test_intervals(self):
        with np.load(ROOT / "comparison.npz") as f:
            scores = f["scores"]
            stats = f["stats"]
        n = E["pairs"]
        self.assertEqual(scores.shape, (5, 5, n))
        self.assertTrue(np.all(np.abs(scores) <= 100))
        with open(ROOT / "comparison.csv") as stream:
            results = list(csv.DictReader(stream))
        self.assertEqual(len(results), 45)
        for k, x in enumerate(scores):
            if use_legacy(stats[k]):
                np.testing.assert_equal(x[3], x[4])
            for j, y in enumerate(
                (*x, x[1] - x[0], x[2] - x[1], x[3] - x[2], x[3] - x[4])
            ):
                row = results[k * 9 + j]
                self.assertEqual(row["opponent"], NAMES[k])
                mean = y.sum() / n
                delta = 1.96 * math.sqrt(np.dot(y - mean, y - mean) / (n * (n - 1)))
                actual = [float(row[key]) for key in ("bb100", "low95", "high95")]
                np.testing.assert_allclose(
                    actual,
                    100 * np.array([mean, mean - delta, mean + delta]),
                    atol=0.005001,
                )

    def test_replay_chunks(self):
        with np.load(ROOT / "comparison.npz") as f:
            scores, stats = f["scores"], f["stats"]
        params = assets()
        for k in range(5):
            for j, m in enumerate(MODES):
                for i in [
                    E["pairs"] * z // E["workers"] for z in range(E["workers"])
                ] + [E["pairs"] - 1]:
                    d = deal(P["seed"] + i)
                    net = sum(
                        hand(d, seat, k, m, *params, stats[k]) for seat in range(2)
                    )
                    self.assertEqual(net / 2, scores[k, j, i])
