"""Development, check and independent post-freeze comparisons for V15."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from eval.live import EP, PROBE
from eval.live_ladder import N, summarise
from eval.match import report
from eval.predictive import simulate
from eval.resilience import CFG, FULL, LABELS, attackers, bank
from eval.resilience_diag import focus


def replication() -> list:
    return attackers(CFG["repeat"]) + [focus(CFG["repeat"])]


def stress() -> list:
    """Perturb the strongest validation attacker on both sides of size cutoffs."""
    from eval.resilience import ROOT

    with np.load(ROOT / "resilience-agents.npz") as f:
        best = int(f["validation"].max(1).argmax())
    _, k, seed, base = attackers(CFG["challenge"])[best]
    specs = []
    for ratio in CFG["stress_sizes"]:
        t = base.copy()
        t[38:41] = CFG["stress_cap"], CFG["stress_rate"], ratio
        specs.append((f"{ratio:.2f} pot", k, seed, t))
    return specs


def suites() -> dict:
    return {
        "dev": (bank("dev")[:24], FULL, CFG["dev_pairs"]),
        "check": (bank("check")[:24], FULL, CFG["check_pairs"]),
        "replication": (replication(), FULL, N),
        "stress": (stress(), FULL, CFG["stress_pairs"]),
        "unseen": (attackers(CFG["unseen"], "response"), FULL, N),
        "confirm": ([focus(CFG["confirm"])], (*FULL, PROBE), N),
    }


def evaluate(specs, modes, n, key, workers):
    data = np.empty((len(specs), len(modes), n))
    with ProcessPoolExecutor(workers) as pool:
        jobs = []
        for i, spec in enumerate(specs):
            for j in range(workers):
                start = n // EP * j // workers * EP
                end = n // EP * (j + 1) // workers * EP
                jobs.append(
                    (i, start, end, pool.submit(simulate, spec, modes, start, end))
                )
        for i, start, end, job in jobs:
            data[i, :, start:end] = job.result()[0]
            if end == n:
                x, y = data[i, :2].reshape(2, -1, EP).mean(2)
                print(
                    specs[i][0],
                    np.round(data[i].mean(1) * 100, 2),
                    report(y - x),
                    flush=True,
                )
    summarise("resilience-" + key, data, [s[0] for s in specs], (*LABELS[:2], "v13"))


if __name__ == "__main__":
    for panel in sys.argv[1:]:
        if panel in ("dev", "check"):
            evaluate(
                bank(panel)[:24], FULL, CFG[panel + "_pairs"], panel, CFG["workers"]
            )
        else:
            evaluate(*suites()[panel], panel, CFG["secondary_workers"])
