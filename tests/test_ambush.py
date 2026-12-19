"""Privacy, response adaptation and deterministic anti-probe opponents."""

import unittest
from unittest.mock import patch

import numpy as np

from bots import probing, sizing
from bots.commitment import profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, STACK, deal, step
from eval import ambush
from eval.ambush_probe import CFG, winners
from eval.live import (
    AMBUSH,
    BALANCED,
    CONTEXT,
    COUNTER,
    EP,
    FINAL,
    PROBE,
    RELATIVE,
    RESILIENT,
    RESPOND,
    leg,
    params,
    rollout,
)


class Attack(unittest.TestCase):
    def test_selection(self):
        self.replay_selection(PROBE, "agents", CFG)

    def test_retrained(self):
        self.replay_selection(RESPOND, "response", CFG["response"])

    def replay_selection(self, mode, source, config):
        args = params()
        with np.load(ROOT / f"ambush-{source}.npz") as f:
            for i, t in enumerate(f["agents"]):
                j = f["validation"][i].argmax()
                np.testing.assert_equal(t, f["archive"][i, j])
                x = rollout(
                    AMBUSH,
                    mode,
                    config["validation"] + i * 100000,
                    config["search"]["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * x.mean(), f["validation"][i, j])

    def test_irregular(self):
        for _, _, _, t in winners(0):

            def schedule(seed, theta=t):
                return [ambush.regime(theta, i, seed)[1] for i in range(EP)]

            starts = np.unique(schedule(123))
            self.assertTrue(len(starts) > 3)
            self.assertGreater(np.ptp(np.diff(starts)), 0)
            self.assertNotEqual(schedule(123), schedule(124))
            self.assertEqual(schedule(123), schedule(123))

    def test_show_order(self):
        def hides(net=5.0, first=0, paid=10, fold=0):
            return ambush.muck((paid, paid, 1, 4, 0, 2, fold), 0, net, first, 0.1, 0.9)

        self.assertTrue(hides())
        self.assertFalse(hides(first=1))
        self.assertFalse(hides(net=-5))
        self.assertFalse(hides(net=0))
        self.assertFalse(hides(fold=1))
        self.assertFalse(hides(paid=STACK))

    def test_public_replay(self):
        """Omit mucked cards just as a match server would do."""
        for mode in (RESPOND, COUNTER, FINAL, RESILIENT, BALANCED, CONTEXT, RELATIVE):
            with self.subTest(mode=mode):
                self.replay_public(mode)

    def test_pressure_replay(self):
        from eval.resilience import CFG as resilience
        from eval.resilience import attackers

        self.replay_public(BALANCED, attackers(resilience["check"])[0])

    def test_large_replay(self):
        from eval.opening import target

        self.replay_public(CONTEXT, target())

    def replay_public(self, mode, spec=None):
        b = Bot(
            2,
            0,
            learn_counter=mode != RESPOND,
            require_openings=mode in (FINAL, RESILIENT, BALANCED, CONTEXT, RELATIVE),
            learn_resilience=mode in (RESILIENT, BALANCED, CONTEXT, RELATIVE),
            selective_counter=mode >= BALANCED,
            learn_opening_context=mode >= CONTEXT,
            relative_pressure=mode == RELATIVE,
        )
        _, k, seed, t = spec or winners(CFG["dev"])[0]
        args = params()
        public = np.zeros((4, 4))
        hidden = 0
        outcomes = []
        for i in range(EP):
            d = deal(seed + i)
            delta = np.zeros_like(b.stats)
            sizes = profile()
            events = np.zeros_like(public)
            change = sizing.empty(True)
            results = []
            net = 0.0
            for seat in (0, 1):
                history = []
                hidden_log = []
                original = ambush.muck

                def show(*args, log=hidden_log, fn=original):
                    x = fn(*args)
                    log.append(x)
                    return x

                def move(s, x, log=history):
                    log.append(x)
                    return step(s, x)

                with (
                    patch("eval.live.step", move),
                    patch("eval.live.ambush.muck", show),
                ):
                    net += (
                        leg.py_func(
                            d,
                            seat,
                            k,
                            mode,
                            *args,
                            b.stats,
                            b.hist,
                            public,
                            -1,
                            delta,
                            events,
                            sizes,
                            t,
                            i / EP,
                            b.signal,
                            change,
                            seed,
                        )
                        / 2
                    )
                results.append((tuple(history), hidden_log[0]))
            outcomes.append(net)
            public += events
            expected = b.hist + sizes
            for seat, (history, mucked) in enumerate(results):
                hidden += int(mucked)
                if history[-1] == -1 or mucked:
                    b.observe(history, seat)
                else:
                    q = 2 * (1 - seat)
                    b.observe(
                        history,
                        seat,
                        opponent_hole=tuple(d[q : q + 2]),
                        board=tuple(d[4:]),
                    )
            np.testing.assert_allclose(b.hist, expected, atol=1e-10)
        if spec is not None:
            self.assertGreater(b.hist[2, 0, probing.RISK], 0)
            self.assertGreaterEqual(
                b.hist[2, 0, probing.EXTREME if mode >= CONTEXT else probing.MODERATE],
                probing.MODERATE_COUNT,
            )
        self.assertGreater(hidden, 0)
        self.assertGreater(b.hist[0, 0, probing.N], 0)
        x, stats, hist, signal = rollout(k, mode, seed, EP, -1, t, *args)
        np.testing.assert_equal(outcomes, x)
        for lhs, rhs in ((stats, b.stats), (hist, b.hist), (signal, b.signal)):
            np.testing.assert_allclose(lhs, rhs, atol=1e-10)

    def test_size_accounting(self):
        state = step(step(INITIAL, 4), 0)
        small = step(state, 7)
        big = step(state, 10)
        self.assertTrue(ambush.small(small))
        self.assertFalse(ambush.small(big))
        h = profile()
        for _ in range(22):
            probing.record(h, small, 28)
            probing.record(h, big, -1)
        self.assertEqual(h[0, 0, probing.RAISE], 22)
        self.assertEqual(h[0, 1, probing.FOLD], 22)
        # One pot size alone cannot distinguish a stack commitment.
        self.assertEqual(probing.confidence(h), 0)
        flop = step(step(INITIAL, 8), 0)
        small2 = step(flop, 14)
        for _ in range(12):
            probing.record(h, small2, 56)
        self.assertEqual(probing.confidence(h), 1)
        w = np.array([0.0, 0.3, 0.3, 0.1, 0.1, 0.2])
        out = probing.adjust(w, flop, h, 4)
        self.assertAlmostEqual(out.sum(), 1)
        self.assertTrue((out >= 0).all())
        self.assertGreater(out[3], w[3])
        self.assertEqual(w[2], 0.3)
        for _ in range(40):
            probing.record(h, big, 40)
        self.assertLess(probing.confidence(h), 0.5)
        h = profile()
        for _ in range(12):
            probing.record(h, small, 14)
            probing.record(h, small2, 28)
        self.assertEqual(probing.confidence(h), 0)
        self.assertFalse(Bot(2, 0, learn_cycle=False).learn_probe_response)

    def test_aggregates(self):
        import csv

        from eval.ambush_summary import groups
        from eval.match import report

        data = groups()
        with (ROOT / "ambush-summary.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(data) * 3)
        for row in rows:
            x, y = data[row["group"]]
            v = {"v13": x, "v14": y, "gain": y - x}[row["policy"]]
            self.assertEqual(
                report(v),
                tuple(float(row[key]) for key in ("bb100", "low95", "high95")),
            )
            self.assertEqual(int(row["sessions"]), len(v))

    def test_phase_mapping(self):
        from eval.ambush_summary import phase_mask, phase_scores

        spec = winners(CFG["dev"])[0]
        mask = phase_mask(spec[3], spec[2], EP * 2)
        self.assertFalse(np.array_equal(mask[0], mask[1]))
        for i in range(EP):
            self.assertEqual(mask[1, i], ambush.regime(spec[3], i, spec[2] + EP)[0])
        data = np.stack([mask, ~mask]).reshape(1, 2, 2 * EP)
        a, b = phase_scores(data, [spec])
        np.testing.assert_equal(a, [[1.0, 1.0], [0.0, 0.0]])
        np.testing.assert_equal(b, [[0.0, 0.0], [1.0, 1.0]])
