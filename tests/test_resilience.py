"""Public observation boundaries, matched ablations, and V15 evidence checks."""

import csv
import unittest

import numpy as np

from bots import probing
from bots.commitment import OVER, profile
from bots.solver import Bot
from engine import INITIAL, STACK, step
from eval.live import AMBUSH, EP, FINAL, RESILIENT, hunter, params, rollout
from eval.match import report
from eval.resilience import CFG, FULL, ROOT, bank
from eval.resilience_check import suites
from eval.resilience_diag import evaluate, focus


class Policy(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(Bot(2, 0).cycle_mode, 10)
        self.assertEqual(Bot(2, 0, relative_pressure=False).cycle_mode, 9)
        self.assertEqual(Bot(2, 0, learn_opening_context=False).cycle_mode, 8)
        self.assertEqual(Bot(2, 0, selective_counter=False).cycle_mode, 7)
        self.assertEqual(Bot(2, 0, learn_resilience=False).cycle_mode, 6)
        self.assertEqual(Bot(2, 0, learn_counter=False).cycle_mode, 4)
        self.assertEqual(Bot(2, 0, learn_cycle=False).cycle_mode, 0)

    def test_preflop_partition(self):
        h = profile()
        for x in (-1, 0, 10, 11, 20, 21, STACK):
            probing.record_open(h, INITIAL, x)
        probing.record_open(h, step(INITIAL, 4), 27)
        probing.record_open(h, step(step(INITIAL, 0), 0), 14)
        self.assertEqual(h[2, 0, probing.MODERATE], 2)
        self.assertEqual(h[2, 0, probing.EXTREME], 2)
        self.assertEqual(probing.response_path(h), (6, 0.0))
        self.assertEqual(h.sum(), 4)

    def test_joint_evidence(self):
        h = profile()
        h[0, 0, probing.N] = 20
        h[0, 0, probing.RAISE] = 8
        h[2, 0, probing.MODERATE] = 3
        self.assertEqual(probing.response_path(h), (6, 0.0))
        h[1, 0, OVER] = 5
        self.assertEqual(probing.response_path(h), (5, 1.0))
        h[2, 0, probing.EXTREME] = 2
        self.assertEqual(probing.response_path(h), (6, 0.0))
        h[2, 0, probing.EXTREME] = 0
        h[0, 0, :2] = (100, 34)
        h[0, 1, :2] = (100, 21)
        self.assertEqual(probing.response_path(h), (2, 0.0))
        h[0, 0, :2] = (10, 3)
        h[0, 1, :2] = (10, 2)
        self.assertEqual(probing.response_path(h), (5, 1.0))

    def test_neutral_extension(self):
        args = params()
        _, k, _, t = focus(1)
        a = np.r_[t, 0.0, 0.0, 3.0, 0.0, 0.70, 0.10, 0.0, 1.8]
        for mode in FULL:
            x = rollout(k, mode, CFG["diagnosis"], EP, -1, t, *args)
            y = rollout(k, mode, CFG["diagnosis"], EP, -1, a, *args)
            for lhs, rhs in zip(x, y, strict=True):
                np.testing.assert_array_equal(lhs, rhs)

    def test_trigger_and_cap(self):
        from engine import deal

        d = deal(43)
        t = np.array(CFG["search"]["initial"][0])
        t[0] = t[8] = t[22] = 0.0
        t[38] = t[39] = 1.0
        t[40] = 3.0
        t[45] = 1.5
        eq = params()[2]
        counts = np.zeros((4, 4))
        self.assertEqual(hunter(INITIAL, d, eq, t, 0.0, counts, True, 9), 14)
        s = step(step(INITIAL, 4), 0)
        self.assertEqual(hunter(s, d, eq, t, 0.0, counts, True, 9), 16)

    def test_training_v14c(self):
        self.selection("agents", FINAL, CFG)

    def test_training_v15(self):
        self.selection("response", RESILIENT, CFG["response"])

    def selection(self, key, mode, config):
        args = params()
        with np.load(ROOT / f"resilience-{key}.npz") as archive:
            for i, t in enumerate(archive["agents"]):
                j = archive["validation"][i].argmax()
                np.testing.assert_array_equal(t, archive["archive"][i, j])
                y = rollout(
                    AMBUSH,
                    mode,
                    config["validation"] + 100000 * i,
                    config["search"]["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * y.mean(), archive["validation"][i, j])


class Evidence(unittest.TestCase):
    def test_diagnostics(self):
        specs = [focus(CFG["diagnosis"]), bank("diagnosis")[0]]
        for name, spec in zip(("focus", "diagnostic"), specs, strict=True):
            with np.load(ROOT / f"resilience-{name}.npz") as data:
                np.testing.assert_equal(evaluate(spec)[1], data["scores"][0])

    def test_panels(self):
        args = params()
        for key, (specs, modes, n) in suites().items():
            with np.load(ROOT / f"resilience-{key}.npz") as f:
                scores = f["scores"]
            self.assertEqual(scores.shape, (len(specs), len(modes), n))
            with (ROOT / f"resilience-{key}.csv").open() as f:
                rows = list(csv.DictReader(f))
            for i, (name, k, seed, t) in enumerate(specs):
                x = scores[i]
                for j, y in enumerate((*x, x[1] - x[0])):
                    row = rows[i * (len(modes) + 1) + j]
                    self.assertEqual(row["opponent"], name)
                    self.assertEqual(
                        row["policy"],
                        (*("v14c", "v15", "v13")[: len(modes)], "gain")[j],
                    )
                    self.assertEqual(int(row["sessions"]), n // EP)
                    self.assertEqual(
                        report(
                            y.reshape(-1, EP).mean(1)
                            if j < len(modes)
                            else x[1].reshape(-1, EP).mean(1)
                            - x[0].reshape(-1, EP).mean(1)
                        ),
                        tuple(float(row[a]) for a in ("bb100", "low95", "high95")),
                    )
                    if j < len(modes):
                        replay = rollout(k, modes[j], seed, EP, -1, t, *args)[0]
                        np.testing.assert_equal(replay, y[:EP])
