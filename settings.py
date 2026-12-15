"""Immutable configuration read once at import."""

import json
from pathlib import Path

C = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8-sig"))
B = tuple(
    float(C["baseline"][k])
    for k in ("samples", "tag_open", "tag_raise", "equity_raise", "margin")
)
