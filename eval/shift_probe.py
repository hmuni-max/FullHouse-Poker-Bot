"""Measure the post-switch cost of earlier bluffs against V11."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import CATCH, EP, GUARD, SWITCH
from eval.live_ladder import summarise
from eval.match import report
from eval.predictive import simulate
from settings import C

CFG = C["shift"]


def winners(seed: int) -> list:
    with np.load(ROOT / "shift-agents.npz") as f:
        return [
            (f"v11-response-{i}", SWITCH, seed, t) for i, t in enumerate(f["agents"])
        ]


def control(spec: tuple) -> tuple:
    """Suppress early overbet bluffs without changing either phase's value policy."""
    label, k, seed, t = spec
    a = t.copy()
    a[12:15] = 0
    a[18] = 0
    return label, k, seed, a


def history(spec: tuple, modes: tuple, n: int) -> np.ndarray:
    return simulate(control(spec), modes, 0, n)[0]


def probe(spec: tuple) -> np.ndarray:
    n = CFG["diagnostic_pairs"]
    base = simulate(spec, (GUARD, CATCH), 0, n)[0]
    return np.vstack((base, history(spec, (CATCH,), n)))


def phases(path: str, specs: list, scores: np.ndarray, labels: tuple) -> None:
    """Split matched session returns at each attacker's actual first value pair."""
    with (ROOT / f"shift-{path}.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            (
                "opponent",
                "policy",
                "phase",
                "pairs_per_session",
                "bb100",
                "low95",
                "high95",
            )
        )
        for spec, x in zip(specs, scores, strict=True):
            boundary = int(np.ceil(spec[3][15] * EP))
            for name, span in (
                ("early", slice(0, boundary)),
                ("late", slice(boundary, EP)),
            ):
                means = x.reshape(len(x), -1, EP)[:, :, span].mean(2)
                for label, y in zip(labels, means, strict=True):
                    writer.writerow(
                        (
                            spec[0],
                            label,
                            name,
                            boundary if name == "early" else EP - boundary,
                            *report(y),
                        )
                    )


if __name__ == "__main__":
    lineup = winners(CFG["diagnostic"])
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        results = np.array(list(pool.map(probe, lineup)))
    summarise(
        "shift-diagnostic", results, [s[0] for s in lineup], ("v10", "v11", "no-bluffs")
    )
    phases(
        "diagnosis",
        lineup,
        np.stack((results[:, 1], results[:, 2], results[:, 1] - results[:, 2]), axis=1),
        ("v11", "no-bluffs", "history-effect"),
    )
    print((ROOT / "shift-diagnostic.csv").read_text())
    print((ROOT / "shift-diagnosis.csv").read_text())
