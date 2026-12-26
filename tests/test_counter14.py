"""Check V14b against public histories and independently replay the evidence."""

import csv
import unittest

import numpy as np

from bots import guard, probing
from bots.commitment import profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, deal, step
from eval.ambush_main import panels
from eval.counter14 import CONF, LABELS, MODES, opponents
from eval.live import AMBUSH, COUNTER, EP, params, rollout
from eval.match import report


class Counter(unittest.TestCase):
    def test_old_policy_fallback(self):
        self.assertEqual(Bot(2, 0, learn_resilience=False).cycle_mode, 6)
        self.assertEqual(Bot(2, 0, require_openings=False).cycle_mode, 5)
        self.assertEqual(Bot(2, 0, learn_counter=False).cycle_mode, 4)
        self.assertEqual(Bot(2, 0, learn_probe_response=False).cycle_mode, 2)
        hist = profile()
        for paid in (4, 8):
            flop = step(step(INITIAL, paid, STACK)[0], 0, STACK)[0]
            small = step(flop, 7 * paid // 4, STACK)[0]
            for _ in range(10):
                probing.record(hist, small, 7 * paid)
        w = np.array([0.0, 0.25, 0.25, 0.25, 0.25, 0.0])
        d = deal(123)
        new = guard.adjust(w, flop, d, hist, cycle_mode=5)
        self.assertGreater(new[3], w[3])
        np.testing.assert_equal(guard.adjust(w, flop, d, hist, cycle_mode=6), w)
        hist[1, 0, 6] = guard.MIN_OPENINGS
        np.testing.assert_equal(guard.adjust(w, flop, d, hist, cycle_mode=6), new)
        hist[0, 0, 1] = 50
        hist[0, 0, 6] = 12
        np.testing.assert_array_equal(guard.adjust(w, flop, d, hist, cycle_mode=5), w)

    def test_direct_search(self):
        args = params()
        with np.load(ROOT / "ambush-counter.npz") as data:
            for i, t in enumerate(data["agents"]):
                j = data["validation"][i].argmax()
                np.testing.assert_equal(t, data["archive"][i, j])
                result = rollout(
                    AMBUSH,
                    COUNTER,
                    CONF["validation"] + 100000 * i,
                    CONF["search"]["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-result.mean() * 100, data["validation"][i, j])

    def test_results(self):
        args = params()
        suites = {
            key: (specs, (modes[0], COUNTER, *modes[1:]), n)
            for key, (specs, modes, n) in panels().items()
        }
        from eval.live_ladder import N

        for key in ("unseen", "confirmation", "check"):
            suites[key] = (
                opponents(key),
                MODES if key == "check" else MODES[:2],
                CONF["check_pairs"] if key == "check" else N,
            )
        for key, (specs, modes, n) in suites.items():
            path = ROOT / f"ambush-counter-{key}"
            with np.load(path.with_suffix(".npz")) as f:
                scores = f["scores"]
            self.assertEqual(scores.shape, (len(specs), len(modes), n))
            if len(modes) >= 3 and key != "check":
                with np.load(ROOT / f"ambush-{key}.npz") as f:
                    np.testing.assert_equal(np.delete(scores, 1, axis=1), f["scores"])
            with path.with_suffix(".csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), len(specs) * (len(modes) + 1))
            labels = (*LABELS, "blueprint", "solve")[: len(modes)]
            for i, (name, k, seed, t) in enumerate(specs):
                x = scores[i]
                for j, y in enumerate((*x, x[1] - x[0])):
                    row = rows[i * (len(modes) + 1) + j]
                    self.assertEqual(
                        (row["opponent"], row["policy"]), (name, (*labels, "gain")[j])
                    )
                    self.assertEqual(int(row["sessions"]), n // EP)
                    np.testing.assert_allclose(
                        report(y.reshape(-1, EP).mean(1)),
                        [float(row[col]) for col in ("bb100", "low95", "high95")],
                        atol=0.010001,
                    )
                    if j < len(modes) and (
                        modes[j] == COUNTER
                        or key in ("unseen", "confirmation", "check")
                    ):
                        replay = rollout(k, modes[j], seed + n - EP, EP, -1, t, *args)[
                            0
                        ]
                        np.testing.assert_equal(y[-EP:], replay)
