"""Shared site-generation utilities."""

import json

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SITE_DATA = ROOT / "_data"
DATA = ROOT / "data"


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(
            obj,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ) + "\n",
        encoding="utf-8",
    )


def money(x, signed=False):
    x = float(x)

    if abs(x) < 0.005:
        x = 0.0

    sign = "−" if x < 0 else ("+" if signed and x > 0 else "")

    return f"{sign}${abs(x):,.2f}"


def probability(p):
    if p < 0.001:
        return "<0.1%"

    if p > 0.999:
        return ">99.9%"

    return f"{p:.1%}"


def table(caption, headers, rows):
    return {
        "caption": caption,
        "headers": headers,
        "rows": rows,
    }
