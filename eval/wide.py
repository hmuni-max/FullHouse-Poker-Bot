"""V8 and V9 on matched fresh deals against historical and V8-trained policies."""

import numpy as np

from bots.wide import CFG
from cfr.holdem import ROOT
from eval.live import PRESSURE, VARIABLE, WIDE
from eval.predictive import run
from eval.pressure import panels as prior_panels

LABELS = ("v8", "v9", "blueprint", "solve")
FULL = (PRESSURE, WIDE)
PRIORITY = ("v7-response-1", "variable-0")


def responses(specs):
    """Test winners once, including the best mutation when the starting point wins."""
    seen = {theta.tobytes() for _, _, _, theta in specs}
    with np.load(ROOT / "wide-agents.npz") as fitted:
        for i, (archive, scores) in enumerate(
            zip(fitted["archive"], fitted["validation"])
        ):
            for j in np.argsort(-scores, kind="stable"):
                theta = archive[j]
                if theta.tobytes() in seen:
                    continue
                seen.add(theta.tobytes())
                label = "response" if j == scores.argmax() else "alternate"
                yield (f"v8-{label}-{i}", VARIABLE, CFG["attacks"], theta)
                if not np.array_equal(theta, archive[0]):
                    break


def panels():
    suites = {}
    for key, (lineup, _, count) in prior_panels().items():
        specs = [
            (name, kind, CFG[key] + (i * count if key == "ladder" else 0), theta)
            for i, (name, kind, _, theta) in enumerate(lineup)
        ]
        if key == "attacks":
            primary = [
                next(spec for spec in specs if spec[0] == name) for name in PRIORITY
            ]
            specs = (
                primary
                + list(responses(specs))
                + [spec for spec in specs if spec[0] not in PRIORITY]
            )
        suites[key] = (specs, FULL + (2, 3) if key == "ladder" else FULL, count)
    return suites


if __name__ == "__main__":
    run(panels(), "wide", LABELS)
