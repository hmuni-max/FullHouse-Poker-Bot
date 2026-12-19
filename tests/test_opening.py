"""V16 opening-size safeguards and independent launch checks."""

import csv
import itertools
import unittest

import numpy as np

from bots import probing as p
from bots.commitment import OVER, profile
from bots.guard import MIN_OPENINGS, RARE
from cfr.holdem import ROOT
from cfr.opening import CFG, settings
from engine import INITIAL, STACK, deal
from eval.live import (
    AMBUSH,
    BALANCED,
    CONTEXT,
    CYCLE,
    EP,
    HUNTER,
    SWITCH,
    hunter,
    params,
    rollout,
)
from eval.opening import group, target


class Context(unittest.TestCase):
    def example(self, amount=42):
        h = profile()
        h[1, 0, OVER] = p.POST_COUNT
        for _ in range(p.MODERATE_COUNT):
            p.record_open(h, INITIAL, amount, True)
        h[0, 0, [p.N, p.RAISE, p.FOLD]] = [100, 28, 11]
        h[0, 1, [p.N, p.RAISE, p.FOLD]] = [100, 10, 65]
        return h

    def test_price_evidence(self):
        h = self.example()
        self.assertEqual(p.price_response(h), 1)
        for a, b, i in [
            (0, p.N, 10),
            (1, p.N, 10),
            (0, p.RAISE, 9),
            (1, p.FOLD, 39),
            (0, p.FOLD, 54),
        ]:
            weaker = h.copy()
            weaker[0, a, b] = i
            self.assertEqual(p.price_response(weaker), 0)
        h[0, 1, p.FOLD] = 48
        self.assertAlmostEqual(p.price_response(h), 0.5)

    def test_broad_preflop_aggression(self):
        h = self.example()
        h[0, 1, 1] = 10
        h[0, 1, 6] = 8
        self.assertEqual(p.price_response(h), 1)
        h[0, 1, p.FOLD] = 48
        h[0, 0, p.FOLD] = 25
        self.assertEqual(p.price_response(h), 0)
        h[0, 1, 6] = 0
        self.assertGreater(p.price_response(h), 0)
        h = self.example()
        h[0, 0, [p.N, p.RAISE, p.FOLD]] = [20, 6, 2]
        h[0, 1, [p.N, p.RAISE, p.FOLD]] = [20, 1, 13]
        h[0, 1, 6] = 5
        self.assertEqual(p.price_response(h), 0)

    def test_search_reraise_bounds(self):
        """The refinement never changes play within the two search spaces."""
        from bots.conditioning import LARGE_BET

        for second in (False, True):
            search = settings(second)["search"]
            for t in [search["high"], *search["initial"]]:
                self.assertLessEqual(max(t[4], t[5]), LARGE_BET)
        for key in ("regression", "attacks", "direct", "sizes", "repeat", "confirm"):
            for _, kind, _, t in group(key)[0]:
                if kind in (HUNTER, AMBUSH, SWITCH, CYCLE):
                    self.assertLessEqual(max(t[4], t[5]), LARGE_BET)

    def test_interpolation(self):
        for x in (12, 22, 30, 39, 42, 98, STACK):
            h = self.example(x)
            old = p.balance(h, RARE, MIN_OPENINGS)
            self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True), (5, 1.0, 1.0))
            h[0, 1, p.FOLD] = 48
            new = p.balance(h, RARE, MIN_OPENINGS, True)
            prior = old[2] if old[0] == 5 else 0
            self.assertAlmostEqual(new[2], prior + 0.5 * (1 - prior))
            h[0, 1, p.FOLD] = 35
            self.assertEqual(old, p.balance(h, RARE, MIN_OPENINGS, True))

    def test_no_bypass(self):
        h = self.example()
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS)[0], 6)
        h[1, 0, OVER] = 0
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True)[0], 6)
        h[1, 0, OVER] = p.POST_COUNT
        h[0, 0, :2] = [100, 35]
        h[0, 1, :2] = [100, 20]
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True)[0], 2)

    def test_mixed_opening_prices(self):
        h = self.example()
        h[2, 0] = 0
        for x in [26, 58, 26, 58]:
            p.record_open(h, INITIAL, x, True, True)
        self.assertEqual(p.price_response(h), 1.0)
        h[0, 1, p.FOLD] = 44
        h[0, 0, p.FOLD] = 19
        self.assertEqual(p.price_response(h), 0.0)
        h[2, 0] = 0
        for x in [42, 42, 42, 42]:
            p.record_open(h, INITIAL, x, True, True)
        self.assertGreater(p.price_response(h), 0.0)

    def test_constant_opening_bound(self):
        # A single recurring price (including all-in) never introduces
        # caution from dispersion despite floating-point accumulation.
        for size in CFG["ratios"]:
            h = self.example()
            h[2, 0] = 0
            h[0, 1, p.FOLD] = 48
            h[0, 0, p.FOLD] = 23
            expected = p.price_response(h)
            self.assertGreater(expected, 0)
            high = max(INITIAL[:2])
            for _ in range(EP):
                p.record_open(h, INITIAL, high + round(2 * high * size), True, True)
            self.assertEqual(p.price_response(h), expected)

    def test_legal_amounts(self):
        t = target()[-1].copy()
        t[0] = 0.0
        t[39] = 1.0
        d = deal(CFG["dev"])
        eq = params()[2]
        hi = max(INITIAL[:2])
        for ratio in CFG["ratios"]:
            t[40] = ratio
            amount = hunter(INITIAL, d, eq, t, 0.0, np.zeros((4, 4)), True, 0)
            self.assertEqual(amount, min(STACK, hi + round(2 * hi * ratio)))
        self.assertEqual(amount, STACK)

    def test_reproduce_loss(self):
        _, kind, seed, t = target()
        self.assertEqual(t[40], 10.0)
        with np.load(ROOT / "resilience-final-large.npz") as f:
            original = f["scores"][-1, 1]
        new = rollout(kind, BALANCED, seed, len(original), -1, t, *params())[0]
        np.testing.assert_array_equal(new, original)
        self.assertEqual(round(new.mean() * 100, 2), -30.21)


