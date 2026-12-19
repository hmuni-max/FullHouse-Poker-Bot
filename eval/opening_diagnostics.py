"""Audit public size responses on the original deals and the V16 holdout."""

import csv

import numpy as np

from bots import probing as p
from cfr.holdem import ROOT
from eval.live import BALANCED, CONTEXT, EP, params, rollout
from eval.opening import CFG, group, target
from eval.risk_check import review


def profile(spec: tuple, mode: int, args: tuple, pairs: int) -> tuple:
    """Use equal session weights. Evidence is measured at session end only."""
    name, k, seed, theta = spec
    data = []
    for offset in range(0, pairs, EP):
        _, _, hist, _ = rollout(k, mode, seed + offset, EP, -1, theta, *args)
        a, b = hist[0]
        data.append(
            (
                a[1] / max(1, a[0]),
                a[6] / max(1, a[1]),
                a[p.N],
                b[p.N],
                a[p.RAISE] / max(1, a[p.N]),
                a[p.FOLD] / max(1, a[p.N]),
                b[p.FOLD] / max(1, b[p.N]),
                p.price_response(hist),
            )
        )
    return (
        name,
        "v15b" if mode == BALANCED else "v16",
        seed,
        len(data),
        *np.round(np.mean(data, axis=0), 5),
    )


def build():
    args = params()
    with (ROOT / "opening-behavior.csv").open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            (
                "opponent",
                "policy",
                "seed",
                "sessions",
                "open_rate",
                "overbet_share",
                "small_n",
                "larger_n",
                "small_raise",
                "small_fold",
                "larger_fold",
                "final_evidence",
            )
        )
        for spec in (target(), review()[-1]):
            out.writerow(profile(spec, BALANCED, args, CFG["stress_pairs"]))
        for spec in group("direct")[0]:
            out.writerow(profile(spec, CONTEXT, args, CFG["stress_pairs"]))


if __name__ == "__main__":
    build()
