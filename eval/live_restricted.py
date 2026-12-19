"""Independent response selection and holdout against updating full policies."""

import csv
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP, FIXED, LEARNED, L, params, session
from eval.live_ladder import NAMES, N, frozen
from eval.match import report
from eval.restricted import STYLES, R


def candidates():
    empty = np.zeros(16)
    bank = [(f"fixed-{i}", FIXED, i, empty) for i in range(len(STYLES) + 2)]
    bank.extend((f"learned-{j}", LEARNED, -1, x) for j, x in enumerate(frozen()))
    bank.extend((name, 9 + j, -1, empty) for j, name in enumerate(NAMES[-3:]))
    return bank


def run(m: int) -> tuple:
    args = params()
    bank = candidates()

    def score(i, seed, n):
        _, kind, style, theta = bank[i]
        return -session(kind, m, seed, n, style, theta, *args)[0]

    raw = np.array(
        [
            score(i, L["selection"], R["selection_pairs"]).mean() * 100
            for i in range(len(bank))
        ]
    )
    limit = len(STYLES) + 2
    selected = [
        int(raw[:limit].argmax()),
        limit + int(raw[limit:-3].argmax()),
        len(bank) - 3 + int(raw[-3:].argmax()),
    ]
    print("v", m + 4, "response selection", [bank[i][0] for i in selected], flush=True)
    tested = {}
    for i in set(selected + [5]):
        tested[i] = score(i, L["restricted_test"], N)
        print(m, bank[i][0], report(tested[i].reshape(-1, EP).mean(1)), flush=True)
    return raw, selected + [5], np.array([tested[i] for i in selected + [5]])


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        selection, chosen, results = map(np.array, zip(*pool.map(run, (0, 1))))
    np.savez_compressed(
        ROOT / "live-restricted.npz", selection=selection, chosen=chosen, scores=results
    )
    with open(ROOT / "live-restricted.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ("class", "target", "opponent", "response_bb100", "low95", "high95")
        )
        bank = candidates()
        for j, label in enumerate(("fixed", "trained", "unseen", "style5")):
            x = results[:, j].reshape(2, -1, EP).mean(2)
            for i in range(2):
                writer.writerow(
                    (label, f"v{i + 4}", bank[chosen[i, j]][0], *report(x[i]))
                )
            writer.writerow((label, "change", "paired", *report(x[1] - x[0])))
