"""Independent check after tightening the response to large opening bets."""

import sys

from eval.balance import PREFIX, play
from eval.live import BALANCED, FINAL
from eval.live_ladder import N, summarise
from eval.resilience import CFG, bank
from eval.resilience_check import stress


def review() -> list:
    """Use the same new cards for the original target and the observed regression."""
    names = ("counter-response-4", "variable-2")
    specs = {s[0]: s for s in bank("review")}
    return [specs[name] for name in names]


def large_openings() -> list:
    """Extrapolate the V14c validation winner beyond its training bounds."""
    _, kind, _, template = stress()[0]
    specs = []
    for ratio in CFG["large_sizes"]:
        t = template.copy()
        t[40] = ratio
        specs.append((f"{ratio:.2f} pot", kind, CFG["large_seed"], t))
    return specs


if __name__ == "__main__":
    if "--large" in sys.argv:
        key, group, count = "large", large_openings(), CFG["stress_pairs"]
    else:
        key, group, count = "review", review(), N
    values = play(key, group, (FINAL, BALANCED), count, CFG["secondary_workers"])
    summarise(PREFIX + key, values, [s[0] for s in group], ("v14c", "v15b"))
