"""Paired inference across opponents, preserving shared-deal correlations."""

import csv

import numpy as np

from cfr.holdem import ROOT
from eval.cycle import LABELS
from eval.cycle_more import controls
from eval.cycle_probe import CFG, mask, phases, winners
from eval.live import EP
from eval.match import report
from eval.shift_summary import matched


def scores(panel: str) -> np.ndarray:
    with np.load(ROOT / f"cycle-{panel}.npz") as f:
        return f["scores"]


def summarize() -> list:
    """Average each fixed set of opponents inside each shared session."""
    rows = []

    def add(group, y):
        a, b = y
        for name, z in (("v12", a), ("v13", b), ("gain", b - a)):
            rows.append((group, name, len(z), *report(z)))

    agents = winners(CFG["attacks"])
    n = len(agents)
    main = scores("attacks")
    new = main[:n]
    value = np.array([mask(t) for _, _, _, t in agents])
    phases("phases", agents, new, LABELS[:2])
    add("cycles", matched(new))
    add("bluff", matched(new, ~value))
    add("value", matched(new, value))
    add("historical", matched(main[n:]))
    add("older", matched(main[3 * n :]))
    add("single-switch", matched(main[n : 2 * n]))
    add("persistent", matched(main[2 * n : 3 * n]))
    repeat = scores("replication")
    for i, group in enumerate(("cycles", "single-switch", "persistent")):
        add("repeat-" + group, matched(repeat[i * n : (i + 1) * n]))
    add("unseen", matched(scores("unseen")))

    single = main[n : 2 * n]
    quiet = scores("control")
    elapsed = (
        np.arange(EP)
        - np.array([int(np.ceil(t[15] * EP)) for _, _, _, t in controls()])[:, None]
    )
    add("single-before", matched(single, elapsed < 0))
    add("single-after", matched(single, elapsed >= 0))
    add("single-control", matched(quiet, elapsed >= 0))
    add("history-effect", matched(single - quiet, elapsed >= 0))
    for start, stop in zip(CFG["recovery"][:-1], CFG["recovery"][1:], strict=True):
        choose = (elapsed >= start) & (elapsed < stop)
        add(f"history-{start + 1}-{stop}", matched(single - quiet, choose))
        add(f"return-{start + 1}-{stop}", matched(single, choose))
    with (ROOT / "cycle-summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    for row in summarize():
        print(*row)
