"""Generate a standalone V14 comparison and a chart of matched win rates."""

import csv
from html import escape
from math import ceil

from cfr.holdem import ROOT
from eval.catch_report import STYLE, panel

PANELS = (
    (
        "attacks",
        "Adversaries",
        "The first six challengers targeted V13’s small bets. The next 51 are earlier adversaries, including six trained to switch repeatedly against V13.",
    ),
    (
        "unseen",
        "V14 attackers",
        "Six new searches targeted V14 after its policy was frozen. Each winner played both bots on fresh deals.",
    ),
    (
        "followup",
        "Follow-up",
        "The attacker with the highest V14 validation profit played both bots on a reserved stream of 200,000 pairs.",
    ),
    (
        "ladder",
        "Full ladder",
        "Ten baseline and adaptive opponents played both bots. The CSV includes the blueprint and solver comparisons.",
    ),
    (
        "replication",
        "Replication",
        "On independent deals, the first six attackers target small bets and the second six use the previous switching strategy.",
    ),
    (
        "shown",
        "All showdowns",
        "The same opponents always show their cards at showdown, even when allowed to muck. Folded hands stay private.",
    ),
    (
        "untargeted",
        "Targeting off",
        "The attackers keep their switching and concealment rules, but play their ordinary strategy against small bets.",
    ),
    (
        "stress",
        "Timing and size",
        "The strongest V13 validation attacker uses new combinations of raise size and timing variability.",
    ),
    (
        "sweep",
        "Stack size",
        "These percentages give the share of the effective stack committed by a value bet.",
    ),
    (
        "controls",
        "Sizing controls",
        "These controls vary the relationship between strength and bet size.",
    ),
)

FINAL_PANELS = (
    (
        "repeat",
        "Regression checks",
        "New deals for the three V9 opponents with the largest V14b shifts and the biggest regression among V14b’s attackers. The matchups were chosen after reviewing prior results.",
    ),
    (
        "fresh",
        "Fresh ladder",
        "An independent repeat for all ten opponents after adding the last safeguard. Each opponent received a separate deal stream.",
    ),
    (
        "confirmation",
        "Fresh confirmation",
        "The first six attackers targeted V13. The next six targeted the first V14 prototype. Both groups now play the revised bot on a reserved deal stream.",
    ),
    (
        "unseen",
        "V14b attackers",
        "Six additional opponents trained on V14b before the last safeguard. Scores compare V13 and V14c on separate evaluation deals.",
    ),
    (
        "ladder",
        "All policies",
        "The original ladder uses matched deals for all policies. Blueprint, solver and prototype results are in the CSV.",
    ),
    (
        "attacks",
        "Adversaries",
        "The first six attackers target small bets. The other 51 come from earlier rounds. These deals were also used for the prototype comparison.",
    ),
    (
        "sweep",
        "Stack size",
        "The percentage is the share of the effective stack committed by a value bet.",
    ),
    (
        "controls",
        "Sizing controls",
        "The relationship between bet size and hand strength varies across these opponents.",
    ),
)

GROUPS = (
    ("targeted", "Probe attackers"),
    ("value", "Value periods"),
    ("bluff", "Bluff periods"),
    ("replication", "Independent repeat"),
    ("previous", "Prior attackers"),
    ("unseen", "V14 attackers"),
)


def summary() -> dict:
    with (ROOT / "ambush-summary.csv").open() as f:
        return {
            (r["group"], r["policy"]): tuple(
                float(r[key]) for key in ("bb100", "low95", "high95")
            )
            for r in csv.DictReader(f)
        }


