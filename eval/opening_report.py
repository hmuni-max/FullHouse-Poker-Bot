"""Build a standalone comparison and session-level summaries for V16."""

import csv
from html import escape
from math import ceil, floor

import numpy as np

from cfr.holdem import ROOT
from cfr.opening import CFG
from eval.catch_report import STYLE, panel
from eval.live import EP
from eval.match import report
from eval.shift_summary import matched

PANELS = (
    (
        "confirm",
        "10× & safeguards",
        "Original 10× opponent and four earlier challenges. This is a separate deal stream.",
    ),
    (
        "reserve",
        "Final check",
        "Fresh cards for the three opponents that motivated changes, after accounting for variation in opening sizes.",
    ),
    (
        "review",
        "Second check",
        "New deals for the original attack and four prior challenges after tightening the rule against frequent oversized preflop re-raises.",
    ),
    (
        "attacks",
        "V15b attackers",
        "Winners of the expanded opening search against V15b. The opponents informed development. These deals were withheld.",
    ),
    (
        "direct",
        "V16 attackers",
        "New searches against V16. These opponents use one oversized opening amount and smaller preflop re-raises, so the later refinements do not affect them.",
    ),
    (
        "repeat",
        "Close matches",
        "Three direct attackers with inconclusive V16 results on the first stream. The follow-up doubles the sample on new cards.",
    ),
    (
        "sizes",
        "Opening sizes",
        "The original attacker requests one oversized opening per strategy. Only the size parameter varies. Each row uses identical card seeds.",
    ),
    (
        "ladder",
        "Full ladder",
        "Ten reference opponents. The companion CSV includes blueprint and population solver scores.",
    ),
    (
        "regression",
        "Prior opponents",
        "All 87 earlier adversaries. Intervals are pointwise, with no multiple-testing adjustment.",
    ),
    (
        "sweep",
        "Stack commitment",
        "The fraction of the remaining stack committed on value bets varies across rows.",
    ),
    (
        "controls",
        "Sizing controls",
        "These opponents vary the association between hand strength and bet amount.",
    ),
)


def scores(key: str) -> np.ndarray:
    with np.load(ROOT / f"opening-{key}.npz") as f:
        return f["scores"]


def rows(key: str) -> dict:
    result = {}
    with (ROOT / f"opening-{key}.csv").open() as f:
        for row in csv.DictReader(f):
            result.setdefault(row["opponent"], {})[row["policy"]] = tuple(
                float(row[field]) for field in ("bb100", "low95", "high95")
            )
    return result


def summary() -> dict:
    """Average opponents inside a session and pair the two policies before inference."""
    out = {}
    for key, _, _ in PANELS:
        arr = scores(key)[:, :2]
        out[key] = matched(arr[:1] if key in ("confirm", "review", "reserve") else arr)
    return out


def chart() -> str:
    """Plot absolute win rates and pointwise intervals at the sampled prices."""
    data = rows("sizes")
    names = list(data)
    policies = ("v15b", "v16")
    limits = [v for x in data.values() for policy in policies for v in x[policy]]
    step = 50
    low = min(-step, step * floor(min(limits) / step))
    high = max(step, step * ceil(max(limits) / step))

    def y(v):
        return round(86 + 260 * (high - v) / (high - low), 2)

    def text(x, y, txt, anchor="start", size=14, weight=400, color="#294248"):
        return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(str(txt))}</text>'

    def line(x1, y1, x2, y2, color, width=1):
        return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 415" role="img" aria-labelledby="descr"><title id="descr">Net bb/100 against the same attacker across opening sizes</title><rect width="1080" height="415" fill="white" rx="16"/><g font-family="Segoe UI, Arial, sans-serif">',
        text(22, 32, "Net bb/100 by preflop opening size", size=22, weight=700),
        text(
            22,
            58,
            "Each dot shows the mean over 25,000 pairs. Bars show 95% intervals.",
        ),
        text(872, 35, "●  V15b", size=17, weight=700, color="#a34827"),
        text(975, 35, "●  V16", size=17, weight=700, color="#006c63"),
    ]
    for i in range(low, high + 1, step):
        out.extend(
            (
                line(
                    75,
                    y(i),
                    1058,
                    y(i),
                    "#a3b9bb" if i == 0 else "#dfe8e8",
                    2 if i == 0 else 1,
                ),
                text(64, y(i) + 5, i, "end"),
            )
        )
    for j, name in enumerate(names):
        x = 98 + 930 * j / (len(names) - 1)
        ratio = float(name.split()[0])
        if ratio == 10:
            out.append(
                f'<rect x="{x - 26}" y="73" width="52" height="310" rx="6" fill="#237f78" opacity=".10"/>'
            )
        out.append(
            text(x, 372, f"{ratio:g}×", "middle", 14, 700 if ratio == 10 else 400)
        )
        for policy, offset, color in (("v15b", -6, "#a34827"), ("v16", 6, "#006c63")):
            m, l, h = data[name][policy]
            center = x + offset
            out.extend(
                (
                    line(center, y(l), center, y(h), color, 2),
                    line(center - 4, y(l), center + 4, y(l), color, 2),
                    line(center - 4, y(h), center + 4, y(h), color, 2),
                    f'<circle cx="{center}" cy="{y(m)}" r="4" fill="{color}"><title>{policy} · {ratio:g}× · {m:+.2f} [{l:.2f}, {h:.2f}]</title></circle>',
                )
            )
    out.append(
        text(
            540,
            402,
            "Requested multiple of the matched pot · equally spaced test cases",
            "middle",
        )
    )
    return "".join(out) + "</g></svg>"


def build() -> None:
    data = summary()
    with (ROOT / "opening-summary.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        for key, (a, b) in data.items():
            for policy, vec in (("v15b", a), ("v16", b), ("gain", b - a)):
                writer.writerow((key, policy, len(vec), *report(vec)))
            print(key, report(a), report(b), report(b - a))
    svg = chart()
    (ROOT / "opening-sizes.svg").write_text(svg, encoding="utf8")
    rules = buttons = sections = ""
    for j, (key, label, note) in enumerate(PANELS):
        rules += f"#show-{key}:checked ~ #{key}{{display:block}}"
        checked = "checked" if not j else ""
        buttons += f'<input type="radio" id="show-{key}" name="group" {checked}><label for="show-{key}">{label}</label>'
        sections += panel(key, label, note, prefix="opening", first="v15b", last="v16")
    a, b = data["reserve"]
    gain, lo, hi = report(b - a)
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FullHouse V16 · Opening sizes</title><style>{STYLE}{rules}svg{{width:100%;min-width:850px;display:block}}header{{margin-bottom:12px}}</style>
<main><header><small>FULLHOUSE / HEADS-UP HOLD’EM / V16</small>
<h1>What happens when an opponent opens to 21 bb?</h1>
<p>Against the original 10× attacker, V16 changed the win rate by <strong>{gain:+.2f} bb/100</strong> [95% CI {lo:+.2f}, {hi:+.2f}] on 100,000 post-refinement duplicate pairs in Final check. The size sweep below uses a separate set of deals.</p>
<div class="scroll">{svg}</div></header>{buttons}{sections}
<footer>All scores are net bb/100 from the bot’s perspective. Each duplicate pair plays both seats. Intervals use independent sessions of {EP} pairs. Differences use unrounded results. Search range {CFG["range"][0]}× to {CFG["range"][1]}×. These tests do not bound Nash exploitability.</footer></main></html>"""
    (ROOT / "opening-results.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    build()
