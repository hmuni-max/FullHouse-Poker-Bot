"""Response interpolation, V15b adversary selection and replay audits."""

import csv
import unittest

import numpy as np

from bots import probing
from bots.commitment import OVER, profile
from bots.guard import MIN_OPENINGS, RARE
from cfr.holdem import ROOT
from engine import INITIAL, STACK
from eval.balance import PREFIX, B, direct, suites
from eval.live import (
    AMBUSH,
    BALANCED,
    CYCLE,
    EP,
    FINAL,
    HUNTER,
    SWITCH,
    params,
    rollout,
)
from eval.live_ladder import N
from eval.resilience import CFG
from eval.risk_check import large_openings, review


class Balance(unittest.TestCase):
    def test_sizing_continuity(self):
        def weight(amount):
            hist = profile()
            hist[1, 0, OVER] = 6.0
            for _ in range(8):
                probing.record_open(hist, INITIAL, amount, True)
            return probing.balance(hist, RARE, MIN_OPENINGS)

        self.assertEqual(weight(20), weight(21))
        self.assertEqual(weight(21)[0], 5)
        self.assertGreater(weight(25)[2], weight(30)[2])
        self.assertGreater(weight(30)[2], weight(37)[2])
        self.assertEqual(weight(40)[0], 6)
        self.assertEqual(weight(130)[0], 6)

    def test_alternate_evidence(self):
        h = profile()
        h[1, 0, OVER] = 6
        self.assertEqual(probing.balance(h, RARE, MIN_OPENINGS)[0], 6)
        h[1, 1, 6] = 8
        self.assertEqual(probing.balance(h, RARE, MIN_OPENINGS)[0], 5)
        h[1, 0, 6] = MIN_OPENINGS
        self.assertEqual(probing.balance(h, RARE, MIN_OPENINGS)[0], 6)

    def test_direct_training(self):
        args = params()
        with np.load(ROOT / "resilience-balance.npz") as f:
            for i, t in enumerate(f["agents"]):
                j = int(f["validation"][i].argmax())
                np.testing.assert_equal(t, f["archive"][i, j])
                x = rollout(
                    AMBUSH,
                    BALANCED,
                    B["validation"] + i * 100000,
                    B["search"]["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(f["validation"][i, j], -x.mean() * 100)

    def test_opening_bound(self):
        """The risk revision cannot change the hunter searches or stress cases."""
        # Only the first preflop action contributes to this statistic.
        high = max(INITIAL[:2])

        def check(t):
            ratio = max(t[4], t[40] if len(t) == 46 else 0.0)
            self.assertLess(round(2 * high * ratio) / (STACK - high), B["small_risk"])

        check(B["search"]["high"])
        for t in B["search"]["initial"]:
            check(t)
        for specs in [direct(), *(v[0] for v in suites().values())]:
            for _, k, _, t in specs:
                if k in (HUNTER, SWITCH, CYCLE, AMBUSH):
                    check(t)
        self.assertGreaterEqual(CFG["review"], B["unseen"] + N)

    def test_complete(self):
        args = params()
        groups = suites()
        groups["direct"] = (direct(), (FINAL,), N)
        groups["review"] = (review(), (FINAL,), N)
        groups["large"] = (large_openings(), (FINAL,), CFG["stress_pairs"])
        for key, (specs, prior, n) in groups.items():
            path = ROOT / (PREFIX + key)
            with np.load(path.with_suffix(".npz")) as f:
                scores = f["scores"]
            self.assertEqual(scores.shape, (len(specs), len(prior) + 1, n))
            if key not in ("direct", "review", "large"):
                with np.load(ROOT / f"resilience-{key}.npz") as old:
                    np.testing.assert_equal(np.delete(scores, 1, axis=1), old["scores"])
            with path.with_suffix(".csv").open() as stream:
                rows = list(csv.DictReader(stream))
            labels = ("v14c", "v15b", "v15") + (
                ("v13",) if key == "confirm" else ("blueprint", "solve")
            )
            values = np.concatenate((scores, scores[:, 1:2] - scores[:, :1]), axis=1)
            self.assertEqual(len(rows), len(specs) * values.shape[1])
            sessions = values.reshape(len(rows), -1, EP).mean(2) * 100
            m = sessions.mean(1)
            half = 1.96 * sessions.std(1, ddof=1) / np.sqrt(sessions.shape[1])
            actual = np.array(
                [[float(r[c]) for c in ("bb100", "low95", "high95")] for r in rows]
            )
            np.testing.assert_allclose(
                actual, np.c_[m, m - half, m + half], atol=0.005001, rtol=0
            )
            for i, (name, k, seed, t) in enumerate(specs):
                for j, label in enumerate((*labels[: scores.shape[1]], "gain")):
                    row = rows[i * values.shape[1] + j]
                    self.assertEqual(
                        (row["opponent"], row["policy"], int(row["sessions"])),
                        (name, label, n // EP),
                    )
                y = rollout(k, BALANCED, seed, EP, -1, t, *args)[0]
                np.testing.assert_array_equal(scores[i, 1, :EP], y)
                if key in ("direct", "review", "large"):
                    x = rollout(k, FINAL, seed, EP, -1, t, *args)[0]
                    np.testing.assert_equal(scores[i, 0, :EP], x)
