"""Audit the last safeguard and all new paired scores."""

import csv
import unittest

import numpy as np

from cfr.holdem import ROOT
from eval.final14 import LABELS, suites
from eval.final_repeat import specs as repeat
from eval.live import EP, FINAL, PROBE, params, rollout
from eval.live_ladder import N


class FinalResults(unittest.TestCase):
    def test_sessions(self):
        args = params()
        cases = suites()
        cases["repeat"] = repeat(), (PROBE, FINAL), N
        for key, (specs, modes, n) in cases.items():
            path = ROOT / f"ambush-final-{key}"
            with np.load(path.with_suffix(".npz")) as archive:
                scores = archive["scores"]
            self.assertEqual((len(specs), n), (scores.shape[0], scores.shape[2]))
            if key not in ("fresh", "repeat"):
                with np.load(ROOT / f"ambush-counter-{key}.npz") as previous:
                    np.testing.assert_equal(
                        np.delete(scores, 1, axis=1), previous["scores"]
                    )
            with path.with_suffix(".csv").open() as stream:
                rows = list(csv.DictReader(stream))
            data = np.concatenate((scores, scores[:, 1:2] - scores[:, :1]), axis=1)
            self.assertEqual(len(rows), len(specs) * data.shape[1])
            sessions = data.reshape(len(rows), -1, EP).mean(2) * 100
            means = sessions.mean(1)
            half = 1.96 * sessions.std(1, ddof=1) / np.sqrt(sessions.shape[1])
            intervals = np.array(
                [[float(row[k]) for k in ("bb100", "low95", "high95")] for row in rows]
            )
            np.testing.assert_allclose(
                intervals,
                np.c_[means, means - half, means + half],
                rtol=0,
                atol=0.005001,
            )
            for i, (name, k, seed, t) in enumerate(specs):
                for j, label in enumerate((*LABELS[: scores.shape[1]], "gain")):
                    row = rows[i * data.shape[1] + j]
                    self.assertEqual(
                        (row["opponent"], row["policy"], int(row["sessions"])),
                        (name, label, n // EP),
                    )
                for mode in modes:
                    ix = 0 if mode == modes[0] and key in ("fresh", "repeat") else 1
                    x = rollout(k, mode, seed, EP, -1, t, *args)[0]
                    np.testing.assert_equal(x, scores[i, ix, :EP])
