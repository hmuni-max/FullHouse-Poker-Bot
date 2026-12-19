"""Fresh V6/V7 comparisons with per-session sizing diagnostics."""

import csv
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache

import numpy as np

from bots.sizing import CFG, estimate_signal
from cfr.holdem import ROOT
from eval.commitment import panels as historical
from eval.live import CONTINUOUS, CONTROL, EP, PREDICTIVE, params, rollout
from eval.live_ladder import W, summarise
from eval.match import report

MODES = (CONTINUOUS, PREDICTIVE)
LABELS = ("v6", "v7", "v5", "blueprint", "solve")
assets = lru_cache(maxsize=1)(params)


def panels():
    result = {}
    for name, (opponents, _, n) in historical().items():
        key = name.removeprefix("commit-")
        seed = CFG["attack" if key == "attacks" else key]
        lineup = [
            (label, k, seed + (i * n if key == "ladder" else 0), theta)
            for i, (label, k, _, theta) in enumerate(opponents)
        ]
        result[key] = (lineup, MODES + (1, 2, 3) if key == "ladder" else MODES, n)
    controls = [
        (label, CONTROL, CFG["control"], np.array([direction], dtype=float))
        for direction, label in enumerate(("inverse", "independent", "positive"), -1)
    ]
    result["controls"] = (controls, MODES, CFG["control_pairs"])
    return result


def simulate(spec, modes, start, stop):
    _, kind, seed, theta = spec
    args = assets()
    values = np.empty((len(modes), stop - start))
    diagnostics = np.empty(((stop - start) // EP, 4))
    for j, mode in enumerate(modes):
        for i in range(start, stop, EP):
            scores, _, _, model = rollout(kind, mode, seed + i, EP, -1, theta, *args)
            values[j, i - start : i - start + EP] = scores
            if mode == (PREDICTIVE if PREDICTIVE in modes else modes[0]):
                diagnostics[(i - start) // EP] = (
                    *estimate_signal(model),
                    model[:, 0].sum(),
                )
    return values, diagnostics


def run(suites=None, prefix="sizing", labels=LABELS, workers=W):
    if suites is None:
        suites = panels()
    jobs = {}
    scores = {}
    models = {}
    pending = {}
    with ProcessPoolExecutor(workers) as pool:
        for key in ("attacks", "ladder", "sweep", "controls"):
            lineup, modes, n = suites[key]
            if n % EP:
                raise ValueError("use complete sessions")
            scores[key] = np.empty((len(lineup), len(modes), n))
            models[key] = np.empty((len(lineup), n // EP, 4))
            pending[key] = np.full(len(lineup), workers)
            order = range(len(lineup))
            if key == "ladder":
                order = sorted(
                    order, key=lambda i: lineup[i][0] not in ("random", "near-all-in")
                )
            for i in order:
                for part in range(workers):
                    start = n // EP * part // workers * EP
                    stop = n // EP * (part + 1) // workers * EP
                    jobs[pool.submit(simulate, lineup[i], modes, start, stop)] = (
                        key,
                        i,
                        start,
                        stop,
                    )
        for task in as_completed(jobs):
            key, i, start, stop = jobs[task]
            scores[key][i, :, start:stop], models[key][i, start // EP : stop // EP] = (
                task.result()
            )
            pending[key][i] -= 1
            if pending[key][i]:
                continue
            lineup, modes, n = suites[key]
            means = scores[key][i].reshape(len(modes), -1, EP).mean(2)
            print(
                lineup[i][0],
                report(means[0]),
                report(means[1]),
                report(means[1] - means[0]),
                np.round(models[key][i].mean(0), 3),
                flush=True,
            )
            if not pending[key].any():
                summarise(
                    prefix + "-" + key, scores[key], [row[0] for row in lineup], labels
                )

    np.savez_compressed(ROOT / f"{prefix}-models.npz", **models)
    with (ROOT / f"{prefix}-models.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ("panel", "opponent", "slope", "strength", "weight", "observations")
        )
        for key, (lineup, _, _) in suites.items():
            for spec, signals in zip(lineup, models[key]):
                writer.writerow((key, spec[0], *np.round(signals.mean(0), 5)))


if __name__ == "__main__":
    run()
