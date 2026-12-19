"""Forward test of the size slope against a street-only strength estimate."""

import csv

import numpy as np

from bots.sizing import CFG, SCALE, XX, XY, N, X, Y, estimate_signal
from cfr.holdem import ROOT
from eval.live import EP, PREDICTIVE, params, rollout
from eval.predictive import panels


def reduction(train: np.ndarray, test: np.ndarray) -> tuple[float, int]:
    """Difference in squared error on later reveals, using sufficient statistics."""
    slope = estimate_signal(train)[0]
    gain = count = 0.0
    for street, (prior, later) in enumerate(zip(train, test)):
        if not prior[N] or not later[N]:
            continue
        mx, my = prior[X] / prior[N], prior[Y] / prior[N]
        # Center the later observations using only the training intercepts.
        cross = later[XY] - mx * later[Y] - my * later[X] + later[N] * mx * my
        square = later[XX] - 2 * mx * later[X] + later[N] * mx * mx
        gain += (2 * slope * cross - slope * slope * square) * (
            100 * SCALE[street]
        ) ** 2
        count += later[N]
    return gain / max(count, 1.0), int(count)


def run():
    args = params()
    suites = panels()
    lineup = [
        spec
        for spec in suites["ladder"][0]
        if spec[0] in ("random", "near-all-in", "TAG")
    ]
    lineup += suites["controls"][0]
    sessions = CFG["prediction_sessions"]
    records = np.zeros((len(lineup), sessions, 2))
    with (ROOT / "sizing-prediction.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ("opponent", "sessions", "observations", "mse_reduction", "low95", "high95")
        )
        for index, (label, kind, _, theta) in enumerate(lineup):
            for j in range(sessions):
                seed = CFG["prediction_seed"] + (index * sessions + j) * EP
                first = rollout(kind, PREDICTIVE, seed, EP // 2, -1, theta, *args)
                full = rollout(kind, PREDICTIVE, seed, EP, -1, theta, *args)
                np.testing.assert_array_equal(first[0], full[0][: EP // 2])
                records[index, j] = reduction(first[3], full[3] - first[3])
            n = records[index, :, 1]
            x = records[index, n > 0, 0]
            delta = 1.96 * x.std(ddof=1) / np.sqrt(len(x))
            row = (
                label,
                len(x),
                int(n.sum()),
                *np.round([x.mean(), x.mean() - delta, x.mean() + delta], 3),
            )
            writer.writerow(row)
            print(label, *row[1:], flush=True)
    np.savez_compressed(ROOT / "sizing-prediction.npz", scores=records)


if __name__ == "__main__":
    run()
