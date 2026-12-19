"""Change only the switch point on the strongest validation attacker."""

import numpy as np

from cfr.holdem import ROOT
from eval.live_ladder import summarise
from eval.predictive import simulate
from eval.shift import FULL, LABELS
from eval.shift_probe import CFG, winners


def opponents() -> list:
    with np.load(ROOT / "shift-agents.npz") as data:
        i = int(data["validation"].max(axis=1).argmax())
    _, kind, seed, base = winners(CFG["stress"])[i]
    specs = []
    for fraction in CFG["switch_points"]:
        theta = base.copy()
        theta[15] = fraction
        specs.append((f"{fraction:.0%}", kind, seed, theta))
    return specs


if __name__ == "__main__":
    specs = opponents()
    y = np.array([simulate(spec, FULL, 0, CFG["stress_pairs"])[0] for spec in specs])
    summarise("shift-stress", y, [s[0] for s in specs], LABELS)
    print((ROOT / "shift-stress.csv").read_text())
