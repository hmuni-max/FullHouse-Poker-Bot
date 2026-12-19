"""Sequential evidence, phase boundaries, and replay of V11 training."""

import itertools
import unittest

import numpy as np

from bots import shift
from bots.commitment import DRIFT, MEDIUM, profile
from bots.solver import Bot
from cfr.holdem import ROOT
from engine import INITIAL, deal, step
from eval.live import CATCH, SWITCH, hunter, params, rollout
from eval.shift_probe import CFG, control, winners


class Change(unittest.TestCase):
    def test_decline_and_recovery(self):
        h = profile()

        def update(faced, raises):
            d = profile()
            d[1, 1, 0] = faced
            d[1, 1, MEDIUM] = raises
            shift.advance(h, d, (0.0, 0.0))
            h[:] += d

        update(15, 4)
        self.assertEqual(h[0, 1, DRIFT], 0)
        update(1, 1)
        self.assertEqual(h[0, 1, DRIFT], 1)
        self.assertEqual(shift.retention(h), 1)
        for _ in range(45):
            update(1, 0)
        self.assertEqual(shift.retention(h), 0)
        for _ in range(15):
            update(1, 1)
        self.assertEqual(shift.retention(h), 1)

    def test_unarmed_and_openings(self):
        h = profile()
        d = profile()
        d[1, 1, 0] = 150
        d[1, 1, MEDIUM] = 6
        shift.advance(h, d, (0.0, 0.0))
        self.assertEqual(d[0, 1, DRIFT], 0)
        h[0, 1, DRIFT] = 1
        d = profile()
        d[3, 0, 0] = 100
        shift.advance(h, d, (0.0, 0.0))
        self.assertEqual(d[0, 0, DRIFT], 0)
        self.assertFalse(Bot(2, 0, learn_catch=False).learn_shift)
        self.assertFalse(Bot(2, 0, learn_shift=False).learn_shift)

    def test_bluff_cutoff(self):
        t = winners(0)[0][-1].copy()
        t[7:10] = 1.1
        t[22:24] = 1.1
        t[12] = t[16] = t[17] = 1.1
        t[18] = 0
        state = step(step(INITIAL, 4), 0)

        def decision(t, progress):
            return hunter(
                state, deal(55), params()[2], t, progress, np.zeros((4, 4)), True
            )

        self.assertGreater(decision(t, 0.0), 0)
        self.assertEqual(decision(t, t[15]), 0)
        quiet = control(("", SWITCH, 1, t))[-1]
        self.assertEqual(decision(quiet, 0.0), 0)
        t[22] = 0.0
        self.assertGreater(decision(t, t[15]), 0)

    def test_validation(self):
        args = params()
        s = CFG["search"]
        with np.load(ROOT / "shift-agents.npz") as data:
            self.assertEqual(
                data["trace"].shape, (len(s["initial"]), s["rounds"], s["population"])
            )
            for i, t in enumerate(data["agents"]):
                j = data["validation"][i].argmax()
                np.testing.assert_array_equal(t, data["archive"][i, j])
                y = rollout(
                    SWITCH,
                    CATCH,
                    CFG["validation"] + i * 100000,
                    s["validate_pairs"],
                    -1,
                    t,
                    *args,
                )[0]
                self.assertAlmostEqual(-100 * y.mean(), data["validation"][i, j])

    def test_unique_policies_and_seed_blocks(self):
        from eval.shift import panels

        suites = panels()
        specs = suites["attacks"][0]
        self.assertEqual(len(specs), len({s[3].tobytes() for s in specs}))
        blocks = [
            (s, s + n)
            for lineup, _, n in suites.values()
            for s in {t[2] for t in lineup}
        ]
        for name in (
            "train",
            "validation",
            "diagnostic",
            "dev",
            "replication",
            "stress",
            "check",
        ):
            blocks.append((CFG[name], CFG[name] + 1000000))
        blocks.append((CFG["followup"], CFG["followup"] + CFG["followup_pairs"]))
        blocks.sort()
        for left, right in itertools.pairwise(blocks):
            self.assertLessEqual(left[1], right[0])

    def test_phase_scores(self):
        """Audit both phase splits and the counterfactual paired estimates."""
        import csv

        from eval.live import EP, GUARD
        from eval.match import report

        args = params()

        def scores(key):
            with np.load(ROOT / f"shift-{key}.npz") as data:
                return data["scores"]

        diag = scores("diagnostic")
        quiet = scores("control")
        real = scores("attacks")[: len(quiet)]
        specs = winners(CFG["diagnostic"])
        for i, s in enumerate(specs):
            for j, mode in enumerate((GUARD, CATCH, CATCH)):
                _, k, seed, theta = control(s) if j == 2 else s
                x = rollout(k, mode, seed, EP, -1, theta, *args)[0]
                np.testing.assert_array_equal(diag[i, j, :EP], x)
        for key in ("diagnosis", "history"):
            with (ROOT / f"shift-{key}.csv").open() as f:
                rows = list(csv.DictReader(f))
            indexed = {(r["opponent"], r["phase"], r["policy"]): r for r in rows}
            self.assertEqual(len(indexed), len(rows))
            for i, (name, _, _, theta) in enumerate(specs):
                a, b = real[i]
                c, d = quiet[i]
                x, y = diag[i, 1:]
                vals = (
                    {"v11": x, "no-bluffs": y, "history-effect": x - y}
                    if key == "diagnosis"
                    else {
                        "v11": a,
                        "v12": b,
                        "gain": b - a,
                        "quiet-v11": c,
                        "quiet-v12": d,
                        "effect-v11": a - c,
                        "effect-v12": b - d,
                        "effect-change": (b - d) - (a - c),
                    }
                )
                for phase in ("early", "late"):
                    mask = (np.arange(EP) / EP < theta[15]) == (phase == "early")
                    for label, z in vals.items():
                        r = indexed.pop((name, phase, label))
                        self.assertEqual(int(r["pairs_per_session"]), mask.sum())
                        actual = tuple(
                            float(r[k]) for k in ("bb100", "low95", "high95")
                        )
                        self.assertEqual(
                            actual, report(z.reshape(-1, EP)[:, mask].mean(1))
                        )
            self.assertFalse(indexed)

    def test_summary(self):
        import csv

        from eval.live import EP
        from eval.match import report

        with (ROOT / "shift-summary.csv").open() as f:
            rows = {(r["group"], r["policy"]): r for r in csv.DictReader(f)}
        specs = winners(0)
        with np.load(ROOT / "shift-attacks.npz") as data:
            scores = data["scores"]
        with np.load(ROOT / "shift-control.npz") as data:
            quiet = data["scores"]
        with np.load(ROOT / "shift-replication.npz") as data:
            repeat = data["scores"]
        n = len(specs)
        self.assertEqual(len(rows), 27)
        self.assertEqual(len(repeat), 2 * n)
        groups = {
            "primary": scores[:n],
            "replication": repeat[:n],
            "historical": scores[n:],
            "v10-responses": scores[n : 2 * n],
            "v10-replication": repeat[n:],
            "early": scores[:n],
            "late": scores[:n],
            "late-control": quiet,
            "late-history-effect": scores[:n] - quiet,
        }
        for key, observed in groups.items():
            means = []
            for i, series in enumerate(observed):
                x = series.reshape(2, -1, EP)
                if key.startswith(("early", "late")):
                    k = int(np.ceil(EP * specs[i][3][15]))
                    x = x[:, :, :k] if key == "early" else x[:, :, k:]
                means.append(x.mean(2))
            a, b = np.mean(means, axis=0)
            for label, y in (("v11", a), ("v12", b), ("gain", b - a)):
                r = rows.pop((key, label))
                self.assertEqual(int(r["sessions"]), len(y))
                np.testing.assert_allclose(
                    [float(r[k]) for k in ("bb100", "low95", "high95")],
                    report(y),
                    atol=0.010001,
                )
        self.assertFalse(rows)

    def test_decision_counts(self):
        import csv

        with (ROOT / "shift-decisions.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 4 * len(winners(0)))
        for r in rows:
            n = sum(int(r[k]) for k in ("fold", "call", "raise"))
            self.assertLessEqual(int(r["fully_suppressed"]), int(r["reduced"]))
            self.assertLessEqual(int(r["reduced"]), n)
            if r["policy"] == "v11":
                self.assertEqual(int(r["reduced"]), 0)
            self.assertAlmostEqual(
                float(r["fold_percent"]), 100 * int(r["fold"]) / n, delta=0.00501
            )

    def test_recovery(self):
        """Verify each bin directly from paired scores on the common horizon."""
        import csv
        from xml.etree import ElementTree

        from eval.live import EP
        from eval.match import report

        with (ROOT / "shift-recovery.csv").open() as f:
            rows = list(csv.DictReader(f))
        with np.load(ROOT / "shift-control.npz") as data:
            quiet = data["scores"]
        with np.load(ROOT / "shift-attacks.npz") as data:
            effects = data["scores"][: len(quiet)] - quiet
        boundaries = [int(np.ceil(t[15] * EP)) for _, _, _, t in winners(0)]
        prior = 0
        for i in range(0, len(rows), 3):
            first = int(rows[i]["first_pair"]) - 1
            last = int(rows[i]["last_pair"])
            self.assertEqual(first, prior)
            self.assertGreater(last, first)
            prior = last
            samples = []
            for j, k in enumerate(boundaries):
                x = effects[j].reshape(2, -1, EP)
                samples.append(x[:, :, k + first : k + last].mean(2))
            a, b = np.mean(samples, axis=0)
            for r, y in zip(rows[i : i + 3], (a, b, b - a), strict=True):
                self.assertEqual(int(r["sessions"]), len(y))
                np.testing.assert_allclose(
                    [float(r[k]) for k in ("bb100", "low95", "high95")],
                    report(y),
                    atol=0.010001,
                )
        self.assertEqual(prior, EP - max(boundaries))
        xml = ElementTree.parse(ROOT / "shift-recovery.svg")
        self.assertEqual(len(xml.findall(".//{*}circle")), 2 * len(rows) // 3)

    def test_followup(self):
        """Recreate the first and last sessions of the post-hoc holdout."""
        import csv

        from eval.live import EP
        from eval.match import report
        from eval.shift import FULL
        from eval.shift_followup import opponent

        name, kind, seed, theta = opponent()
        n = CFG["followup_pairs"]
        with np.load(ROOT / "shift-followup.npz") as f:
            self.assertEqual(f["scores"].shape, (1, 2, n))
            scores = f["scores"][0]
        with (ROOT / "shift-followup.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        args = params()
        for m, series in zip(FULL, scores, strict=True):
            for k in (0, n - EP):
                y = rollout(kind, m, seed + k, EP, -1, theta, *args)[0]
                np.testing.assert_array_equal(y, series[k : k + EP])
        a, b = scores.reshape(2, -1, EP).mean(2)
        for r, y in zip(rows, (a, b, b - a), strict=True):
            self.assertEqual(r["opponent"], name)
            self.assertEqual(int(r["sessions"]), n // EP)
            self.assertEqual(
                tuple(float(r[k]) for k in ("bb100", "low95", "high95")), report(y)
            )
