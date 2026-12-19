"""Build a standalone, offline results viewer from paired evaluation CSVs."""

import csv
from html import escape

from cfr.holdem import ROOT

PANELS = (
    (
        "attacks",
        "Adversaries",
        "The first six rows show opponents trained against V10. The remaining 27 are historical opponents.",
    ),
    (
        "ladder",
        "Full ladder",
        "The ten standard opponents played both bots with identical deals. The ladder CSV includes the blueprint and solver.",
    ),
    (
        "replication",
        "Replication",
        "A separate set of deals for the six new attackers and five historical challenges.",
    ),
    (
        "stress",
        "Bluff frequency",
        "Multipliers scale bluff settings and fold feedback for the strongest validation attacker. Value settings stay fixed.",
    ),
    (
        "sweep",
        "Stack sizes",
        "The percentage indicates the fraction of the remaining stack committed by a value bet.",
    ),
    (
        "controls",
        "Sizing controls",
        "The same random action frequencies with different relationships between hand strength and bet size.",
    ),
    (
        "ablation",
        "V9 comparison",
        "These results isolate the effect of adding V10’s overbet defense on the same six adversaries.",
    ),
)

STYLE = """
body{background:#eef3f2;color:#15353e;margin:auto;max-width:1100px;padding:36px 18px;font:16px/1.45 system-ui,sans-serif}
h1{font-size:clamp(28px,4vw,42px);letter-spacing:-.04em;margin:0}h2{font-size:20px;margin:0}
header{padding:16px 0;border-top:5px solid #087565}
small{color:#146c60;font-weight:bold;letter-spacing:.1em}p,footer{color:#47616a;max-width:920px}
input{position:absolute;opacity:0}label{display:inline-block;padding:9px 12px;margin:0 6px 9px 0;border:1px solid #b3c8c9;background:white;border-radius:7px;font-size:14px;cursor:pointer}
input:focus-visible+label{outline:3px solid #118575}input:checked+label{color:white;background:#15353e}
section{display:none;padding:20px;margin-top:10px;border:1px solid #dae5e4;border-radius:12px;background:white}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
td,th{text-align:right;white-space:nowrap;padding:11px 9px;border-bottom:1px solid #e0e8e7}td:first-child,th:first-child{text-align:left}
th{color:#50656b;font-size:13px}tr:hover{background:#f6faf9}footer{margin:14px 0;font-size:14px}
.up{color:#04735e}.down{color:#a63726}.flat{color:#52676f}.plot{width:28%;min-width:174px}
.line{height:16px;position:relative;background:linear-gradient(#e4edeb,#e4edeb) center/100% 1px no-repeat}
.line:before{content:"";position:absolute;left:50%;height:100%;border-left:1px dashed #819699}
.line b,.line i{position:absolute;top:50%;transform:translateY(-50%);background:currentColor;height:3px}
.line i{width:9px;height:9px;margin-left:-4.5px;border-radius:50%}
@media(max-width:700px){body{padding:14px 10px}section{padding:12px}td,th{padding:9px 5px}.plot{display:none}}
@media print{section{display:block;break-before:page}label{display:none}}
"""


def panel(
    key: str,
    title: str,
    note: str,
    *,
    prefix="catch",
    first=None,
    last=None,
    phase=None,
) -> str:
    """Plot paired differences and the corresponding 95% intervals around zero."""
    data = {}
    with (ROOT / f"{prefix}-{key}.csv").open() as stream:
        for row in csv.DictReader(stream):
            if phase and row["phase"] != phase:
                continue
            data.setdefault(row["opponent"], {})[row["policy"]] = tuple(
                float(row[k]) for k in ("bb100", "low95", "high95")
            )
    if first is None:
        first, last = ("v9", "v10") if key == "ablation" else ("v10", "v11")
    bound = max(1, round(max(abs(v) for r in data.values() for v in r["gain"]) + 0.5))
    factor = 48 / bound
    pairs = (
        "25,000"
        if key in ("sweep", "stress", "controls", "large", "sizes")
        else "100,000"
    )
    if (prefix, key) in (("opening", "repeat"), ("mix", "holdout")):
        pairs = "200,000"
    coverage = (
        f"{pairs} duplicate pairs per opponent and policy."
        if not phase
        else "Late phase only, across 200 sessions per opponent and policy."
    )
    lines = [
        f'<section id="{key}"><h2>{title}</h2><p>{note}</p><div class="scroll"><table><thead><tr><th>Opponent</th><th>{first.upper()}</th><th>{last.upper()}</th><th>Change</th><th class="plot">Paired change around zero</th><th>95% CI for change</th></tr></thead><tbody>'
    ]
    for name, r in data.items():
        d, lo, hi = r["gain"]
        color = "up" if lo > 0 else "down" if hi < 0 else "flat"
        lines.append(
            f'<tr><td>{escape(name)}</td><td>{r[first][0]:+.2f}</td><td><strong>{r[last][0]:+.2f}</strong></td><td class="{color}">{d:+.2f}</td>'
            f'<td class="plot"><div class="line {color}"><b style="left:{50 + lo * factor:.3f}%;width:{(hi - lo) * factor:.3f}%"></b><i style="left:{50 + d * factor:.3f}%"></i></div></td><td>[{lo:.2f}, {hi:.2f}]</td></tr>'
        )
    lines.append(
        f"</tbody></table></div><footer>{coverage} The chart runs from −{bound} to +{bound} bb/100. Intervals are green above zero, red below zero and gray when they include zero. Changes use unrounded scores.</footer></section>"
    )
    return "".join(lines)


def build(
    panels=PANELS,
    version="V11",
    headline="Can V11 catch more bluffs?",
    target="V10",
    options=None,
) -> str:
    """Use native radio buttons so the file works offline without scripts."""
    rules = "".join(
        f"#show-{key}:checked ~ #{key}{{display:block}}" for key, _, _ in panels
    )
    controls = "".join(
        f'<input type="radio" name="panel" id="show-{key}" {"checked" if i == 0 else ""}><label for="show-{key}">{title}</label>'
        for i, (key, title, _) in enumerate(panels)
    )
    sections = "".join(
        panel(*args, **(options or {}).get(args[0], {})) for args in panels
    )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>FullHouse · {version} evaluation</title><style>{STYLE}{rules}</style><main><header><small>FULLHOUSE / HEADS-UP HOLD’EM</small>
    <h1>{headline}</h1><p>Compare bot versions on identical deals. Positive scores favor the bot. All rates are net big blinds per 100 hands.</p></header>{controls}{sections}
    <footer>Each pair uses the same cards with seats reversed. Confidence intervals measure variation across independent sessions of 500 pairs. Attackers trained against {target}. These matches cannot establish {version}’s exact exploitability.</footer></main></html>"""


if __name__ == "__main__":
    (ROOT / "catch-results.html").write_text(build(), encoding="utf-8")
