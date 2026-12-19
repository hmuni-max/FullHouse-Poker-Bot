"""Independent follow-up for the largest V9 pilot shifts and V14b regression."""

from eval.ambush_dev import evaluate
from eval.ambush_main import panels
from eval.counter14 import opponents
from eval.final14 import LABELS, F
from eval.live import FINAL, PROBE
from eval.live_ladder import N


def specs() -> list:
    """Use a reserved deal stream and the original archived attack parameters."""
    bank = panels()["attacks"][0] + opponents("unseen")
    wanted = F["repeat_opponents"]
    by_name = {name: (name, k, F["repeat"], t) for name, k, _, t in bank}
    return [by_name[name] for name in wanted]


if __name__ == "__main__":
    evaluate(
        specs(),
        (PROBE, FINAL),
        N,
        "final-repeat",
        LABELS[:2],
        workers=F["repeat_workers"],
    )
