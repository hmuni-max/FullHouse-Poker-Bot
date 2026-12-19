"""Independent candidate check before the main evaluation."""

from eval.catch_probe import evaluate
from eval.shift import FULL, LABELS
from eval.shift_probe import CFG, winners

if __name__ == "__main__":
    evaluate(winners(CFG["check"]), FULL, CFG["check_pairs"], "shift-check", LABELS[:2])
