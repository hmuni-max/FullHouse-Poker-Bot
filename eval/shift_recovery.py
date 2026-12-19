"""Estimate the remaining cost of bluff history at fixed lags since the switch."""

import csv
import itertools
from math import ceil, floor

import numpy as np

from cfr.holdem import ROOT
from eval.live import EP
from eval.match import report
from eval.shift_probe import CFG, winners


def recovery(
    real: np.ndarray, control: np.ndarray, boundaries: list[int], edges: list[int]
) -> list[tuple]:
    """Clip to shared follow-up so all attackers enter every time bin."""
    if control.shape != real.shape or len(real) != len(boundaries):
        raise ValueError("one matched control required for each attacker")
    horizon = EP - max(boundaries)
    if not horizon > 0 or min(boundaries) < 0:
        raise ValueError("switch must be in the session")
    diff = (real - control).reshape(len(real), 2, -1, EP)
    spans = np.stack(
        [x[:, :, k : k + horizon] for x, k in zip(diff, boundaries, strict=True)]
    )
    cuts = sorted({0, horizon, *[i for i in edges if 0 < i < horizon]})
    rows = []
    for start, stop in itertools.pairwise(cuts):
        a, b = spans[:, :, :, start:stop].mean(axis=(0, 3))
        for label, y in (("v11", a), ("v12", b), ("gain", b - a)):
            rows.append((start + 1, stop, label, len(y), *report(y)))
    return rows


def chart(rows: list[tuple]) -> str:
    """Draw equal-width bins, with uncertainty from matched session differences."""
    values = [r for r in rows if r[2] != "gain"]
    step = 20
    low = min(-step, step * floor(min(r[-2] for r in values) / step))
    high = max(step, step * ceil(max(r[-1] for r in values) / step))
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 480" role="img" aria-labelledby="t d">',
        '<title id="t">Effect of earlier bluffs after the switch</title>',
        '<desc id="d">For six attackers, compare returns after the switch with a control that omitted early bluffs. Negative values indicate a lingering cost. Dots show means and whiskers show 95% intervals.</desc>',
        '<rect width="960" height="480" fill="#f6f9fa" rx="14"/><g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def text(x, y, s, size=15, weight=400, color="#274654", anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>'
        )

    def line(x, y, u, v, c, w):
        out.append(f'<path d="M{x},{y} L{u},{v}" stroke="{c}" stroke-width="{w}"/>')

    def pos(v):
        return 108 + (high - v) * 266 / (high - low)

    text(30, 38, "How long do the early bluffs cost the bot?", 26, 700)
    text(
        30,
        68,
        "Change in bb/100 versus the same late policy without early bluffs  ·  95% intervals",
    )
    for val in range(low, high + 1, step):
        line(
            76,
            pos(val),
            928,
            pos(val),
            "#8198a1" if not val else "#d8e4e7",
            2 if not val else 1,
        )
        text(62, pos(val) + 5, str(val).replace("-", "−"), 14, 500, "#435667", "end")
    for j, (policy, col) in enumerate([("v11", "#b4432c"), ("v12", "#00715f")]):
        text(778 + 80 * j, 40, policy.upper(), 18, 700, col)
        per = [r for r in values if r[2] == policy]
        for i, (first, last, _, _, m, lo, hi) in enumerate(per):
            center = 76 + 852 * (i + 0.5) / len(per)
            x = center - 10 + 20 * j
            line(x, pos(lo), x, pos(hi), col, 2)
            for v in (lo, hi):
                line(x - 6, pos(v), x + 6, pos(v), col, 2)
            out.append(f'<circle cx="{x}" cy="{pos(m)}" r="5" fill="{col}"/>')
            if j:
                text(center, 405, f"{first}–{last}", 15, 600, "#274654", "middle")
    text(500, 438, "Duplicate pairs since the switch", 17, 600, "#274654", "middle")
    text(
        500,
        464,
        "Equal weight for each of six opponents  ·  Negative values mean early bluffs still cost money",
        14,
        400,
        "#526b78",
        "middle",
    )
    return "".join(out) + "</g></svg>"


def run():
    boundaries = [ceil(t[15] * EP) for _, _, _, t in winners(CFG["attacks"])]
    with (
        np.load(ROOT / "shift-attacks.npz") as main,
        np.load(ROOT / "shift-control.npz") as quiet,
    ):
        rows = recovery(
            main["scores"][: len(boundaries)],
            quiet["scores"],
            boundaries,
            CFG["recovery_edges"],
        )
    with (ROOT / "shift-recovery.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            (
                "first_pair",
                "last_pair",
                "policy",
                "sessions",
                "bb100",
                "low95",
                "high95",
            )
        )
        writer.writerows(rows)
    (ROOT / "shift-recovery.svg").write_text(chart(rows), encoding="utf8")


if __name__ == "__main__":
    run()
