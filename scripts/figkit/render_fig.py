"""Exports: the extracted table, the readings, and a re-plot the reader can compare.

The SVG is regenerated from the extracted numbers on the declared axes, so a wrong reading
produces a visibly wrong picture — that is the "可复核的读取路径" the brief asks for.
"""

from __future__ import annotations

import csv
import io
import json
import os
from typing import Any

from . import model as M


def data_tsv(doc: dict[str, Any]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(["series", "legend", "kind", "panel", "x", "x_unit", "y", "y_unit", "low",
                "high", "errorbar", "n"])
    for s in doc.get("series") or []:
        xa, ya = M.x_axis(doc, s) or {}, M.y_axis(doc, s) or {}
        for p in s["points"]:
            w.writerow([s["id"], s["legend"], s["kind"], s["panel"],
                        M.fmt(p.get("x"), xa.get("spacing")), xa.get("unit", ""),
                        M.fmt(p.get("y"), ya.get("spacing")), ya.get("unit", ""),
                        M.fmt(p.get("low"), ya.get("spacing")),
                        M.fmt(p.get("high"), ya.get("spacing")),
                        s["errorbar"], s.get("n")])
    return buf.getvalue()


def axes_md(doc: dict[str, Any]) -> str:
    lines = ["# Axes", "",
             "| id | role | label | unit | scale | min | max | tick spacing | decimals | zero baseline |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for a in doc.get("axes") or []:
        lines.append(f"| {a['id']} | {a['role']} | {a['label']} | {a['unit']} | {a['scale']} | "
                     f"{a.get('min')} | {a.get('max')} | {a.get('spacing')} | "
                     f"{M.precision(a.get('spacing'))} | "
                     f"{'yes' if a['zero_baseline'] else '**no**'} |")
    lines += ["", "The number of decimals in the extracted table comes from the tick spacing: "
                  "a spacing of 0.5 justifies one decimal, a spacing of 20 none."]
    return "\n".join(lines) + "\n"


def readings_md(doc: dict[str, Any], qa: dict | None) -> str:
    lines = ["# Readings", "",
             "Every statement is labelled: **direct** (read off the figure), **inference** "
             "(supported but not stated), or **undetermined** (the figure cannot settle it).", ""]
    for r in doc.get("readings") or []:
        cite = ", ".join(r["series"]) or "—"
        nums = ", ".join(r["numbers"]) or "—"
        lines.append(f"## {r['id']} · `{r['kind']}`")
        lines.append("")
        lines.append(f"{r['text']}")
        lines.append("")
        lines.append(f"- cites: {cite} · numbers: {nums}")
        if r["missing"]:
            lines.append(f"- what is missing: {r['missing']}")
        lines.append("")
    if qa:
        s = qa["summary"]
        lines += [f"<sub>{s['direct']} direct · {s['inference']} inference · "
                  f"{s['undetermined']} undetermined · verdict `{s['overall']}`</sub>", ""]
    return "\n".join(lines)


def elements_md(doc: dict[str, Any]) -> str:
    lines = ["# Extracted elements", "", "## Series", "",
             "| id | legend | kind | panel | points | error bar | n |", "|---|---|---|---|---|---|---|"]
    for s in doc.get("series") or []:
        lines.append(f"| {s['id']} | {s['legend']} | {s['kind']} | {s['panel']} | "
                     f"{len(s['points'])} | {s['errorbar']} | {s.get('n') or '—'} |")
    if doc.get("peaks"):
        lines += ["", "## Peaks", "", "| id | series | x | y | label |", "|---|---|---|---|---|"]
        for p in doc["peaks"]:
            lines.append(f"| {p['id']} | {p['series']} | {p['x']} | {p['y']} | {p['label']} |")
    if doc.get("significance"):
        lines += ["", "## Significance markers", "",
                  "| id | panel | between | marker |", "|---|---|---|---|"]
        for s in doc["significance"]:
            lines.append(f"| {s['id']} | {s['panel']} | {' vs '.join(s['between'])} | "
                         f"{s['marker']} |")
    return "\n".join(lines) + "\n"


def plot_svg(doc: dict[str, Any]) -> str:
    axes = [a for a in doc.get("axes") or [] if a["role"] in ("x", "y")]
    xa = next((a for a in axes if a["role"] == "x"), None)
    ya = next((a for a in axes if a["role"] == "y"), None)
    w, h, pad = 480, 300, 44
    if not xa or not ya:
        return '<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg"/>\n'

    def sx(v: float) -> float:
        lo, hi = float(xa["min"]), float(xa["max"])
        if xa["scale"] == "log":
            import math
            lo, hi, v = math.log10(max(lo, 1e-9)), math.log10(max(hi, 1e-9)), math.log10(max(v, 1e-9))
        return pad + (v - lo) / ((hi - lo) or 1) * (w - 2 * pad)

    def sy(v: float) -> float:
        lo, hi = float(ya["min"]), float(ya["max"])
        if ya["scale"] == "log":
            import math
            lo, hi, v = math.log10(max(lo, 1e-9)), math.log10(max(hi, 1e-9)), math.log10(max(v, 1e-9))
        return h - pad - (v - lo) / ((hi - lo) or 1) * (h - 2 * pad)

    parts = [f'<?xml version="1.0" encoding="UTF-8"?>',
             f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="white"/>',
             f'<line x1="{pad}" y1="{h-pad}" x2="{w-pad}" y2="{h-pad}" stroke="black"/>',
             f'<line x1="{pad}" y1="{pad}" x2="{pad}" y2="{h-pad}" stroke="black"/>',
             f'<text x="{w/2:.0f}" y="{h-10}" font-size="11" text-anchor="middle">'
             f'{xa["label"]} ({xa["unit"]})</text>',
             f'<text x="12" y="{h/2:.0f}" font-size="11" transform="rotate(-90 12 {h/2:.0f})" '
             f'text-anchor="middle">{ya["label"]} ({ya["unit"]})</text>']
    colours = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e"]
    for i, s in enumerate(doc.get("series") or []):
        c = colours[i % len(colours)]
        pts = [(sx(p["x"]), sy(p["y"])) for p in s["points"]
               if isinstance(p.get("x"), (int, float)) and isinstance(p.get("y"), (int, float))]
        if len(pts) > 1:
            path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            parts.append(f'<polyline points="{path}" fill="none" stroke="{c}" '
                         f'stroke-width="1.6"/>')
        for (px, py), p in zip(pts, s["points"]):
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.4" fill="{c}"/>')
            if isinstance(p.get("low"), (int, float)) and isinstance(p.get("high"), (int, float)):
                y1, y2 = sy(p["low"]), sy(p["high"])
                parts.append(f'<line x1="{px:.1f}" y1="{y1:.1f}" x2="{px:.1f}" y2="{y2:.1f}" '
                             f'stroke="{c}" stroke-width="1"/>')
    for i, s in enumerate(doc.get("series") or []):
        c = colours[i % len(colours)]
        parts.append(f'<text x="{w-pad}" y="{pad + 14 * (i + 1)}" font-size="10" '
                     f'text-anchor="end" fill="{c}">{s["legend"]}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def qa_md(qa: dict) -> str:
    s = qa["summary"]
    lines = ["# Figure QA", "", f"verdict: **{s['overall']}**", "",
             "| check | value |", "|---|---|"]
    for k in ("axes", "series", "points", "peaks", "significance", "readings", "direct",
              "inference", "undetermined", "log_axes", "panels"):
        lines.append(f"| {k} | {s.get(k)} |")
    if s.get("units"):
        lines.append(f"| units | {', '.join(s['units'])} |")
    if s.get("precision"):
        lines += ["", "| axis | decimals |", "|---|---|"]
        for k, v in s["precision"].items():
            lines.append(f"| {k} | {v} |")
    if qa.get("human_review"):
        lines += ["", "## needs a human", "", "| where | reason | action |", "|---|---|---|"]
        seen = set()
        for c in qa["human_review"]:
            if c["reason"] in seen:
                continue
            seen.add(c["reason"])
            lines.append(f"| {c['where']} | {c['reason']} | {c['action']} |")
    return "\n".join(lines) + "\n"


def write_all(outdir: str, doc: dict[str, Any], qa: dict | None) -> dict[str, str]:
    os.makedirs(outdir, exist_ok=True)
    written: dict[str, str] = {}

    def put(name: str, text: str) -> None:
        path = os.path.join(outdir, name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        written[name] = path

    put("DATA.tsv", data_tsv(doc))
    put("AXES.md", axes_md(doc))
    put("ELEMENTS.md", elements_md(doc))
    put("READINGS.md", readings_md(doc, qa))
    put("plot.svg", plot_svg(doc))
    if qa:
        put("QA.md", qa_md(qa))
        put("figure-qa.json", json.dumps(qa, ensure_ascii=False, indent=1))
    return written
