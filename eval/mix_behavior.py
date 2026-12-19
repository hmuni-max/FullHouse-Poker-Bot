"""Verify actual opening variation from live, public opponent observations."""

import csv

import numpy as np

from bots import probing as p
from cfr.holdem import ROOT
from engine import INITIAL, STACK
from eval.live import CONTEXT, EP, RELATIVE, params, rollout
from eval.mixing import CFG, group


def audit(spec, mode, pairs, args):
    """Measure variability within sessions, excluding ordinary opens and re-raises."""
    name, kind, seed, t = spec
    measures = []
    for i in range(0, pairs, EP):
        h = rollout(kind, mode, seed + i, EP, -1, t, *args)[2]
        a, b = h[0]
        o = h[2, 0]
        n = o[p.MODERATE] + o[p.EXTREME]
        var = 0.0 if n < 2 else max(0.0, o[p.RISK2] / n - (o[p.RISK] / n) ** 2)
        sd = var**0.5 * (STACK - max(INITIAL[:2]))
        measures.append(
            [
                n,
                sd,
                sd > 1e-5,
                a[p.RAISE] / max(1, a[p.N]),
                a[p.FOLD] / max(1, a[p.N]),
                b[p.FOLD] / max(1, b[p.N]),
                p.price_response(h),
                p.response_gap(h),
            ]
        )
    return [
        name,
        "v16" if mode == CONTEXT else "v17",
        int(seed),
        len(measures),
        *np.round(np.mean(measures, 0), 6),
    ]


def build():
    args = params()
    with (ROOT / "mix-behavior.csv").open("w", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(
            [
                "opponent",
                "policy",
                "seed",
                "sessions",
                "oversize_count",
                "sd_chips",
                "mixed_share",
                "raise_small",
                "fold_small",
                "fold_large",
                "legacy_support",
                "relative_support",
            ]
        )
        for mode in (CONTEXT, RELATIVE):
            out.writerow(audit(group("confirm")[0][0], mode, CFG["dev_pairs"], args))
        for key, mode in (("attacks", CONTEXT), ("direct", RELATIVE)):
            for spec in group(key)[0]:
                out.writerow(audit(spec, mode, CFG["dev_pairs"], args))


if __name__ == "__main__":
    build()
