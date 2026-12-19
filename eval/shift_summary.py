"""Equal-weight results for a fixed group sharing one session seed stream."""

import csv

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP
from eval.match import report


def matched(scores: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    """Average opponents within the same session before estimating uncertainty."""
    x = scores.reshape(*scores.shape[:2], -1, EP)
    if mask is None:
        return x.mean(axis=(0, 3))
    if mask.shape != (len(x), EP) or not mask.any(1).all():
        raise ValueError("expected a nonempty phase per opponent")
    return np.mean(
        [a[:, :, m].mean(axis=2) for a, m in zip(x, mask, strict=True)], axis=0
    )


def summarize() -> list[tuple]:
    """Report each deal stream separately, preserving correlations across opponents."""

    def load(panel):
        with np.load(ROOT / f"shift-{panel}.npz") as f:
            return f["scores"]

    with np.load(ROOT / "shift-agents.npz") as data:
        agents = data["agents"]
    n = len(agents)
    early = np.arange(EP) / EP < agents[:, 15, None]
    attack = load("attacks")
    repeat = load("replication")
    primary = attack[:n]
    quiet = load("control")
    rows = []

    def add(group, values):
        a, b = values
        for label, x in (("v11", a), ("v12", b), ("gain", b - a)):
            rows.append((group, label, len(x), *report(x)))

    add("primary", matched(primary))
    add("replication", matched(repeat[:n]))
    add("early", matched(primary, early))
    add("late", matched(primary, ~early))
    add("late-control", matched(quiet, ~early))
    add("late-history-effect", matched(primary - quiet, ~early))
    add("historical", matched(attack[n:]))
    add("v10-responses", matched(attack[n : len(repeat)]))
    add("v10-replication", matched(repeat[n:]))
    with (ROOT / "shift-summary.csv").open("w", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    for row in summarize():
        print(*row)
