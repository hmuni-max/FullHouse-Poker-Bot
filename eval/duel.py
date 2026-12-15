"""Direct checkpoint comparison using duplicate seats without either solver."""

import csv

import numpy as np

from eval.match import report
from eval.probes import ROOT, G, score, targets

if __name__ == "__main__":
    old, new = targets()
    y = score(
        G["duel_seed"],
        G["probe_pairs"],
        old,
        new,
        np.load(ROOT / "cards.npz")["centers"],
    )
    np.savez_compressed(ROOT / "duel.npz", scores=y)
    with open(ROOT / "duel.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("strategy", "opponent", "pairs", "bb100", "low95", "high95"))
        writer.writerow(("new-blueprint", "old-blueprint", len(y), *report(y)))
    print(report(y))