def chart(values: dict, final: bool = False) -> str:
    """Plot paired changes on a shared axis. The first three rows overlap."""
    headings = GROUPS[:-1] + (("unseen", "V14b attackers"),) if final else GROUPS
    gains = [values[key, "gain"] for key, _ in headings]
    low = 10 * min(-1, int(min(r[1] for r in gains) // 10))
    high = 10 * max(1, ceil(max(r[2] for r in gains) / 10))

    def x(v):
        return 215 + (v - low) * 466 / (high - low)

    def label(a, b, s, size=15, weight=500, fill="#163843", anchor="start"):
        return f'<text x="{a}" y="{b}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'

    def line(a, b, c, d, color, width=1):
        return f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{color}" stroke-width="{width}"/>'

    pieces = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 392" role="img" aria-labelledby="chart-title chart-note">',
        '<title id="chart-title">Change in profit from V13 to V14</title><desc id="chart-note">Dots show the paired change and bars show 95% confidence intervals. The two phase rows split the probe attackers.</desc>',
        '<rect width="980" height="392" fill="#f7faf9" rx="12"/><g font-family="Segoe UI,Arial,sans-serif">',
        label(22, 36, "How much did V14 gain?", 24, 700),
        label(
            22, 63, "Paired change in bb/100 across 200 sessions per opponent", 16, 400
        ),
        label(711, 63, "Gain and 95% interval", 15, 600),
    ]
    for val in range(low, high + 1, 10):
        pieces.extend(
            [
                line(
                    x(val),
                    83,
                    x(val),
                    330,
                    "#71888e" if not val else "#d9e5e6",
                    2 if not val else 1,
                ),
                label(
                    x(val),
                    350,
                    str(val).replace("-", "−"),
                    14,
                    400,
                    "#526e75",
                    "middle",
                ),
            ]
        )
    for i, ((_, name), (g, lo, hi)) in enumerate(zip(headings, gains, strict=True)):
        y = 103 + i * 41
        color = "#007562" if lo > 0 else "#ae4125" if hi < 0 else "#516779"
        pieces.extend(
            [
                label(
                    22 if i not in (1, 2) else 40,
                    y + 5,
                    name,
                    16,
                    600 if i not in (1, 2) else 400,
                ),
                line(x(lo), y, x(hi), y, color, 4),
                line(x(lo), y - 6, x(lo), y + 6, color, 2),
                line(x(hi), y - 6, x(hi), y + 6, color, 2),
                f'<circle cx="{x(g)}" cy="{y}" r="6" fill="{color}" stroke="white" stroke-width="1.5"/>',
                label(
                    711,
                    y + 5,
                    f"{g:+.2f}   [{lo:.2f}, {hi:.2f}]".replace("-", "−"),
                    17,
                    600,
                    color,
                ),
            ]
        )
    pieces.append(
        label(
            22,
            378,
            "The indented rows split the first six opponents by phase. Positive values favor V14.",
            14,
            400,
            "#526e75",
        )
    )
    svg = "".join(pieces) + "</g></svg>"
    if final:
        svg = (
            svg.replace("V14 ", "V14c ")
            .replace("V14?", "V14c?")
            .replace("V14.", "V14c.")
            .replace("V14<", "V14c<")
        )
    return svg


def dashboard(svg: str, final: bool = False) -> str:
    panels = FINAL_PANELS[1:] + FINAL_PANELS[:1] if final else PANELS
    rules = "".join(f"#show-{k}:checked ~ #{k}{{display:block}}" for k, _, _ in panels)
    buttons = "".join(
        f'<input type="radio" name="panel" id="show-{k}" {"checked" if i == 0 else ""}><label for="show-{k}">{title}</label>'
        for i, (k, title, _) in enumerate(panels)
    )
    sections = []
    for key, title, note in panels:
        page = panel(
            key,
            title,
            note,
            prefix="ambush-final" if final else "ambush",
            first="v13",
            last="v14c" if final else "v14",
        )
        if key == "followup":
            page = page.replace("100,000 duplicate pairs", "200,000 duplicate pairs")
        sections.append(page)
    version = "V14c" if final else "V14 prototype"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>FullHouse · {version} evaluation</title><style>{STYLE}{rules}svg{{min-width:750px;width:100%;display:block}}header{{margin-bottom:10px}}</style>
    <main><header><small>FULLHOUSE / HEADS-UP HOLD’EM / {version}</small>
    <h1>What happens when opponents attack small bets?</h1>
    <p>The new opponents target small bets, change tactics at irregular intervals and hide losing cards when allowed. The chart compares the two bots on identical deals. Below, choose a test to see net big blinds won per 100 hands.</p>
    <div class="scroll">{svg}</div></header>{buttons}{"".join(sections)}
    <footer>Each pair uses the same cards in both positions. The estimates use independent sessions of 500 pairs. Confidence intervals are pointwise and exclude training uncertainty. These opponents test specific weaknesses and cannot establish equilibrium play.</footer></main></html>"""


if __name__ == "__main__":
    svg = chart(summary())
    (ROOT / "ambush-summary.svg").write_text(svg, encoding="utf8")
    (ROOT / "ambush-results.html").write_text(dashboard(svg), encoding="utf8")
