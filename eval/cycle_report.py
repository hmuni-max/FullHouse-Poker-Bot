"""Generate a standalone V13 comparison and a chart of matched win rates."""

import csv
from html import escape
from math import ceil

from cfr.holdem import ROOT
from eval.catch_report import STYLE, panel

PANELS = (
    (
        "attacks",
        "Adversaries",
        "The first six attackers learned to alternate against V12. The next 39 are earlier challenges.",
    ),
    (
        "unseen",
        "V13 attackers",
        "Six separate searches targeted V13 after the defense was frozen. Each winner played both versions on fresh deals.",
    ),
    (
        "followup",
        "Follow-up",
        "A post-hoc test on a reserved deal stream repeats the highest-scoring V13 validation adversary.",
    ),
    (
        "ladder",
        "Full ladder",
        "The ten reference opponents played both bots with matched cards. The CSV includes blueprint and solver results.",
    ),
    (
        "replication",
        "Replication",
        "A second independent deal stream covers all 18 V10, V11 and V12 search winners.",
    ),
    (
        "stress",
        "Timing and bluffs",
        "Each row changes the cycle length and residual bluff probability for eligible weak raises in value mode. The underlying player won the V12 validation search.",
    ),
    (
        "control",
        "Early bluff control",
        "The single-switch opponents play without their early targeted bluffs. Later betting rules and cards match the main test.",
    ),
    (
        "sweep",
        "Stack size",
        "The percentage denotes the share of the effective stack committed by a value bet.",
    ),
    (
        "controls",
        "Sizing controls",
        "These opponents change the relationship between strength and bet size while retaining the same random action frequencies.",
    ),
)

GROUPS = (
    ("cycles", "Repeated switches"),
    ("value", "Value periods"),
    ("bluff", "Bluff periods"),
    ("single-switch", "Single switch"),
    ("persistent", "Persistent pressure"),
    ("unseen", "V13 attackers"),
)


def summary() -> dict:
    with (ROOT / "cycle-summary.csv").open() as f:
        return {
            (r["group"], r["policy"]): tuple(
                float(r[key]) for key in ("bb100", "low95", "high95")
            )
            for r in csv.DictReader(f)
        }


def chart(values: dict) -> str:
    """Plot paired changes on a shared axis. The first three rows overlap."""
    gains = [values[key, "gain"] for key, _ in GROUPS]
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
        '<title id="chart-title">Change in profit from V12 to V13</title><desc id="chart-note">Dots show the paired change and bars show 95% confidence intervals. The two phase rows split the repeated-switch opponents.</desc>',
        '<rect width="980" height="392" fill="#f7faf9" rx="12"/><g font-family="Segoe UI,Arial,sans-serif">',
        label(22, 36, "How much did V13 gain?", 24, 700),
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
    for i, ((_, name), (g, lo, hi)) in enumerate(zip(GROUPS, gains, strict=True)):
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
            "The two indented rows split the same six opponents by phase. Positive values favor V13.",
            14,
            400,
            "#526e75",
        )
    )
    return "".join(pieces) + "</g></svg>"


def dashboard(svg: str) -> str:
    rules = "".join(f"#show-{k}:checked ~ #{k}{{display:block}}" for k, _, _ in PANELS)
    buttons = "".join(
        f'<input type="radio" name="panel" id="show-{k}" {"checked" if i == 0 else ""}><label for="show-{k}">{title}</label>'
        for i, (k, title, _) in enumerate(PANELS)
    )
    sections = []
    for key, title, note in PANELS:
        page = panel(key, title, note, prefix="cycle", first="v12", last="v13")
        if key == "followup":
            page = page.replace("100,000 duplicate pairs", "200,000 duplicate pairs")
        sections.append(page)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>FullHouse · V13 evaluation</title><style>{STYLE}{rules}svg{{min-width:750px;width:100%;display:block}}header{{margin-bottom:10px}}</style>
    <main><header><small>FULLHOUSE / HEADS-UP HOLD’EM / V13</small>
    <h1>Can the bot handle repeated switches?</h1>
    <p>The new adversaries repeatedly change how often they bluff. The chart compares the two bots on identical deals. Below, choose a test to see net big blinds won per 100 hands.</p>
    <div class="scroll">{svg}</div></header>{buttons}{"".join(sections)}
    <footer>Each pair uses the same cards in both positions. The estimates use independent sessions of 500 pairs. Confidence intervals are pointwise and exclude training uncertainty. These opponents test specific weaknesses and cannot establish equilibrium play.</footer></main></html>"""


if __name__ == "__main__":
    svg = chart(summary())
    (ROOT / "cycle-summary.svg").write_text(svg, encoding="utf8")
    (ROOT / "cycle-results.html").write_text(dashboard(svg), encoding="utf8")
