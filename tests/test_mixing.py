"""Reproduce V16 weaknesses, mixed-size training and all matched V17 scores."""

import csv
import itertools
import unittest

import numpy as np

from bots import probing as p
from bots.commitment import OVER, profile
from bots.guard import MIN_OPENINGS, RARE
from cfr.holdem import ROOT
from cfr.mixing import settings
from engine import INITIAL
from eval.ambush import opening_ratio
from eval.live import AMBUSH, CONTEXT, EP, RELATIVE, params, rollout
from eval.live_ladder import N
from eval.mixing import group
from eval.opening import group as old_group
from settings import C


class Defense(unittest.TestCase):
    def test_relative_support(self):
        h = profile()
        h[0, 0, [p.N, p.RAISE, p.FOLD]] = [100, 26, 12]
        h[0, 1, [p.N, p.FOLD]] = [100, 41]
        self.assertEqual(p.response_gap(h), 1.0)
        self.assertLess(p.price_response(h), 0.05)
        for x in (30, 60, 90, 120):
            p.record_open(h, INITIAL, x, True, True)
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True, True)[0], 6)
        h[1, 0, OVER] = p.POST_COUNT
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True, True), (5, 1.0, 1.0))
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True, False)[0], 6)
        for price, field, value in (
            (0, p.RAISE, 12),
            (1, p.FOLD, 25),
            (0, p.FOLD, 28),
            (0, p.N, 18),
            (1, p.N, 18),
            (1, 6, 1),
        ):
            x = h.copy()
            x[0, price, field] = value
            self.assertEqual(p.response_gap(x), 0)
        h[0, 0, :2] = [100, 35]
        h[0, 1, :2] = [100, 20]
        self.assertEqual(p.balance(h, RARE, MIN_OPENINGS, True, True)[0], 2)

    def test_variation(self):
        t = np.array(settings()["search"]["initial"][0])
        t[47], t[48] = 0.5, 0.5
        x = opening_ratio(t, 0.0, 1, 0.55, 0.2, 0.5)
        self.assertEqual(x, t[46])
        self.assertEqual(opening_ratio(t, 0.0, 1, 0.55, 0.9, 0.5), t[40])
        self.assertNotEqual(
            opening_ratio(t, 0.0, 1, 0.8, 0.35, 0.5),
            opening_ratio(t, 0.0, 1, 0.4, 0.35, 0.5),
        )
        for jitter in (0.0, 0.5, 1.0):
            for draw in (0.0, 1.0):
                for progress in (0.0, 0.3, 0.9):
                    ratio = opening_ratio(t, progress, 1, 0.65, draw, jitter)
                    self.assertTrue(2.2 <= ratio <= 49.5)

    def test_reproduce_original(self):
        _, kind, seed, t = old_group("direct")[0][1]
        with np.load(ROOT / "opening-direct.npz") as f:
            original = f["scores"][1, 1]
        result = rollout(kind, CONTEXT, seed, EP, -1, t, *params())[0]
        np.testing.assert_equal(result, original[:EP])
        self.assertEqual(round(original.mean() * 100, 2), -2.95)

    def test_observed_spread(self):
        args = params()
        for key, mode in (("attacks", CONTEXT), ("direct", RELATIVE)):
            for name, k, seed, t in group(key)[0]:
                distinct = False
                for j in range(4):
                    hist = rollout(k, mode, seed + j * EP, EP, -1, t, *args)[2]
                    a = hist[2, 0]
                    n = a[p.MODERATE] + a[p.EXTREME]
                    if n >= 2 and a[p.RISK2] * n - a[p.RISK] ** 2 > 1e-9:
                        distinct = True
                        break
                self.assertTrue(distinct, name)

    def test_replay(self):
        from tests.test_ambush import Attack

        Attack().replay_public(RELATIVE, group("attacks")[0][0])


class Results(unittest.TestCase):
    def selection(self, second):
        cfg = settings(second)
        mode = RELATIVE if second else CONTEXT
        name = "response" if second else "agents"
        args = params()
        with np.load(ROOT / f"mix-{name}.npz") as f:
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
            "prior",
            "replication",
            "sizes",
            "history",
            "holdout",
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
        self.assertGreater(ranges[0][0], C["opening"]["reserve"] + N)

    def test_all_results(self):
        args = params()
        for key in (
            "dev",
            "check",
            "confirm",
            "attacks",
            "direct",
            "prior",
            "replication",
            "sizes",
            "ladder",
            "sweep",
            "controls",
            "history",
            "holdout",
        ):
            specs, n = group(key)
            modes = (CONTEXT, RELATIVE) + ((2, 3) if key == "ladder" else ())
            with np.load(ROOT / f"mix-{key}.npz") as f:
                scores = f["scores"]
            self.assertEqual(scores.shape, (len(specs), len(modes), n))
            with (ROOT / f"mix-{key}.csv").open() as f:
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
            labels = ("v16", "v17", "blueprint", "solve")[: len(modes)] + ("gain",)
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
