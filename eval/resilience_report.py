"""Session-level effects for the V15b comparison and a self-contained HTML report."""

import csv
from html import escape
from math import ceil, floor

import numpy as np

from eval.catch_report import STYLE, panel
from eval.match import report
from eval.resilience import CFG, ROOT, bank
from eval.resilience_diag import focus
from eval.shift_summary import matched

PANELS = (
    (
        "review",
        "Fresh check",
        "New cards after tightening the response to large opening bets. These opponents helped shape the policy.",
    ),
    (
        "confirm",
        "Recovery",
        "Fresh comparison against the original counter-response-4 opponent. The CSV also includes V13, the policy that first outperformed V14c in this matchup.",
    ),
    (
        "direct",
        "V15b attackers",
        "Six opponents trained against V15b on separate cards. Their preflop opening sizes stay below the revised risk threshold.",
    ),
    (
        "attacks",
        "Attack bank",
        "The first six responses trained directly against V14c. The next 69 opponents were carried forward, including counter-response-4.",
    ),
    (
        "replication",
        "Replication",
        "All six attackers plus counter-response-4, with a new deal stream and independent opponent histories.",
    ),
    (
        "unseen",
        "First revision",
        "These six opponents trained against the V15 prototype. Their results informed the selective response in V15b.",
    ),
    (
        "ladder",
        "Full ladder",
        "All ten reference opponents. The CSV also covers the history blueprint and population solver.",
    ),
    (
        "stress",
        "Opening sizes",
        "The strongest V14c validation attacker uses a range of preflop opening sizes. The size shown is the requested multiple of the matched pot before chip rounding.",
    ),
    (
        "large",
        "Large openings",
        "The highest-scoring V14c validation attacker opens beyond its training range. The size is the requested multiple of the matched pot.",
    ),
    (
        "sweep",
        "Stack commitment",
        "Value bets commit the indicated fraction of the effective remaining stack.",
    ),
    (
        "controls",
        "Sizing controls",
        "These controls vary how strongly bet sizes predict hand strength.",
    ),
)
GROUPS = (
    ("focus", "Counter-response-4"),
    ("confirmed", "Independent repeat"),
    ("attack", "V14c attackers"),
    ("repeated", "Independent repeat"),
    ("earlier", "Other prior attackers"),
    ("direct", "V15b attackers"),
)


def load(key: str) -> np.ndarray:
    with np.load(ROOT / f"resilience-final-{key}.npz") as f:
        return f["scores"]


def groups() -> dict:
    """Respect matched deals across policies and across opponents."""
    primary = load("attacks")[:, :2]
    repeat = load("replication")[:, :2]
    n = len(CFG["search"]["initial"])
    idx = [s[0] for s in bank("attacks")].index(focus(0)[0])
    others = np.delete(primary, idx, axis=0)[n:]
    return {
        "focus": matched(primary[idx : idx + 1]),
        "second": matched(repeat[n:]),
        "confirmed": matched(load("confirm")[:, :2]),
        "attack": matched(primary[:n]),
        "repeated": matched(repeat[:n]),
        "earlier": matched(others),
        "bank": matched(primary[n:]),
        "unseen": matched(load("unseen")[:, :2]),
        "ladder": matched(load("ladder")[:, :2]),
        "stress": matched(load("stress")[:, :2]),
        "sweep": matched(load("sweep")[:, :2]),
        "controls": matched(load("controls")[:, :2]),
        "direct": matched(load("direct")),
    }


