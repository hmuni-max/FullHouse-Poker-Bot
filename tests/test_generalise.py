"""Check independent-session inference, routing, duplicate replays and response signs."""

import csv
import unittest

import numpy as np

from bots.solver import use_legacy
from cfr.history import PATH, START, index
from engine import INITIAL
from eval.adaptive import arm, observe
from eval.generalise import EP, OPP, ROOT, E, G, assets, batch
from eval.probes import score, targets
from eval.restricted import TARGETS, R
from eval.restricted import test as replay_response


class Adaptive(unittest.TestCase):
    def test_feedback(self):
        rewards = np.zeros((4, 2))
        self.assertEqual(arm(rewards), 0)
        rewards[0] = [1, 0]
        self.assertEqual(arm(rewards), 1)
        rewards[:, 0] = 8
        rewards[3, 1] = 4
        self.assertEqual(arm(rewards), 3)
        counts = np.zeros((4, 4))
        observe(counts, INITIAL, -1)
        np.testing.assert_equal(counts[0], [1, 0, 1, 1])

    def test_sessions(self):
        with np.load(ROOT / "generalisation.npz") as f:
            scores = f["scores"]
        args = (*assets(), np.load(PATH)["avg"])
        for k in range(7):
            seed = (
                G["seed"]
                if k < 5
                else G["adaptive_seed"] + (k - 5) * EP * G["episodes"]
            )
            start = EP if k >= 5 else E["pairs"] // 2
            x, _ = batch(start, 8, k, seed, G["pilot"], E["pilot"], *args)
            np.testing.assert_equal(x, scores[k, :, start : start + 8])

    def test_cluster_intervals(self):
        scores = np.load(ROOT / "generalisation.npz")["scores"]
        self.assertEqual(scores.shape, (len(OPP), 5, E["pairs"]))
        with (ROOT / "generalisation.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 9 * len(OPP))
        for k, x in enumerate(scores):
            for i, y in enumerate(
                (*x, x[1] - x[0], x[4] - x[3], x[2] - x[1], x[4] - x[2])
            ):
                row = rows[k * 9 + i]
                if k >= 5:
                    y = y.reshape(-1, EP).mean(1)
                self.assertEqual(len(y), int(row["units"]))
                self.assertEqual(OPP[k], row["opponent"])
                h = 1.96 * np.sqrt(
                    ((y - y.mean()) ** 2).sum() / (len(y) * (len(y) - 1))
                )
                np.testing.assert_allclose(
                    [float(row[q]) for q in ("bb100", "low95", "high95")],
                    100 * np.array([y.mean(), y.mean() - h, y.mean() + h]),
                    atol=0.005001,
                )


class Responses(unittest.TestCase):
    def test_score_sign(self):
        fixed = np.zeros_like(np.load(PATH)["avg"])
        fixed[:, 0] = 1
        reply = np.zeros_like(fixed)
        reply[:, 1] = 1
        # Fixed player folds the button. A raise after the limp forces a fold too.
        reply[:, 1] = 0
        reply[:, 2:] = 1
        result = score(853, 100, fixed, reply, np.load(ROOT / "cards.npz")["centers"])
        np.testing.assert_equal(result, np.full(100, 0.75))

    def test_probes(self):
        x = np.load(ROOT / "probes.npz")["scores"]
        c = np.load(ROOT / "cards.npz")["centers"]
        for i, fixed in enumerate(targets()):
            reply = np.load(ROOT / f"response-{i}-0.npz")["avg"]
            rows = [index(INITIAL, START, b) for b in range(169)]
            self.assertGreater(
                np.abs(
                    reply[rows] / reply[rows].sum(1, keepdims=True)
                    - fixed[rows] / fixed[rows].sum(1, keepdims=True)
                ).mean(),
                0.01,
            )
            np.testing.assert_equal(
                score(G["probe_seed"], 128, fixed, reply, c), x[i, 0, i, :128]
            )

    def test_response_selection(self):
        saved = np.load(ROOT / "restricted.npz")
        args = (*assets(), np.load(PATH)["avg"])
        for j, m in enumerate(TARGETS):
            winner = int(saved["selection"][j].argmax())
            stats = saved["pilots"][j, winner]
            if m >= 3:
                self.assertTrue(use_legacy(stats))
            np.testing.assert_equal(
                replay_response(R["test_seed"], 64, m, winner, stats, *args),
                saved["scores"][j, :64],
            )
