"""Recheck the selected candidate on a second development stream."""

from eval.catch import FULL, LABELS
from eval.catch_probe import CFG, evaluate, winners

if __name__ == "__main__":
    evaluate(winners(CFG["check"]), FULL, CFG["check_pairs"], "catch-check", LABELS[:2])
