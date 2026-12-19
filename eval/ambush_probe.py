"""Compare the live V13 policy, probe ablation and attacker controls."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np

from cfr.holdem import ROOT
from eval.ambush import CFG
from eval.live import AMBUSH, PROBE, REACTIVE
from eval.live_ladder import summarise
from eval.predictive import simulate


def winners(seed: int, source: str = "agents") -> list:
    with np.load(ROOT / f"ambush-{source}.npz") as f:
        version = 13 if source == "agents" else 14
        return [
            (f"anti-probe-{version}-{i}", AMBUSH, seed, t)
            for i, t in enumerate(f["agents"])
        ]


def control(spec: tuple, index: int) -> tuple:
    name, k, seed, t = spec
    a = t.copy()
    a[index] = 0.0
    return name, k, seed, a


def probe(spec: tuple) -> np.ndarray:
    n = CFG["diagnostic_pairs"]
    a = simulate(spec, (REACTIVE, PROBE), 0, n)[0]
    return np.vstack(
        [a, *[simulate(control(spec, j), (PROBE,), 0, n)[0] for j in (34, 35, 28)]]
    )


if __name__ == "__main__":
    specs = winners(CFG["diagnostic"])
    with ProcessPoolExecutor(CFG["workers"]) as pool:
        data = np.array(list(pool.map(probe, specs)))
    summarise(
        "ambush-diagnostic",
        data,
        [s[0] for s in specs],
        ("no-probe", "v13", "no-target", "shown", "regular"),
    )
    print((ROOT / "ambush-diagnostic.csv").read_text())
