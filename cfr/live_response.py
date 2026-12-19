"""Cross-entropy search over session policies using only realized match profit."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from bots.commitment import CFG
from bots.pressure import CFG as SEARCH_V7
from bots.wide import CFG as SEARCH_V8
from cfr.holdem import ROOT
from eval.live import (
    AMBUSH,
    BALANCED,
    CATCH,
    CONTEXT,
    CONTINUOUS,
    COUNTER,
    CYCLE,
    EP,
    FINAL,
    GUARD,
    HUNTER,
    LEARNED,
    PREDICTIVE,
    PRESSURE,
    PROBE,
    RELATIVE,
    RESILIENT,
    RESPOND,
    SHIFT,
    SWITCH,
    VARIABLE,
    WIDE,
    L,
    S,
    params,
    session,
)
from settings import C

SEARCH_V9 = C["guard"]
SEARCH_V10 = C["catch"]
SEARCH_V11 = C["shift"]
SPECIAL = {
    BALANCED: C["resilience"]["balance"],
    FINAL: C["resilience"],
    RESILIENT: C["resilience"]["response"],
    COUNTER: C["ambush"]["counter"],
    RESPOND: C["ambush"]["response"],
    PROBE: C["cycle"]["response"],
    SHIFT: C["cycle"],
    GUARD: SEARCH_V10,
    CATCH: SEARCH_V11,
}


def fit(job: tuple) -> tuple:
    variant, rep = job[:2]
    ambush = len(job) > 2 and job[2]
    special = {**SPECIAL, variant: C["ambush"]} if ambush else SPECIAL
    if len(job) > 3:
        special = {**special, variant: job[3]}
    args = params()
    config = S if variant != WIDE else {**S, **SEARCH_V9["search"]}
    if variant in special:
        config = special[variant]["search"]
    variable = variant in (
        CONTINUOUS,
        PREDICTIVE,
        PRESSURE,
        WIDE,
        GUARD,
        CATCH,
        SHIFT,
        PROBE,
        RESPOND,
        COUNTER,
        FINAL,
        RESILIENT,
        BALANCED,
        CONTEXT,
        RELATIVE,
    )
    kind = {
        FINAL: AMBUSH,
        RESILIENT: AMBUSH,
        BALANCED: AMBUSH,
        CONTEXT: AMBUSH,
        RELATIVE: AMBUSH,
        COUNTER: AMBUSH,
        RESPOND: AMBUSH,
        PROBE: CYCLE,
        SHIFT: CYCLE,
        CATCH: SWITCH,
        GUARD: HUNTER,
    }.get(variant, VARIABLE if variable else LEARNED)
    if ambush:
        kind = AMBUSH
    seeds = {
        PREDICTIVE: SEARCH_V7,
        PRESSURE: SEARCH_V8,
        WIDE: SEARCH_V9,
        **special,
    }.get(variant, CFG)
    base = seeds["train"] if variable else L["seed" if not variant else "adapt_train"]
    check = (
        seeds["validation"]
        if variable
        else L["challenge" if not variant else "select_new"]
    )
    seed = base + rep * 100000
    validation = check + rep * 100000
    rng = np.random.default_rng(seed)
    extra = CFG["search"]
    lower = np.array(S["low"] + (extra["low"] if variable else []))
    upper = np.array(S["high"] + (extra["high"] if variable else []))
    if variant in special:
        center = np.array(config["initial"][rep])
        lower, upper = np.array(config["low"]), np.array(config["high"])
    elif rep < len(S["initial"]):
        center = np.array(
            S["initial"][rep] + (extra["initial"][rep] if variable else [])
        )
    elif variant == WIDE:
        j = rep - len(S["initial"])
        source, idx = config["starts"][j]
        with np.load(ROOT / f"{source}-agents.npz") as f:
            center = np.r_[f["agents"][idx], config["initial"][j]]
        lower = np.r_[lower, config["low"]]
        upper = np.r_[upper, config["high"]]
    elif variant == PRESSURE and rep == len(S["initial"]):
        center = np.load(ROOT / "pressure-agents.npz")["agents"][1]
    else:
        # Also search around the adversary that exposed the original weakness.
        center = np.load(ROOT / "commit-agents.npz")["agents"][0]
    spread = (upper - lower) * extra["initial_spread"]
    archive = [center]
    trace = []
    for g in range(config["rounds"]):
        population = np.clip(
            rng.normal(center, spread, (config["population"], len(center))),
            lower,
            upper,
        )
        population[0] = center
        scores = np.array(
            [
                -session(kind, variant, seed + g * EP, EP, -1, x, *args)[0].mean() * 100
                for x in population
            ]
        )
        elite = population[scores.argsort()[-config["elite"] :]]
        rate = S["rate"]
        center = (1 - rate) * center + rate * elite.mean(0)
        spread = np.maximum(
            (upper - lower) * S["floor"], (1 - rate) * spread + rate * elite.std(0)
        )
        archive.extend([elite[-1], center])
        trace.append(scores)
    scores = np.array(
        [
            -session(kind, variant, validation, config["validate_pairs"], -1, x, *args)[
                0
            ].mean()
            * 100
            for x in archive
        ]
    )
    print(
        "target",
        variant,
        "rep",
        rep,
        "initial",
        scores[0],
        "winner",
        scores.max(),
        np.round(archive[scores.argmax()], 3),
        flush=True,
    )
    return archive[scores.argmax()], scores, trace, archive


def train(variant: int, ambush: bool = False):
    special = {**SPECIAL, variant: C["ambush"]} if ambush else SPECIAL
    count = len(S["initial"]) + {PREDICTIVE: 1, PRESSURE: 2}.get(variant, 0)
    if variant == WIDE:
        count += len(SEARCH_V9["search"]["starts"])
    workers = SEARCH_V9["search"]["workers"] if variant == WIDE else count
    if variant in special:
        count = len(special[variant]["search"]["initial"])
        workers = special[variant]["workers"]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(fit, [(variant, j, ambush) for j in range(count)]))
    if variant == WIDE:
        # Save rectangular arrays without pickle. A length vector restores each policy.
        lengths = np.array([len(r[0]) for r in results])
        results = [
            (
                np.pad(a, (0, max(lengths) - len(a))),
                v,
                t,
                np.pad(h, ((0, 0), (0, max(lengths) - len(a)))),
            )
            for a, v, t, h in results
        ]
    agents, validation, trace, archive = map(np.array, zip(*results))
    names = {
        CONTINUOUS: "commit-agents.npz",
        PREDICTIVE: "pressure-agents.npz",
        PRESSURE: "wide-agents.npz",
        WIDE: "guard-agents.npz",
        GUARD: "catch-agents.npz",
        CATCH: "shift-agents.npz",
        SHIFT: "cycle-agents.npz",
        PROBE: "cycle-response.npz",
        RESPOND: "ambush-response.npz",
        FINAL: "resilience-agents.npz",
        RESILIENT: "resilience-response.npz",
        BALANCED: "resilience-balance.npz",
        COUNTER: "ambush-counter.npz",
    }
    if ambush:
        names[variant] = "ambush-agents.npz"
    path = ROOT / names.get(variant, f"live-agents-{variant}.npz")
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(
        tmp,
        agents=agents,
        validation=validation,
        trace=trace,
        archive=archive,
        **({"lengths": lengths} if variant == WIDE else {}),
    )
    tmp.replace(path)


if __name__ == "__main__":
    if "--v15b" in sys.argv:
        train(BALANCED)
    elif "--v14c" in sys.argv:
        train(FINAL)
    elif "--v15" in sys.argv:
        train(RESILIENT)
    elif "--counter" in sys.argv:
        train(COUNTER)
    elif "--v14" in sys.argv:
        train(RESPOND)
    elif "--anti-probe" in sys.argv:
        train(PROBE, True)
    elif "--v13" in sys.argv:
        train(PROBE)
    elif "--v12" in sys.argv:
        train(SHIFT)
    elif "--v11" in sys.argv:
        train(CATCH)
    elif "--v10" in sys.argv:
        train(GUARD)
    elif "--v9" in sys.argv:
        train(WIDE)
    elif "--v8" in sys.argv:
        train(PRESSURE)
    elif "--v7" in sys.argv:
        train(PREDICTIVE)
    else:
        train(
            CONTINUOUS
            if "--commitment" in sys.argv
            else int("--challenger" in sys.argv)
        )
