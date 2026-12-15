"""Audit saved scores and replay the first duplicate pair."""

import csv
import unittest

import numpy as np

from cfr.holdem import ROOT
from engine import deal
from eval.ladder import NAMES, E, play
from eval.match import report


class Results(unittest.TestCase):
    def test_intervals(self):
        scores = np.load(ROOT / "scores.npz")["scores"]
        self.assertEqual(scores.shape, (5, 3, E["pairs"]))
        self.assertLessEqual(np.abs(scores).max(), 100)
        with (ROOT / "results.csv").open() as f:
            rows = list(csv.reader(f))[1:]
        self.assertEqual(len(rows), 25)
        for i, x in enumerate(scores):
            for j, y in enumerate((*x, x[1] - x[0], x[2] - x[1])):
                row = rows[5 * i + j]
                self.assertEqual(row[0], NAMES[i])
                self.assertEqual(tuple(map(float, row[2:])), report(y))

    def test_replay(self):
        saved = np.load(ROOT / "scores.npz")
        scores, stats = saved["scores"], saved["stats"]
        cards = np.load(ROOT / "cards.npz")
        avg = np.load(ROOT / "blueprint.npz")["avg"]
        for k in range(5):
            for mode in range(3):
                for i in range(10):
                    d = deal(E["seed"] + i)
                    v = sum(
                        play(
                            d,
                            s,
                            k,
                            mode,
                            avg,
                            cards["centers"],
                            cards["eq"],
                            stats[k],
                            False,
                        )
                        for s in range(2)
                    )
                    self.assertEqual(v / 2, scores[k, mode, i])
