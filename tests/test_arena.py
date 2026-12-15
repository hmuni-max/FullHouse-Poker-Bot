"""Independent audits of policy, training and evaluation artifacts."""

import csv
import unittest

import numpy as np

from abstraction.cards import actions
from bots.conditioning import capture, exploit, profile
from bots.model import MAX_TV
from bots.ranges import replay
from bots.solver import Bot
from cfr.arena import DEST, A
from cfr.core import policy
from cfr.history import PATH
from engine import INITIAL, deal, step
from eval.arena_ladder import EP, OPP, RESPONSE, ROOT, E, G, pairs, params, pilot
from eval.arena_restricted import KNOWN, TARGETS
from eval.probes import score


def check_interval(case, row, y, key):
    n = len(y)
    mean = 100 * y.sum() / n
    h = 196 * np.sqrt(np.dot(y - y.mean(), y - y.mean()) / (n * (n - 1)))
    np.testing.assert_allclose(
        [float(row[k]) for k in (key, "low95", "high95")],
        [mean, mean - h, mean + h],
        atol=0.005001,
    )
    case.assertTrue(np.isfinite(y).all())


class Training(unittest.TestCase):
    def test_rounds(self):
        f = np.load(DEST)
        self.assertEqual(f["epoch"], A["epochs"])
        orig = np.load(PATH)["avg"]
        v = orig.sum(1) > 0
        for table in (f["avg"], f["pool"]):
            self.assertTrue(np.isfinite(table).all())
            self.assertGreaterEqual(table.min(), 0)
            np.testing.assert_allclose(table[v].sum(1), 1.0)
        self.assertGreater(
            np.abs(f["avg"][v] - orig[v] / orig[v].sum(1, keepdims=True)).sum(), 0
        )

    def test_observation(self):
        b = Bot(2, 0)
        for _ in range(80):
            b.observe((4, 12, -1), 0)
        np.testing.assert_equal(b.hist[0, 1, :2], [80, 80])
        self.assertEqual(b.hist[0, 0].sum(), 0)
        saved = b.hist.copy()
        self.assertRaises(ValueError, b.observe, (4, 12), 0)
        np.testing.assert_equal(saved, b.hist)

    def test_limit(self):
        eq = params()[2]
        s = step(INITIAL, 12)
        a = replay((12,), s)
        stats = np.array([[90.0, 100.0], [80.0, 100.0], [77.0, 100.0], [23.0, 100.0]])
        hist = profile()
        for _ in range(100):
            capture(hist, INITIAL, 12)
        opts = actions(s)
        for i in range(100):
            w = policy(np.random.default_rng(i).random(len(opts)), opts)
            z = exploit(w, s, deal(i), a, eq, stats, hist)
            self.assertLessEqual(abs(w - z).sum() / 2, MAX_TV + 1e-12)
            self.assertAlmostEqual(z.sum(), 1.0)
            self.assertTrue((z >= 0).all())
            self.assertFalse(z[opts == -2].any())

    def test_probe_replay(self):
        saved = np.load(ROOT / "arena-probes.npz")
        args = params()
        for i, target in enumerate(args[-2:]):
            reply = np.load(ROOT / f"arena-br-{i}-0.npz")["avg"]
            np.testing.assert_equal(
                score(G["probe_seed"], 64, target, reply, args[1]),
                saved["scores"][i, 0, i, :64],
            )
        np.testing.assert_equal(
            score(G["duel_seed"], 64, *args[-2:], args[1]), saved["duel"][:64]
        )


class Results(unittest.TestCase):
    def test_ladder(self):
        x = np.load(ROOT / "arena-ladder.npz")["scores"]
        self.assertEqual(x.shape, (7, 6, E["pairs"]))
        with (ROOT / "arena-ladder.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 84)
        for k, y in enumerate(x):
            y = y if k < 5 else y.reshape(6, -1, EP).mean(2)
            for j, z in enumerate(
                (
                    *y,
                    y[1] - y[0],
                    y[4] - y[3],
                    y[2] - y[1],
                    y[4] - y[2],
                    y[5] - y[3],
                    y[4] - y[5],
                )
            ):
                row = rows[12 * k + j]
                self.assertEqual(row["opponent"], OPP[k])
                self.assertEqual(int(row["units"]), len(z))
                check_interval(self, row, z, "bb100")

    def test_replay(self):
        x = np.load(ROOT / "arena-ladder.npz")["scores"]
        args = params()
        for k in range(len(OPP)):
            init = pilot(k, -1, G["pilot"], E["pilot"] if k < 5 else 0, *args)
            start = EP if k >= 5 else E["pairs"] // 2
            seed = (
                G["seed"] if k < 5 else G["adaptive_seed"] + (k - 5) * E["pairs"]
            ) + start
            n = EP if k >= 5 else 15
            for m in range(6):
                z = pairs(k, m, seed, n, -1, *init, *args)
                np.testing.assert_equal(z, x[k, m, start : start + n])

    def test_responses(self):
        f = np.load(ROOT / "arena-restricted.npz")
        with (ROOT / "arena-restricted.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        args = params()
        for i, m in enumerate(TARGETS):
            j = int(f["selection"][i].argmax())
            for style, saved in [(j, f["scores"][i])] + (
                [(KNOWN, f["style5"][i - 2])] if m >= 3 else []
            ):
                z = -pairs(
                    RESPONSE,
                    m,
                    G["test_seed"],
                    64,
                    style,
                    f["stats"][i, style],
                    f["hist"][i, style],
                    *args,
                )
                np.testing.assert_equal(z, saved[:64])
        for i, row in enumerate(
            [r for r in rows if r["test"] == "selected" and r["style"] != "paired"]
        ):
            self.assertEqual(int(row["style"]), f["selection"][i].argmax())
            check_interval(self, row, f["scores"][i], "response_bb100")

    def test_online(self):
        saved = np.load(ROOT / "arena-online.npz")["scores"]
        args = params()
        init = pilot(RESPONSE, KNOWN, 0, 0, *args)
        for j, m in enumerate((3, 5, 4)):
            y = pairs(RESPONSE, m, G["online_seed"], EP, KNOWN, *init, *args, True)
            np.testing.assert_equal(y, saved[j, 0])
        with (ROOT / "arena-online.csv").open() as f:
            rows = list(csv.DictReader(f))
        for i, x in enumerate((*saved, saved[1] - saved[0])):
            for j, y in enumerate((x, x[:, : EP // 5], x[:, -(EP // 5) :])):
                check_interval(self, rows[i * 3 + j], y.mean(1), "bb100")

    def test_default(self):
        bot = Bot(2, 0)
        np.testing.assert_equal(bot.rich, np.load(PATH)["avg"])
        challenger = Bot(2, 0, adversarial=True)
        np.testing.assert_equal(challenger.rich, np.load(DEST)["avg"])
