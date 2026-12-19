"""Fresh comparison of V7 and V8, with response policies trained against V7."""

import numpy as np

from bots.pressure import CFG
from cfr.holdem import ROOT
from eval.live import PREDICTIVE, PRESSURE, VARIABLE
from eval.predictive import panels as previous
from eval.predictive import run

LABELS = ("v7", "v8", "blueprint", "solve")
FULL = (PREDICTIVE, PRESSURE)


def panels():
    """Use common deals across adversaries, disjoint seeds for other panels."""
    result = {}
    for key, (lineup, _, count) in previous().items():
        specs = [
            (name, kind, CFG[key] + (i * count if key == "ladder" else 0), theta)
            for i, (name, kind, _, theta) in enumerate(lineup)
        ]
        if key == "attacks":
            # When the initial policy wins, also evaluate its best distinct mutation.
            new = []
            seen = {x.tobytes() for _, _, _, x in specs}
            with np.load(ROOT / "pressure-agents.npz") as fitted:
                for i, (archive, scores) in enumerate(
                    zip(fitted["archive"], fitted["validation"])
                ):
                    for j in np.argsort(-scores, kind="stable"):
                        theta = archive[j]
                        if theta.tobytes() in seen:
                            continue
                        seen.add(theta.tobytes())
                        label = "response" if j == scores.argmax() else "alternate"
                        new.append((f"v7-{label}-{i}", VARIABLE, CFG["attacks"], theta))
                        if not np.array_equal(theta, archive[0]):
                            break
            specs[1:1] = new
        result[key] = (specs, FULL + (2, 3) if key == "ladder" else FULL, count)
    return result


if __name__ == "__main__":
    run(panels(), "pressure", LABELS)
