"""Matched V5/V6 evaluation against the ladder, trained agents and sizing variants."""

from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np

from bots.commitment import CFG
from cfr.holdem import ROOT
from eval.live import CONTINUOUS, EP, FIXED_SIZE, LEARNED, VARIABLE, params, session
from eval.live_ladder import KINDS, NAMES, N, W, frozen, summarise
from eval.match import report

FULL = (1, CONTINUOUS)
LABELS = ("v5", "v6", "blueprint", "solve")


def panels():
    """Assign disjoint deal streams to the ladder, attacks and controlled sweep."""
    fresh = np.load(ROOT / "commit-agents.npz")["agents"]
    ladder = [
        (name, kind, CFG["ladder"] + i * N, np.zeros(16))
        for i, (name, kind) in enumerate(zip(NAMES, KINDS))
    ]
    agents = [
        (f"variable-{i}", VARIABLE, CFG["attack"], theta)
        for i, theta in enumerate(fresh)
    ]
    agents += [
        (f"trained-{4 + i // 3}-{i % 3}", LEARNED, CFG["attack"], theta)
        for i, theta in enumerate(frozen())
    ]
    sweep = [
        (f"{x:.1%}", FIXED_SIZE, CFG["sweep"], np.array([x])) for x in CFG["fractions"]
    ]
    return {
        "commit-ladder": (ladder, FULL + (2, 3), N),
        "commit-attacks": (agents, FULL, N),
        "commit-sweep": (sweep, FULL, CFG["sweep_pairs"]),
    }


def simulate(spec, mode, start, count):
    _, kind, seed, theta = spec
    return session(kind, mode, seed + start, count, -1, theta, *params())[0]


def run():
    suites = panels()
    scores = {}
    jobs = {}
    pending = {}
    with ProcessPoolExecutor(W) as pool:
        # Finish the near-all-in matchup and new attackers early.
        order = [("commit-ladder", 9)]
        order.extend(
            (name, i)
            for name in ("commit-attacks", "commit-sweep", "commit-ladder")
            for i in range(len(suites[name][0]))
            if (name, i) != ("commit-ladder", 9)
        )
        for name, i in order:
            panel, modes, count = suites[name]
            if count % EP:
                raise ValueError("sessions must be complete")
            if name not in scores:
                scores[name] = np.empty((len(panel), len(modes), count))
                pending[name] = np.zeros(len(panel), int)
            for j, mode in enumerate(modes):
                for part in range(W):
                    start = count // EP * part // W * EP
                    end = count // EP * (part + 1) // W * EP
                    future = pool.submit(simulate, panel[i], mode, start, end - start)
                    jobs[future] = name, i, j, start, end
                    pending[name][i] += 1
        for future in as_completed(jobs):
            name, i, j, start, end = jobs[future]
            scores[name][i, j, start:end] = future.result()
            pending[name][i] -= 1
            if not pending[name][i]:
                panel, modes, count = suites[name]
                a, b = scores[name][i, :2].reshape(2, -1, EP).mean(2)
                print(panel[i][0], report(a), report(b), report(b - a), flush=True)
                if not pending[name].any():
                    summarise(name, scores[name], [x[0] for x in panel], LABELS)


if __name__ == "__main__":
    run()
