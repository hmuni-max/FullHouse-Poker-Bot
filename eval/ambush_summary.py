"""Paired session estimates with phase timing from each actual schedule."""

import csv

import numpy as np

from cfr.holdem import ROOT
from engine import jit
from eval.ambush import EP, regime
from eval.ambush_probe import CFG, winners
from eval.match import report
from eval.shift_summary import matched


@jit
def phase_mask(t: np.ndarray, seed: int, n: int) -> np.ndarray:
    """Recreate the per-session schedule on the evaluation side only."""
    flags = np.empty(n, np.bool_)
    for i in range(n):
        flags[i] = regime(t, i % EP, seed + i - i % EP)[0]
    return flags.reshape(-1, EP)


def phase_scores(scores: np.ndarray, specs: list):
    """Average opponents equally within each session, separately by regime."""
    values = scores.reshape(*scores.shape[:2], -1, EP)
    flags = np.stack([phase_mask(t, seed, scores.shape[-1]) for _, _, seed, t in specs])
    for mask in (flags, ~flags):
        lengths = mask.sum(2)
        if not lengths.min():
            raise ValueError("Each session must contain both regimes")
        by_phase = (values * mask[:, None]).sum(3) / lengths[:, None]
        yield by_phase.mean(0)


def groups() -> dict:
    def load(key):
        with np.load(ROOT / f"ambush-{key}.npz") as f:
            return f["scores"][:, :2]

    specs = winners(CFG["attacks"])
    n = len(specs)
    bank = load("attacks")
    main = bank[:n]
    value, bluff = phase_scores(main, specs)
    return {
        "targeted": matched(main),
        "value": value,
        "bluff": bluff,
        "previous": matched(bank[n:]),
        "ladder": matched(load("ladder")),
        "replication": matched(load("replication")[:n]),
        "unseen": matched(load("unseen")),
        "shown": matched(load("shown")),
        "untargeted": matched(load("untargeted")),
        "stress": matched(load("stress")),
        "followup": matched(load("followup")),
        "check": matched(load("check")[:n]),
        "development": matched(load("dev")[:n]),
    }


def write():
    data = groups()
    with (ROOT / "ambush-summary.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        for key, (x, y) in data.items():
            print(key, report(x), report(y), report(y - x))
            for label, r in (("v13", x), ("v14", y), ("gain", y - x)):
                writer.writerow((key, label, len(r), *report(r)))
    # Same shuffled cards and switch schedule for both counterfactuals.
    with (ROOT / "ambush-effects.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("effect", "policy", "sessions", "bb100", "low95", "high95"))
        for key in ("shown", "untargeted"):
            change = data["targeted"] - data[key]
            for label, r in zip(("v13", "v14"), change, strict=True):
                writer.writerow(("targeted-minus-" + key, label, len(r), *report(r)))


if __name__ == "__main__":
    write()
