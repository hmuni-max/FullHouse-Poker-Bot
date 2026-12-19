"""Build the V12 dashboard, including phase-specific and matched controls."""

from cfr.holdem import ROOT
from eval.catch_report import build

PANELS = (
    (
        "attacks",
        "Adversaries",
        "The first six policies trained on V11. The other 33 are earlier adversaries. Each row covers the entire session.",
    ),
    (
        "history",
        "After the switch",
        "Only hands after the six opponents stopped their targeted bluffs count here. Early play still informs both bots. A positive change can leave the bot losing in this phase.",
    ),
    (
        "control",
        "Without early bluffs",
        "Full sessions against the six switchers on the same deals, with their early overbet bluffs disabled. The late policy stays fixed.",
    ),
    (
        "ladder",
        "Full ladder",
        "Ten opponents played both bots on matched deals. The ladder CSV also reports blueprint and solver results.",
    ),
    (
        "replication",
        "Replication",
        "A second deal stream for the six new attackers and six V10 challengers. A separate 500,000-pair follow-up against v10-response-1 estimated a change of −0.20 bb/100 with a 95% interval of −0.42 to +0.02.",
    ),
    (
        "stress",
        "Switch timing",
        "The percentage gives the share of the session before the strongest validation attacker changes strategy. At 0% it starts in value mode. At 100% it never switches.",
    ),
    (
        "sweep",
        "Stack sizes",
        "The percentage gives the share of the remaining stack committed by a value bet.",
    ),
    (
        "controls",
        "Sizing controls",
        "Random action frequencies remain fixed as the relationship between hand strength and bet size changes.",
    ),
)


def dashboard() -> str:
    options = {
        key: {"prefix": "shift", "first": "v11", "last": "v12"} for key, _, _ in PANELS
    }
    options["history"]["phase"] = "late"
    return build(
        PANELS, "V12", "What happens when a bluffer switches to value?", "V11", options
    )


if __name__ == "__main__":
    (ROOT / "shift-results.html").write_text(dashboard(), encoding="utf-8")
