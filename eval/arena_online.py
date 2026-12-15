"""Cold-start test of the previous exploit, updating only between duplicate pairs."""

import csv

import numpy as np

from eval.arena_ladder import EP, LABELS, RESPONSE, ROOT, G, pairs, params, pilot
from eval.arena_restricted import KNOWN
from eval.match import report

if __name__ == "__main__":
    args = params()
    init = pilot(RESPONSE, KNOWN, 0, 0, *args)
    results = []
    for m in (3, 5, 4):
        x = pairs(
            RESPONSE, m, G["online_seed"], G["episodes"] * EP, KNOWN, *init, *args, True
        )
        results.append(x.reshape(-1, EP))
        print(LABELS[m], report(results[-1].mean(1)), flush=True)
    np.savez_compressed(ROOT / "arena-online.npz", scores=results)
    with open(ROOT / "arena-online.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("variant", "period", "bb100", "low95", "high95"))
        for label, y in zip(
            ("v3-full", "range-only", "v4-full", "range-gain"),
            (*results, results[1] - results[0]),
        ):
            for period, subset in (
                ("all", y),
                ("first fifth", y[:, : EP // 5]),
                ("last fifth", y[:, -(EP // 5) :]),
            ):
                writer.writerow((label, period, *report(subset.mean(1))))
