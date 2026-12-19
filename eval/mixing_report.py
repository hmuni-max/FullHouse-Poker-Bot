"""Build a standalone comparison and session-level summaries for V17."""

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
        "Target",
        "The seven matched opponents include the original weak matchup and prior safeguards.",
    ),
    (
        "attacks",
        "V16 attackers",
        "Eight winners that vary oversized openings within a match. Training and selection use separate cards.",
    ),
    (
        "replication",
        "Repeat",
        "A second independent stream for wide-v16-1 and all eight V16 attackers.",
    ),
    (
        "direct",
        "V17 attackers",
        "Eight more searches against the frozen candidate. These opponents share the training family.",
    ),
    (
        "ladder",
        "Full ladder",
        "Ten ladder opponents. The CSV includes the blueprint and population solver.",
    ),
    (
        "prior",
        "Earlier searches",
        "All 16 winners from the previous opening-size searches.",
    ),
    (
        "holdout",
        "Regression check",
        "A new stream for wide-v16-2 after a negative change in the earlier search panel. The policies remained frozen.",
    ),
    (
        "history",
        "Historical bank",
        "All 87 older opponents. Intervals have no adjustment for multiple comparisons.",
    ),
    (
        "sizes",
        "Opening sizes",
        "The same reference attacker at 16 requested sizes, each using identical card seeds.",
    ),
    (
        "sweep",
        "Commitment sweep",
        "Only the fraction of stack committed on value hands varies.",
    ),
    (
        "controls",
        "Sizing controls",
        "Opponents vary the association between bet size and hand strength.",
    ),
)


def scores(key: str) -> np.ndarray:
    with np.load(ROOT / f"mix-{key}.npz") as f:
        return f["scores"]


def rows(key: str) -> dict:
    result = {}
    with (ROOT / f"mix-{key}.csv").open() as f:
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
        out[key] = matched(arr[:1] if key in ("confirm", "replication") else arr)
    out["repeated_attackers"] = matched(scores("replication")[1:, :2])
    # A matched equal-weight aggregate for all earlier opponents. The
    # two panels use independent streams but equal session counts.
    out["previous"] = matched(
        np.concatenate([scores("prior")[:, :2], scores("history")[:, :2]])
    )
    return out


def chart() -> str:
    """Plot absolute win rates and pointwise intervals at the sampled prices."""
    data = rows("sizes")
    names = list(data)
    policies = ("v16", "v17")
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
        text(872, 35, "●  V16", size=17, weight=700, color="#a34827"),
        text(975, 35, "●  V17", size=17, weight=700, color="#006c63"),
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
        for policy, offset, color in (("v16", -6, "#a34827"), ("v17", 6, "#006c63")):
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
    with (ROOT / "mix-summary.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        for key, (a, b) in data.items():
            for policy, vec in (("v16", a), ("v17", b), ("gain", b - a)):
                writer.writerow((key, policy, len(vec), *report(vec)))
            print(key, report(a), report(b), report(b - a))
    svg = chart()
    (ROOT / "mix-sizes.svg").write_text(svg, encoding="utf8")
    rules = buttons = sections = ""
    for j, (key, label, note) in enumerate(PANELS):
        rules += f"#show-{key}:checked ~ #{key}{{display:block}}"
        checked = "checked" if not j else ""
        buttons += f'<input type="radio" id="show-{key}" name="group" {checked}><label for="show-{key}">{label}</label>'
        sections += panel(key, label, note, prefix="mix", first="v16", last="v17")
    a, b = data["confirm"]
    gain, lo, hi = report(b - a)
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FullHouse V17 · Opening sizes</title><style>{STYLE}{rules}svg{{width:100%;min-width:850px;display:block}}header{{margin-bottom:12px}}</style>
<main><header><small>FULLHOUSE / HEADS-UP HOLD’EM / V17</small>
<h1>Can V17 handle changing opening sizes?</h1>
<p>Against wide-v16-1, V17 changed the win rate by <strong>{gain:+.2f} bb/100</strong> [95% CI {lo:+.2f}, {hi:+.2f}] on 100,000 fresh duplicate pairs. The plot below checks that the prior defense against large openings still holds.</p>
<div class="scroll">{svg}</div></header>{buttons}{sections}
<footer>All scores are net bb/100 from the bot’s perspective. Each duplicate pair plays both seats. Intervals use independent sessions of {EP} pairs. Differences use unrounded results. Search range {CFG["range"][0]}× to {CFG["range"][1]}×. These tests do not bound Nash exploitability.</footer></main></html>"""
    (ROOT / "mix-results.html").write_text(html, encoding="utf8")


if __name__ == "__main__":
    build()
