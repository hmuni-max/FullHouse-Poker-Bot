"""Check size information, observation boundaries and matched replay."""

import csv
import unittest
from unittest.mock import patch

import numpy as np

from bots.commitment import profile
from bots.sizing import CFG, SCALE, add_sample, empty, estimate_signal, shown_equity
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, View, deal, step
from eval.live import EP, PREDICTIVE, leg, params, rollout
from eval.predictive import LABELS, panels
from eval.sizing_prediction import reduction
from tests.test_live import interval


class Learning(unittest.TestCase):
    def test_regression(self):
        for direction in (-1, 0, 1):
            model = empty()
            for i in range(80):
                x = (i % 10 + 0.5) / 10
                add_sample(model[i // 40], x, 3 * direction * (x - 0.5))
            slope, mean, weight = estimate_signal(model)
            self.assertAlmostEqual(mean, 0)
            if direction:
                self.assertGreater(direction * slope, 2.5)
                self.assertEqual(weight, 0)
            else:
                self.assertEqual(weight, 1)

    def test_constant_and_sparse(self):
        for n, fixed in [(6, False), (100, True)]:
            model = empty()
            for i in range(n):
                add_sample(model[0], 0.95 if fixed else (i + 1) / n, -0.2)
            self.assertEqual(estimate_signal(model)[2], 0)

    def test_forward_loss(self):
        train, later = empty(), empty()
        for x, y in [(0.2, -0.5), (0.6, 0.7), (0.7, 0.4)]:
            add_sample(train[0], x, y)
        slope = estimate_signal(train)[0]
        gains = []
        for x, y in [(0.3, -0.6), (0.8, 1.0), (0.4, 0.3)]:
            add_sample(later[0], x, y)
            error = y - 0.2
            gains.append(
                (error**2 - (error - slope * (x - 0.5)) ** 2) * (SCALE[0] * 100) ** 2
            )
        value, n = reduction(train, later)
        self.assertEqual(n, 3)
        self.assertAlmostEqual(value, np.mean(gains))

    def test_prediction_results(self):
        with (ROOT / "sizing-prediction.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        signals = np.load(ROOT / "sizing-prediction.npz")["scores"]
        self.assertEqual(len(rows), len(signals))
        for row, panel in zip(rows, signals):
            values = panel[panel[:, 1] > 0, 0]
            error = 1.96 * values.std(ddof=1) / np.sqrt(len(values))
            self.assertEqual(int(row["observations"]), int(panel[:, 1].sum()))
            np.testing.assert_allclose(
                [float(row[k]) for k in ("mse_reduction", "low95", "high95")],
                [values.mean(), values.mean() - error, values.mean() + error],
                atol=0.000501,
            )

    def test_board_prefix(self):
        eq = params()[2]
        a = np.array([1, 4, 7, 11, 17])
        b = np.array([1, 4, 7, 10, 25])
        for r in (0, 1):
            self.assertEqual(
                shown_equity(2, 15, a, r, eq), shown_equity(2, 15, b, r, eq)
            )

    def test_public_showdown_only(self):
        b = Bot(2, 0)
        b.observe((190, -1), 1)
        b.observe((190, 0, 0, 0, 0, 0, 0, 0), 1)
        self.assertFalse(b.signal.any())
        before = [x.copy() for x in (b.stats, b.hist, b.signal)]
        for h, board in [((190, -1), (1, 2, 3, 4, 5)), ((200, 0), (1, 2, 3, 4, 12))]:
            with self.assertRaises(ValueError):
                b.observe(h, 1, opponent_hole=(12, 25), board=board)
        for x, y in zip(before, (b.stats, b.hist, b.signal)):
            np.testing.assert_array_equal(x, y)
        b.observe((200, 0), 1, opponent_hole=(12, 25), board=(1, 2, 3, 4, 5))
        self.assertEqual(b.signal[0, 0], 1)
        self.assertGreater(b.signal[0, 2], 0)

    def test_live_observe_matches_duplicate_sessions(self):
        args = params()
        theta = np.zeros(16)
        seed = CFG["dev"]
        bot = Bot(2, 0, learn_folds=False)
        hands = []
        for pair in range(EP):
            d = deal(seed + pair)
            delta, sizes = np.zeros_like(bot.stats), profile()
            observations = empty()
            histories = []
            total = 0.0
            for seat in (0, 1):
                with patch("eval.live.step", wraps=step) as move:
                    total += leg.py_func(
                        d,
                        seat,
                        0,
                        PREDICTIVE,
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
                        bot.signal,
                        observations,
                    )
                histories.append(tuple(call.args[1] for call in move.call_args_list))
            expected = bot.signal + observations
            for seat, h in enumerate(histories):
                if h[-1] == -1:
                    bot.observe(h, seat)
                else:
                    q = 2 * (1 - seat)
                    bot.observe(
                        h, seat, opponent_hole=tuple(d[q : q + 2]), board=tuple(d[4:])
                    )
            np.testing.assert_allclose(bot.signal, expected, atol=1e-10)
            hands.append(total / 2)
        scores, stats, hist, signal = rollout(
            0, PREDICTIVE, seed, EP, -1, theta, *args, bot.decay
        )
        np.testing.assert_array_equal(hands, scores)
        # signal is not decayed in observe, so it should match rollout exactly
        np.testing.assert_allclose(signal, bot.signal, atol=1e-10)
        self.assertGreater(signal[:, 0].sum(), 25)
        two = rollout(0, PREDICTIVE, seed - EP, EP * 2, -1, theta, *args, bot.decay)
        np.testing.assert_array_equal(two[0][EP:], scores)
        np.testing.assert_array_equal(two[3], signal)

    def test_live_decisions(self):
        for seconds in (0, 0.002):
            bot = Bot(2, seconds)
            for i in range(50):
                add_sample(bot.signal[1], (i + 1) / 50, 0.0)
            h = (4, 0, 190)
            state = INITIAL
            for x in h:
                state = step(state, x)
            self.assertIn(bot.act(View(state, (12, 25), (0, 4, 8), h)), (-1, 0, 200))


class Evidence(unittest.TestCase):
    def test_all_results(self):
        args = params()
        diagnostics = np.load(ROOT / "sizing-models.npz")
        with (ROOT / "sizing-models.csv").open() as f:
            summary = {
                (row["panel"], row["opponent"]): row for row in csv.DictReader(f)
            }
        for panel, (lineup, modes, n) in panels().items():
            scores = np.load(ROOT / f"sizing-{panel}.npz")["scores"]
            with (ROOT / f"sizing-{panel}.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), len(lineup) * (len(modes) + 1))
            self.assertEqual(scores.shape, (len(lineup), len(modes), n))
            for i, (label, k, seed, theta) in enumerate(lineup):
                values = scores[i]
                for j, series in enumerate((*values, values[1] - values[0])):
                    row = rows[i * (len(modes) + 1) + j]
                    self.assertEqual(row["opponent"], label)
                    self.assertEqual(
                        row["policy"], LABELS[j] if j < len(modes) else "gain"
                    )
                    self.assertEqual(int(row["sessions"]), n // EP)
                    np.testing.assert_allclose(
                        [float(row[x]) for x in ("bb100", "low95", "high95")],
                        interval(series),
                        atol=0.005001,
                    )
                    if j < len(modes):
                        actual, _, _, model = rollout(
                            k, modes[j], seed + n - EP, EP, -1, theta, *args
                        )
                        np.testing.assert_array_equal(actual, series[-EP:])
                        if modes[j] == PREDICTIVE:
                            np.testing.assert_allclose(
                                diagnostics[panel][i, -1],
                                (*estimate_signal(model), model[:, 0].sum()),
                            )
                row = summary[panel, label]
                np.testing.assert_allclose(
                    [
                        float(row[k])
                        for k in ("slope", "strength", "weight", "observations")
                    ],
                    diagnostics[panel][i].mean(0),
                    atol=0.0000051,
                )