class Results(unittest.TestCase):
    def selection(self, second):
        cfg = settings(second)
        mode = CONTEXT if second else BALANCED
        name = "response" if second else "agents"
        args = params()
        with np.load(ROOT / f"opening-{name}.npz") as f:
            self.assertEqual(int(f["target"]), mode)
            search = cfg["search"]
            self.assertEqual(
                f["trace"].shape,
                (len(search["initial"]), search["rounds"], search["population"]),
            )
            self.assertEqual(f["archive"].shape[1], 1 + 2 * search["rounds"])
            for i, t in enumerate(f["agents"]):
                selected = f["validation"][i].argmax()
                np.testing.assert_equal(t, f["archive"][i, selected])
                np.testing.assert_equal(search["initial"][i], f["archive"][i, 0])
                x = rollout(
                    AMBUSH,
                    mode,
                    cfg["validation"] + i * 100000,
                    search["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(f["validation"][i, selected], -x.mean() * 100)

    def test_first_search(self):
        self.selection(False)

    def test_second_search(self):
        self.selection(True)

    def test_streams(self):
        ranges = []
        for second in (False, True):
            c = settings(second)
            for j in range(len(c["search"]["initial"])):
                ranges.append((c["train"] + j * 100000, EP * c["search"]["rounds"]))
                ranges.append(
                    (c["validation"] + j * 100000, c["search"]["validate_pairs"])
                )
        for key in (
            "dev",
            "check",
            "confirm",
            "attacks",
            "direct",
            "repeat",
            "review",
            "reserve",
            "sizes",
            "regression",
            "ladder",
            "sweep",
            "controls",
        ):
            specs, n = group(key)
            self.assertEqual(n % EP, 0)
            self.assertEqual(len(specs), len({s[0] for s in specs}))
            ranges.extend((seed, n) for seed in {s[2] for s in specs})
        ranges.sort()
        for (start, n), (end, _) in itertools.pairwise(ranges):
            self.assertLessEqual(start + n, end)
        self.assertGreater(ranges[0][0], target()[2] + CFG["stress_pairs"])

    def test_all_results(self):
        args = params()
        for key in (
            "dev",
            "check",
            "confirm",
            "attacks",
            "direct",
            "repeat",
            "review",
            "reserve",
            "sizes",
            "ladder",
            "sweep",
            "controls",
            "regression",
        ):
            specs, n = group(key)
            modes = (BALANCED, CONTEXT) + ((2, 3) if key == "ladder" else ())
            with np.load(ROOT / f"opening-{key}.npz") as f:
                scores = f["scores"]
            self.assertEqual(scores.shape, (len(specs), len(modes), n))
            with (ROOT / f"opening-{key}.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), len(specs) * (len(modes) + 1))
            means = scores.reshape(len(specs), len(modes), -1, EP).mean(3)
            paired = np.concatenate((means, means[:, 1:2] - means[:, :1]), axis=1)
            samples = paired.reshape(len(rows), -1) * 100
            center = samples.mean(1)
            half = 1.96 * samples.std(1, ddof=1) / np.sqrt(samples.shape[1])
            np.testing.assert_allclose(
                np.array(
                    [[float(r[k]) for k in ("bb100", "low95", "high95")] for r in rows]
                ),
                np.c_[center, center - half, center + half],
                atol=0.005001,
                rtol=0,
            )
            labels = ("v15b", "v16", "blueprint", "solve")[: len(modes)] + ("gain",)
            for j, (name, k, seed, t) in enumerate(specs):
                for i, label in enumerate(labels):
                    r = rows[j * len(labels) + i]
                    self.assertEqual(
                        (r["opponent"], r["policy"], int(r["sessions"])),
                        (name, label, n // EP),
                    )
                    if i < len(modes):
                        first = rollout(k, modes[i], seed, EP, -1, t, *args)[0]
                        np.testing.assert_array_equal(scores[j, i, :EP], first)
