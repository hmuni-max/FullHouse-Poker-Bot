"""Check the live training objective, public observations and session-based evidence."""

import csv
import unittest
from unittest.mock import patch

import numpy as np

from bots.defense import call_equity, capture, jam_rate, profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, View, deal, step
from eval.arena_probe import targets
from eval.live import EP, LEARNED, L, S, leg, params, session
from eval.live_feedback import FROZEN
from eval.live_ladder import NAMES, N, sources
from eval.live_restricted import candidates
from eval.probes import score


def interval(values):
    means = values.reshape(-1, EP).mean(1) * 100.0
    center = means.mean()
    half = 1.96 * np.sqrt(
        np.dot(means - center, means - center) / (len(means) * (len(means) - 1))
    )
    return center, center - half, center + half


class Live(unittest.TestCase):
    def test_separate_shoves(self):
        p = profile()
        for _ in range(100):
            capture(p, INITIAL, 4)
            capture(p, step(INITIAL, 4), 200)
        self.assertEqual(p[0, 0, 8], 0)
        self.assertEqual(p[0, 1, 8], 100)
        table = params()[4]
        self.assertGreater(
            call_equity(table, 167, jam_rate(p, 0, 1)),
            call_equity(table, 167, jam_rate(p, 0, 0)),
        )
        before = p.copy()
        capture(p, step(INITIAL, 200), 0)
        np.testing.assert_equal(before, p)

    def test_live_adapter(self):
        bot = Bot(2, 0, 73)
        for history in ((4, 200, -1), (6, 0, 0, 12, 200, 0), (200, 0)):
            bot.observe(history, 0)
        self.assertEqual(bot.hist[0, 1, 8], 1)
        self.assertEqual(bot.hist[1, 1, 8], 1)
        self.assertEqual(bot.stats[1, 0], 1)
        s = step(step(INITIAL, 4), 200)
        v = View(s, (1, 2), (), (4, 200))
        self.assertIn(bot.act(v), (-1, 0))
        self.assertRaises(ValueError, bot.act, View(s, (1, 2), (), (4,)))

    def test_feedback_and_reset(self):
        args = params()
        th = np.load(ROOT / "live-agents-0.npz")["agents"][0]
        seed = L["dev"] + 100000
        x, stats, hist = session(LEARNED, 1, seed, 2 * EP, -1, th, *args)
        y, second, profile2 = session(LEARNED, 1, seed + EP, EP, -1, th, *args)
        np.testing.assert_array_equal(x[EP:], y)
        np.testing.assert_equal(stats, second)
        np.testing.assert_equal(hist, profile2)
        self.assertGreater(stats[0, 1], EP)
        self.assertGreater(hist[:, :, 8].sum(), 0)

    def test_training_matches_public_observe(self):
        """Replay both seats through the public interface and compare every counter."""
        args = params()
        bot = Bot(2, 0, 84, continuous=False)
        theta = np.load(ROOT / "live-agents-1.npz")["agents"][0]
        seed = L["dev"] + 200000
        scores = []
        for pair in range(64):
            d = deal(seed + pair)
            delta, sizes = np.zeros_like(bot.stats), profile()
            histories = []
            total = 0.0
            for seat in range(2):
                with patch("eval.live.step", wraps=step) as move:
                    total += leg.py_func(
                        d,
                        seat,
                        LEARNED,
                        1,
                        *args,
                        bot.stats,
                        bot.hist,
                        np.zeros((4, 4)),
                        -1,
                        delta,
                        np.zeros((4, 4)),
                        sizes,
                        theta,
                        pair / EP,
                    )
                histories.append(tuple(call.args[1] for call in move.call_args_list))
            scores.append(total / 2)
            expected_stats, expected_hist = bot.stats + delta, bot.hist + sizes
            for seat, history in enumerate(histories):
                bot.observe(history, seat)
            np.testing.assert_array_equal(bot.stats, expected_stats)
            np.testing.assert_array_equal(bot.hist, expected_hist)
        replay, stats, hist = session(LEARNED, 1, seed, len(scores), -1, theta, *args)
        np.testing.assert_array_equal(scores, replay)
        np.testing.assert_array_equal(bot.stats, stats)
        np.testing.assert_array_equal(bot.hist, hist)

    def test_search_replay(self):
        args = params()
        for variant in (0, 1):
            f = np.load(ROOT / f"live-agents-{variant}.npz")
            for j, theta in enumerate(f["agents"]):
                best = f["validation"][j].argmax()
                np.testing.assert_equal(theta, f["archive"][j, best])
                seed = L["select_new" if variant else "challenge"] + j * 100000
                x = session(
                    LEARNED, variant, seed, S["validate_pairs"], -1, theta, *args
                )[0]
                self.assertAlmostEqual(-100 * x.mean(), f["validation"][j, best])


class Audit(unittest.TestCase):
    def test_ladder_and_trained(self):
        args = params()
        for name, offset in (("live-attacks", len(NAMES)), ("live-ladder", 0)):
            x = np.load(ROOT / f"{name}.npz")["scores"]
            with (ROOT / f"{name}.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), len(x) * (x.shape[1] + 1))
            for i, y in enumerate(x):
                k, seed, theta = sources(i + offset)
                for m, z in enumerate((*y, y[1] - y[0])):
                    row = rows[i * (len(y) + 1) + m]
                    self.assertEqual(int(row["sessions"]), N // EP)
                    np.testing.assert_allclose(
                        [float(row[q]) for q in ("bb100", "low95", "high95")],
                        interval(z),
                        atol=0.005001,
                    )
                    if m < len(y):
                        actual = session(k, m, seed + EP, EP, -1, theta, *args)[0]
                        np.testing.assert_array_equal(actual, z[EP : 2 * EP])

    def test_responses(self):
        args = params()
        f = np.load(ROOT / "live-restricted.npz")
        bank = candidates()
        for m in (0, 1):
            for j, i in enumerate(f["chosen"][m]):
                _, k, style, theta = bank[i]
                y = -session(k, m, L["restricted_test"], EP, style, theta, *args)[0]
                np.testing.assert_equal(y, f["scores"][m, j, :EP])
        saved = np.load(ROOT / "live-probes.npz")
        for i, target in enumerate(targets()):
            response = np.load(ROOT / f"live-br-{i}-0.npz")["avg"]
            np.testing.assert_equal(
                score(L["probe_seed"], 64, target, response, args[1]),
                saved["scores"][i, 0, i, :64],
            )

    def test_frozen_statistics(self):
        args = params()
        frozen = np.load(ROOT / "live-feedback.npz")["frozen"]
        dynamic = np.concatenate(
            (
                np.load(ROOT / "live-ladder.npz")["scores"][-3:, 1],
                np.load(ROOT / "live-attacks.npz")["scores"][:, 1],
            )
        )
        with (ROOT / "live-feedback.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(frozen.shape, dynamic.shape)
        for i, (a, b) in enumerate(zip(frozen, dynamic)):
            k, seed, theta = sources(i + len(NAMES) - 3)
            values, stats, hist = session(k, FROZEN, seed, EP, -1, theta, *args)
            np.testing.assert_array_equal(values, a[:EP])
            self.assertFalse(stats.any() or hist.any())
            # No policy knows anything about the opponent before the first pair.
            np.testing.assert_array_equal(a[::EP], b[::EP])
            for j, x in enumerate((a, b, b - a)):
                row = rows[3 * i + j]
                np.testing.assert_allclose(
                    [float(row[q]) for q in ("bb100", "low95", "high95")],
                    interval(x),
                    atol=0.005001,
                )