def chart(values: dict) -> str:
    """Draw the difference and its pointwise 95% interval on a shared scale."""
    gains = [report(values[key][1] - values[key][0]) for key, _ in GROUPS]
    tick = 20
    lo = tick * min(-1, floor(min(l for _, l, _ in gains) / tick))
    hi = tick * max(1, ceil(max(h for _, _, h in gains) / tick))

    def x(v):
        return 224 + 492 * (v - lo) / (hi - lo)

    def line(a, b, c, d, col, w):
        return f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{col}" stroke-width="{w}"/>'

    def label(a, b, value, size=16, color="#173841", weight=500, anchor="start"):
        return f'<text x="{a}" y="{b}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>'

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 376" role="img" aria-labelledby="plot-title"><title id="plot-title">V15b minus V14c profit in bb per 100 hands, with 95% intervals</title><rect width="1000" height="376" rx="12" fill="#f5f9f8"/><g font-family="Segoe UI, Arial, sans-serif">',
        label(22, 38, "Change in net bb/100", 23, weight=700),
        label(
            22,
            65,
            "Positive values favor V15b. Each row uses 200 matched sessions.",
            15,
        ),
        label(746, 65, "Change and 95% interval", 15, weight=600),
    ]
    for v in range(lo, hi + 1, tick):
        parts.extend(
            [
                line(
                    x(v),
                    84,
                    x(v),
                    329,
                    "#789597" if v == 0 else "#d6e4e1",
                    2 if v == 0 else 1,
                ),
                label(x(v), 351, str(v), 14, anchor="middle"),
            ]
        )
    for i, ((_, name), (m, l, h)) in enumerate(zip(GROUPS, gains, strict=True)):
        y = 104 + 41 * i
        color = "#00705c" if l > 0 else "#a13a20" if h < 0 else "#506980"
        parts.extend(
            [
                label(
                    40 if i in (1, 3) else 22,
                    y + 5,
                    name,
                    weight=400 if i in (1, 3) else 600,
                ),
                line(x(l), y, x(h), y, color, 4),
                line(x(l), y - 7, x(l), y + 7, color, 2),
                line(x(h), y - 7, x(h), y + 7, color, 2),
                f'<circle cx="{x(m)}" cy="{y}" r="6" fill="{color}" stroke="white" stroke-width="1.5"/>',
                label(746, y + 5, f"{m:+.2f}  [{l:.2f}, {h:.2f}]", 17, color, 600),
            ]
        )
    return "".join(parts) + "</g></svg>"


def dashboard(svg: str) -> str:
    rules = "".join(f"#show-{k}:checked ~ #{k}{{display:block}}" for k, _, _ in PANELS)
    buttons = "".join(
        f'<input type="radio" name="panel" id="show-{k}" {"checked" if i == 0 else ""}><label for="show-{k}">{title}</label>'
        for i, (k, title, _) in enumerate(PANELS)
    )
    tables = "".join(
        panel(key, title, note, prefix="resilience-final", first="v14c", last="v15b")
        for key, title, note in PANELS
    )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>FullHouse V15b evaluation</title><style>{STYLE}{rules}svg{{min-width:780px;width:100%;display:block}}header{{margin-bottom:10px}}</style>
    <main><header><small>FULLHOUSE / HEADS-UP HOLD’EM / V15b</small>
    <h1>How did V15b respond to pressure?</h1>
    <p>Each comparison uses identical shuffled cards for V14c and V15b. The adversaries can manipulate preflop sizing, trap larger bets and vary their postflop raises.</p>
    <div class="scroll">{svg}</div></header>{buttons}{tables}
    <footer>Each duplicate pair plays both seats. Confidence intervals use sessions of 500 pairs and exclude training uncertainty. The adversaries test specific strategies and cannot establish equilibrium play.</footer></main></html>"""


def build():
    data = groups()
    with (ROOT / "resilience-final-summary.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("group", "policy", "sessions", "bb100", "low95", "high95"))
        for key, (x, y) in data.items():
            for label, v in (("v14c", x), ("v15b", y), ("gain", y - x)):
                writer.writerow((key, label, len(v), *report(v)))
            print(key, report(x), report(y), report(y - x))
    svg = chart(data)
    (ROOT / "resilience-final-summary.svg").write_text(svg, encoding="utf8")
    (ROOT / "resilience-final-results.html").write_text(dashboard(svg), encoding="utf8")


if __name__ == "__main__":
    build()
