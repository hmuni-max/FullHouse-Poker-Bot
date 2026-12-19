"""Report V14c results separately from the frozen first prototype."""

import csv

import numpy as np

from cfr.holdem import ROOT
from eval.ambush_probe import CFG, winners
from eval.ambush_report import chart, dashboard
from eval.ambush_summary import phase_scores
from eval.match import report
from eval.shift_summary import matched


def load(key: str) -> np.ndarray:
    with np.load(ROOT / f"ambush-final-{key}.npz") as f:
        return f["scores"][:, :2]


def groups() -> dict:
    """Average across opponents within a session before computing intervals."""
    specs = winners(CFG["attacks"])
    n = len(specs)
    bank = load("attacks")
    primary = bank[:n]
    value, bluff = phase_scores(primary, specs)
    fresh = load("confirmation")
    return {
        "targeted": matched(primary),
        "value": value,
        "bluff": bluff,
        "previous": matched(bank[n:]),
        "fresh": matched(load("fresh")),
        "ladder": matched(load("ladder")),
        "replication": matched(fresh[:n]),
        "prototype": matched(fresh[n:]),
        "unseen": matched(load("unseen")),
        "controls": matched(load("controls")),
        "sweep": matched(load("sweep")),
    }


def build():
    values = {}
    with (ROOT / "ambush-final-summary.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        for key, (x, y) in groups().items():
            for label, r in (("v13", x), ("v14c", y), ("gain", y - x)):
                values[key, label] = report(r)
                writer.writerow((key, label, len(r), *values[key, label]))
            print(key, report(x), report(y), report(y - x))
    svg = chart(values, final=True)
    (ROOT / "ambush-final-summary.svg").write_text(svg, encoding="utf8")
    (ROOT / "ambush-final-results.html").write_text(
        dashboard(svg, final=True), encoding="utf8"
    )


if __name__ == "__main__":
    build()
