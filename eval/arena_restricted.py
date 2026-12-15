"""Select fixed responses on separate deals. Positive scores favor the responder."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from eval.arena_ladder import LABELS, RESPONSE, ROOT, E, G, pairs, params, pilot
from eval.match import report
from eval.restricted import STYLES, R

TARGETS = (0, 1, 3, 4, 5)
KNOWN = 5


def run(m: int) -> tuple:
    args = params()
    selection = []
    stats = []
    hist = []
    for style in range(len(STYLES) + 2):
        state = pilot(
            RESPONSE, style, G["pilot_seed"], E["pilot"] if m >= 3 else 0, *args
        )
        stats.append(state[0])
        hist.append(state[1])
        x = -pairs(
            RESPONSE, m, G["selection_seed"], R["selection_pairs"], style, *state, *args
        )
        selection.append(100 * x.mean())
    best = int(np.argmax(selection))
    print(LABELS[m], "selected style", best, flush=True)

    def heldout(j: int) -> np.ndarray:
        return -pairs(
            RESPONSE, m, G["test_seed"], E["pairs"], j, stats[j], hist[j], *args
        )

    y = heldout(best)
    known = heldout(KNOWN) if m >= 3 and best != KNOWN else y
    print(
        LABELS[m],
        "response",
        report(y),
        "known" if m >= 3 else "",
        report(known) if m >= 3 else "",
        flush=True,
    )
    return y, known, selection, stats, hist


if __name__ == "__main__":
    with ProcessPoolExecutor(min(3, E["workers"])) as pool:
        tasks = {m: pool.submit(run, m) for m in (4, 5, 3, 0, 1)}
        scores, known, sel, stats, hist = map(
            np.array, zip(*(tasks[m].result() for m in TARGETS))
        )
    np.savez_compressed(
        ROOT / "arena-restricted.npz",
        scores=scores,
        style5=known[2:],
        selection=sel,
        stats=stats,
        hist=hist,
    )
    with open(ROOT / "arena-restricted.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ("test", "target", "style", "response_bb100", "low95", "high95")
        )
        for i, m in enumerate(TARGETS):
            writer.writerow(
                ("selected", LABELS[m], sel[i].argmax(), *report(scores[i]))
            )
            if m >= 3:
                writer.writerow(
                    ("previous-exploit", LABELS[m], KNOWN, *report(known[i]))
                )
        for label, x in (("selected", scores), ("previous-exploit", known)):
            for name, i, j in (
                ("blueprint", 1, 0),
                ("full", 3, 2),
                ("range", 4, 2),
                ("selfplay", 3, 4),
            ):
                if i == 1 and label != "selected":
                    continue
                writer.writerow(
                    (label, name + "-change", "paired", *report(x[i] - x[j]))
                )
