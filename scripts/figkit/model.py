"""The figure file: axes, series, peaks, significance markers and the readings of them.

Four questions, four structures:

* an **axis** declares its scale and its ticks, so "log read as linear" and "mV read as V"
  become arithmetic rather than opinion;
* a **series** declares its legend, its error bar type and its n, so a figure element cannot be
  silently skipped or invented;
* a **reading** declares whether it is directly readable, an inference, or undetermined — the
  distinction the brief asks for, and the one a summary paragraph usually loses;
* the **precision** of an extracted value is derived from the tick spacing, not chosen.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

SCALES = ("linear", "log")
KINDS = ("line", "scatter", "bar", "spectrum", "box")
ERRORBARS = ("sd", "sem", "ci", "none")
READING_KINDS = ("direct", "inference", "undetermined")


def load(path: str) -> dict[str, Any]:
    with open(path, encoding="utf-8-sig") as fh:
        return normalise(json.load(fh))


def normalise(raw: dict[str, Any]) -> dict[str, Any]:
    out = dict(raw)
    meta = raw.get("meta") or {}
    out["meta"] = {"figure_id": (meta.get("figure_id") or "").strip(),
                   "caption": (meta.get("caption") or "").strip(),
                   "panels": [str(p) for p in (meta.get("panels") or [])]}
    out["axes"] = [{"id": str(a.get("id") or f"ax{i}"),
                    "role": (a.get("role") or "y").strip().lower(),
                    "label": (a.get("label") or "").strip(),
                    "unit": (a.get("unit") or "").strip(),
                    "scale": (a.get("scale") or "linear").strip().lower(),
                    "min": a.get("min"), "max": a.get("max"),
                    "spacing": a.get("spacing"),
                    "zero_baseline": bool(a.get("zero_baseline")),
                    "calibration": _calibration(a.get("calibration"))}
                   for i, a in enumerate(raw.get("axes") or [], 1)]
    out["series"] = [{"id": str(s.get("id") or f"s{i}"),
                      "panel": str(s.get("panel") or ""),
                      "legend": (s.get("legend") or "").strip(),
                      "kind": (s.get("kind") or "line").strip().lower(),
                      "x_axis": str(s.get("x_axis") or ""),
                      "y_axis": str(s.get("y_axis") or ""),
                      "errorbar": (s.get("errorbar") or "none").strip().lower(),
                      "n": s.get("n"),
                      "points": [{"x": p.get("x"), "y": p.get("y"),
                                  "low": p.get("low"), "high": p.get("high"),
                                  "px": ([float(p["px"][0]), float(p["px"][1])]
                                         if isinstance(p.get("px"), (list, tuple))
                                         and len(p["px"]) == 2
                                         and all(isinstance(z, (int, float)) for z in p["px"])
                                         else None)}
                                 for p in (s.get("points") or [])]}
                     for i, s in enumerate(raw.get("series") or [], 1)]
    out["peaks"] = [{"id": str(p.get("id") or f"pk{i}"),
                     "series": str(p.get("series") or ""),
                     "x": p.get("x"), "y": p.get("y"),
                     "label": (p.get("label") or "").strip()}
                    for i, p in enumerate(raw.get("peaks") or [], 1)]
    out["significance"] = [{"id": str(s.get("id") or f"sg{i}"),
                            "panel": str(s.get("panel") or ""),
                            "between": [str(x) for x in (s.get("between") or [])],
                            "marker": (s.get("marker") or "").strip()}
                           for i, s in enumerate(raw.get("significance") or [], 1)]
    out["readings"] = [{"id": str(r.get("id") or f"r{i}"),
                        "text": (r.get("text") or "").strip(),
                        "kind": (r.get("kind") or "").strip().lower(),
                        "series": [str(x) for x in (r.get("series") or [])],
                        "numbers": [str(x) for x in (r.get("numbers") or [])],
                        "missing": (r.get("missing") or "").strip()}
                       for i, r in enumerate(raw.get("readings") or [], 1)]
    return out


def scaffold(title: str = "") -> dict[str, Any]:
    return normalise({
        "meta": {"figure_id": "Figure 1", "caption": title, "panels": ["a"]},
        "axes": [{"id": "ax1", "role": "x", "label": "", "unit": "", "scale": "linear",
                  "min": 0, "max": 100, "spacing": 20, "zero_baseline": True},
                 {"id": "ax2", "role": "y", "label": "", "unit": "", "scale": "linear",
                  "min": 0, "max": 10, "spacing": 2, "zero_baseline": True}],
        "series": [{"id": "s1", "panel": "a", "legend": "", "kind": "line",
                    "x_axis": "ax1", "y_axis": "ax2", "errorbar": "none", "n": None,
                    "points": [{"x": 0, "y": 0}, {"x": 20, "y": 1}]}],
        "peaks": [], "significance": [],
        "readings": [{"id": "r1", "text": "", "kind": "direct", "series": ["s1"],
                      "numbers": [], "missing": ""}],
    })


def _calibration(raw: Any) -> dict | None:
    """`{pairs: [[pixel, value], …]}` normalised, or None.

    A pair states that a known axis value sits at a known pixel coordinate. Two pairs fix the
    mapping; more pairs let the spacing be checked.
    """
    if not isinstance(raw, dict):
        return None
    pairs = []
    for item in raw.get("pairs") or []:
        if (isinstance(item, (list, tuple)) and len(item) == 2
                and all(isinstance(x, (int, float)) for x in item)):
            pairs.append([float(item[0]), float(item[1])])
    if len(pairs) < 2:
        return None
    return {"pairs": pairs, "note": (raw.get("note") or "").strip()}


def value_at(axis: dict, px: float) -> float | None:
    """Invert the calibration: pixel -> axis value, honouring a log axis."""
    cal = axis.get("calibration")
    if not cal:
        return None
    pairs = cal["pairs"]
    p0, v0 = pairs[0]
    p1, v1 = pairs[1]
    if p1 == p0:
        return None
    frac = (px - p0) / (p1 - p0)
    if axis["scale"] == "log":
        if v0 <= 0 or v1 <= 0:
            return None
        import math
        return 10 ** (math.log10(v0) + frac * (math.log10(v1) - math.log10(v0)))
    return v0 + frac * (v1 - v0)


def axis_of(doc: dict[str, Any], axis_id: str) -> dict | None:
    return next((a for a in doc.get("axes") or [] if a["id"] == axis_id), None)


def x_axis(doc: dict[str, Any], series: dict) -> dict | None:
    return axis_of(doc, series.get("x_axis")) or next(
        (a for a in doc.get("axes") or [] if a["role"] == "x"), None)


def y_axis(doc: dict[str, Any], series: dict) -> dict | None:
    return axis_of(doc, series.get("y_axis")) or next(
        (a for a in doc.get("axes") or [] if a["role"] == "y"), None)


def precision(spacing: Any) -> int:
    """Decimals justified by the tick spacing: one more than the spacing needs.

    You can read to about a tenth of the smallest tick, so a spacing of 20 (280, 300, …)
    justifies one decimal and a spacing of 1 justifies one decimal too; a spacing of 0.5
    justifies two.
    """
    if not isinstance(spacing, (int, float)) or spacing <= 0:
        return 1
    if float(spacing).is_integer():
        return 1
    s = f"{spacing:.10f}".rstrip("0")
    decimals = len(s.split(".")[1]) if "." in s else 0
    return max(1, decimals + 1)


def fmt(value: Any, spacing: Any) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{value:.{precision(spacing)}f}"


def slope(points: list[dict]) -> float | None:
    """Least-squares slope on the (x, y) pairs, or None if fewer than two distinct x."""
    xs = [p["x"] for p in points if isinstance(p.get("x"), (int, float))]
    ys = [p["y"] for p in points if isinstance(p.get("y"), (int, float))]
    if len(xs) < 2 or len(set(xs)) < 2 or len(xs) != len(ys):
        return None
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den


def monotone(points: list[dict]) -> bool:
    ys = [p["y"] for p in points if isinstance(p.get("y"), (int, float))]
    return all(b >= a for a, b in zip(ys, ys[1:])) or all(b <= a for a, b in zip(ys, ys[1:]))
