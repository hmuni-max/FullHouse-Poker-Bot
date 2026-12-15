"""Blocker-aware preflop equity against percentile bands."""

import numpy as np

from abstraction.cards import pre
from bots.base import sample
from cfr.holdem import ROOT
from engine import jit, rank
from settings import C

G = C["ranges"]
BANDS = G["buckets"]


@jit
def fit(eq: np.ndarray, n: int, seed: int) -> tuple:
    """Estimate joint mass and wins for each canonical hero vs opponent band."""
    np.random.seed(seed)
    weights = np.zeros(169)
    for x in range(52):
        for y in range(x):
            weights[pre(x, y)] += 1
    bands = np.empty(169, np.int64)
    total = 0.0
    for i in np.argsort(-eq):
        bands[i] = int((total + weights[i] / 2) * BANDS / 1326)
        total += weights[i]
    table = np.zeros((169, BANDS, 2))
    d = np.zeros(9, np.int64)
    for i in range(169):
        a, b = divmod(i, 13)
        d[0], d[1] = a, b + 13 * int(a >= b)
        for _ in range(n):
            h = sample(d, 0, 0)
            k = bands[pre(h[2], h[3])]
            x, y = rank(h, 0), rank(h, 1)
            table[i, k, 0] += 1
            table[i, k, 1] += int(x > y) + 0.5 * int(x == y)
    return bands, table / n


if __name__ == "__main__":
    eq = np.load(ROOT / "cards.npz")["eq"]
    bands, table = fit(eq, G["draws"], G["seed"])
    np.savez(ROOT / "matchups.npz", bands=bands, table=table)
    print("MAE vs original", np.abs(table[:, :, 1].sum(1) - eq).mean())
