"""Regressions for repeated-switch opponents and public adaptive play."""

import itertools
import unittest

import numpy as np

from bots import cycle
from bots.commitment import DRIFT, capture, profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, deal, step
from eval.cycle_probe import CFG, mask, winners
from eval.live import CYCLE, EP, SHIFT, hunter, params, rollout


class Training(unittest.TestCase):
    def test_winners(self):
        args = params()
        s = CFG["search"]
        with np.load(ROOT / "cycle-agents.npz") as f:
            self.assertEqual(
                f["trace"].shape, (len(s["initial"]), s["rounds"], s["population"])
            )
            for i, t in enumerate(f["agents"]):
                j = f["validation"][i].argmax()
                np.testing.assert_array_equal(t, f["archive"][i, j])
                y = rollout(
                    CYCLE,
                    SHIFT,
                    CFG["validation"] + i * 100000,
                    s["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * y.mean(), f["validation"][i, j])
                self.assertGreaterEqual(np.count_nonzero(np.diff(mask(t))), 3)

    def test_switch_boundaries(self):
        t = winners(0)[0][3].copy()
        t[15], t[25], t[26], t[27] = 0.5, 100, 0.0, 0.25
        expected = (np.arange(EP) % 100) >= np.where(np.arange(EP) < 100, 50, 25)
        np.testing.assert_array_equal(mask(t), expected)
        t[7:10] = t[22:24] = 1.1
        t[12] = t[16] = t[17] = 1.1
        t[18] = 0.0
        eq = params()[2]
        s, _ = step(step(INITIAL, 4, STACK)[0], 0, STACK)
        for i in (0, 49, 50, 99, 100, 124, 125, 199, 200, 499):
            x = hunter(s, deal(55), eq, t, i / EP, np.zeros((4, 4)), True)
            self.assertEqual(x > 0, not expected[i])
            step(s, x, STACK)


class Defense(unittest.TestCase):
    def test_respond_to_recent_play(self):
        h = profile()
        state, _ = step(step(INITIAL, 4, STACK)[0], 0, STACK)
        faced, _ = step(state, 8, STACK)
        for i in range(100):
            capture(h, state, 54 if i % 7 == 0 else 0)
            capture(h, faced, 68 if i % 3 == 0 else 0)
        opening = cycle.reliability(h, 0.25, False, 1.0)
        active = cycle.reliability(h, 0.31, True, 1.0)
        self.assertGreater(active, opening)
        self.assertGreater(cycle.density(h, 1, 0.31), cycle.density(h, 1, 0.45))
        h[0, 0, DRIFT] = 5.0
        self.assertLess(cycle.reliability(h, 0.31, True, 1.0), active)
        self.assertEqual(cycle.reliability(profile(), 0.31, True, 1.0), 1.0)
        self.assertFalse(Bot(2, 0, learn_shift=False).learn_cycle)
        self.assertFalse(Bot(2, 0, learn_cycle=False).learn_cycle)

    def test_counter_legality_and_privacy(self):
        from abstraction.cards import actions
        from bots import guard
        from bots.legacy import reseed
        from engine import limits

        s, _ = step(step(INITIAL, 4, STACK)[0], 0, STACK)
        faced, _ = step(s, 8, STACK)
        h = profile()
        for i in range(100):
            capture(h, s, 54 if i % 5 == 0 else 0)
            capture(h, faced, 58 if i % 4 == 0 else 0)
            capture(h, INITIAL, 4)
        e = np.array([1.0, 0.26, 0.0])
        for _ in range(30):
            cycle.learn(h, e, 1.0, 1.0)
        self.assertGreater(cycle.evidence(h, 0.26)[1], cycle.evidence(h, 0.42)[1])
        forced = np.zeros(len(actions(s)))
        forced[0] = 1.0
        out = cycle.counter(forced.copy(), step(s, 54, STACK)[0], h, 0.26, 0.55)
        self.assertGreater(out[2], 0.0)
        self.assertAlmostEqual(out.sum(), 1.0)
        d = deal(451)
        for state in [
            s,
            *[step(s, x, STACK)[0] for x in (12, 33, 43, 54, 76, 90, 107, 140, 189, 200)],
        ]:
            hole = 2 * (1 - state[2])
            hidden = d.copy()
            hidden[hole : hole + 2] = 0
            hidden[7:] = 0
            xs = actions(state)
            w = (xs != -2).astype(float)
            w /= w.sum()

            def decide(cards, w=w, state=state):
                reseed(35)
                return guard.adjust(w, state, cards, h, True, False, None, 2)

            out = decide(d)
            self.assertAlmostEqual(out.sum(), 1.0)
            self.assertTrue(np.all(out >= 0))
            self.assertFalse(out[xs == -2].any())
            np.testing.assert_array_equal(out, decide(hidden))
            if not limits(state)[1]:
                np.testing.assert_array_equal(out, w)

    def test_hidden_and_revealed_outcomes(self):
        from bots.commitment import OBS

        b = Bot(2, 0)
        d = b.decay
        fw = cycle.FOLD_WEIGHT
        b.observe((4, 0, 54, -1), 0)
        b.observe((4, 0, 54, 0, 0, 0, 0, 0), 0)
        # Preflop hands don't add OBS observations (cycle.remember only works postflop)
        self.assertFalse(b.hist[:, :, OBS:].any())
        b.observe((4, 0, 54, 200, -1), 0)
        # First postflop fold weight added (no prior OBS to decay)
        self.assertAlmostEqual(b.hist[0, 0, OBS:].sum(), fw)
        self.assertAlmostEqual(b.hist[0, 1, OBS:].sum(), fw)
        b.observe(
            (4, 0, 54, 0, 0, 0, 0, 0),
            0,
            opponent_hole=(12, 25),
            board=(11, 10, 9, 14, 15),
        )
        # Previous fold weight decayed, reveal adds 1.0
        self.assertAlmostEqual(b.hist[0, 0, OBS:].sum(), fw * d + 1.0)
        saved = b.hist.copy()
        with self.assertRaises(ValueError):
            b.observe(
                (4, 0, 54, 200, -1),
                0,
                opponent_hole=(12, 25),
                board=(11, 10, 9, 14, 15),
            )
        np.testing.assert_equal(b.hist, saved)

    def test_priorities(self):
        import itertools

        from eval.cycle import panels
        from eval.cycle_more import holdout, stress

        lineup = panels()["attacks"][0] + holdout()
        self.assertEqual(len(lineup), len({spec[-1].tobytes() for spec in lineup}))
        blocks = [
            (start, start + n)
            for specs, _, n in panels().values()
            for start in {s[2] for s in specs}
        ]
        for key in (
            "train",
            "validation",
            "diagnostic",
            "dev",
            "check",
            "replication",
            "unseen",
            "stress",
            "reserve",
        ):
            blocks.append((CFG[key], CFG[key] + 1000000))
        for key in ("train", "validation"):
            blocks.append((CFG["response"][key], CFG["response"][key] + 1000000))
        for left, right in itertools.pairwise(sorted(blocks)):
            self.assertLessEqual(left[1], right[0])
        self.assertEqual(len(stress()), len(CFG["periods"]) * len(CFG["stress_bluffs"]))

    def test_frozen_response_validation(self):
        from eval.cycle_more import holdout
        from eval.live import PROBE

        args = params()
        config = CFG["response"]
        with np.load(ROOT / "cycle-response.npz") as f:
            for i, (_, kind, _, theta) in enumerate(holdout()):
                j = f["validation"][i].argmax()
                np.testing.assert_equal(theta, f["archive"][i, j])
                x = rollout(
                    kind,
                    PROBE,
                    config["validation"] + 100000 * i,
                    config["search"]["validate_pairs"],
                    -1,
                    theta,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * x.mean(), f["validation"][i, j])


class Evidence(unittest.TestCase):
    def test_development(self):
        import csv

        from eval.cycle import FULL
        from eval.cycle_dev import selection
        from eval.cycle_summary import scores
        from eval.live import CATCH, GUARD, REACTIVE
        from tests.test_live import interval

        args = params()
        for panel, specs, modes in (
            ("diagnostic", winners(CFG["diagnostic"]), (GUARD, SHIFT, CATCH)),
            ("dev", selection(), (*FULL, REACTIVE)),
        ):
            x = scores(panel)
            with (ROOT / f"cycle-{panel}.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 4 * len(specs))
            for i, (name, k, seed, t) in enumerate(specs):
                for j, m in enumerate(modes):
                    y = rollout(k, m, seed, EP, -1, t, *args)[0]
                    np.testing.assert_array_equal(x[i, j, :EP], y)
                for j, y in enumerate((*x[i], x[i, 1] - x[i, 0])):
                    r = rows[i * 4 + j]
                    self.assertEqual(r["opponent"], name)
                    np.testing.assert_allclose(
                        [float(r[h]) for h in ("bb100", "low95", "high95")],
                        interval(y),
                        atol=0.005001,
                    )

    def test_phases(self):
        import csv

        from eval.cycle_summary import scores
        from eval.match import report

        for source, key, policies in (
            ("diagnostic", "diagnosis", ("v10", "v12", "v11", "gain")),
            ("attacks", "phases", ("v12", "v13", "gain")),
        ):
            with (ROOT / f"cycle-{key}.csv").open() as f:
                rows = {
                    (r["opponent"], r["phase"], r["policy"]): r
                    for r in csv.DictReader(f)
                }
            x = scores(source)
            for i, (name, _, _, theta) in enumerate(winners(0)):
                idx = np.arange(EP)
                period = round(theta[25])
                value = (
                    idx % period
                    >= np.where(idx < period, theta[15], theta[27]) * period
                )
                for phase, sel in (("value", value), ("bluff", ~value)):
                    for policy, y in zip(
                        policies, (*x[i], x[i, 1] - x[i, 0]), strict=True
                    ):
                        r = rows.pop((name, phase, policy))
                        self.assertEqual(int(r["pairs_per_session"]), sel.sum())
                        self.assertEqual(
                            tuple(float(r[k]) for k in ("bb100", "low95", "high95")),
                            report(y.reshape(-1, EP)[:, sel].mean(1)),
                        )
            self.assertFalse(rows)

    def test_aggregates(self):
        import csv

        from eval.cycle_more import controls
        from eval.cycle_summary import scores
        from eval.match import report

        x = scores("attacks")
        y = scores("replication")
        z = scores("control")
        n = len(z)
        with (ROOT / "cycle-summary.csv").open() as f:
            data = {(r["group"], r["policy"]): r for r in csv.DictReader(f)}

        def verify(key, values, spans=None):
            if spans is None:
                spans = [slice(None)] * len(values)
            means = [
                v.reshape(2, -1, EP)[:, :, span].mean(2)
                for v, span in zip(values, spans, strict=True)
            ]
            a, b = np.mean(means, axis=0)
            for policy, v in (("v12", a), ("v13", b), ("gain", b - a)):
                r = data.pop((key, policy))
                self.assertEqual(int(r["sessions"]), len(v))
                self.assertEqual(
                    tuple(float(r[k]) for k in ("bb100", "low95", "high95")), report(v)
                )

        for i, key in enumerate(("cycles", "single-switch", "persistent")):
            verify(key, x[i * n : (i + 1) * n])
            verify("repeat-" + key, y[i * n : (i + 1) * n])
        verify("historical", x[n:])
        verify("older", x[3 * n :])
        verify("unseen", scores("unseen"))
        value = [mask(t) for _, _, _, t in winners(0)]
        verify("value", x[:n], value)
        verify("bluff", x[:n], [~v for v in value])
        a = x[n : 2 * n]
        ends = [int(np.ceil(EP * t[15])) for _, _, _, t in controls()]
        early = [slice(0, j) for j in ends]
        late = [slice(j, None) for j in ends]
        verify("single-before", a, early)
        verify("single-after", a, late)
        verify("single-control", z, late)
        verify("history-effect", a - z, late)
        edges = CFG["recovery"]
        for left, r in itertools.pairwise(edges):
            self.assertLessEqual(max(ends) + r, EP)
            spans = [slice(j + left, j + r) for j in ends]
            verify(f"history-{left + 1}-{r}", a - z, spans)
            verify(f"return-{left + 1}-{r}", a, spans)
        self.assertFalse(data)
