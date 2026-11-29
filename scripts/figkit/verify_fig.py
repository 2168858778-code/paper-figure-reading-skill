"""Verification: read the axes correctly, extract every element, say only what the figure supports.

  读得准  axes        scale, tick origin and spacing are arithmetically consistent; every point
                      lies inside its axes; a log axis has no non-positive value and no reading
                      calls it linear
  提得全  elements    every series has a legend, a kind, an error-bar type and an n; every peak
                      sits on its series; every significance marker names two series in one
                      panel; panel ids are declared and used
  讲得清  claims      a `direct` reading's numbers exist in the data it cites; a claim about a
                      difference needs non-overlapping intervals or a significance marker; an
                      `undetermined` reading says what is missing
  交得出  extraction  precision comes from the tick spacing, and every series is exported with
                      its unit and its n
"""

from __future__ import annotations

import copy
from typing import Any

from . import model as M

TOL = 1e-6
DIFFERENCE = ("higher", "lower", "larger", "smaller", "greater", "higher than", "difference",
              "differ", "increase", "decrease", "高于", "低于", "差异", "显著", "更大", "更小",
              "上升", "下降")
LINEAR = ("linear", "proportional", "线性", "正比")


def run(doc: dict[str, Any]) -> dict[str, Any]:
    problems: dict[str, list[str]] = {k: [] for k in
                                      ("axes", "elements", "claims", "extraction",
                                       "pixels")}
    axes = {a["id"]: a for a in doc.get("axes") or []}
    series = {s["id"]: s for s in doc.get("series") or []}
    panels = set(doc["meta"].get("panels") or [])

    # ---- 读得准 ---------------------------------------------------------- #
    for a in doc.get("axes") or []:
        if a["scale"] not in M.SCALES:
            problems["axes"].append(f"{a['id']}: scale {a['scale']!r} is not linear or log")
        if not a["unit"]:
            problems["axes"].append(f"{a['id']}: no unit -- mV read as V is the classic error")
        for k in ("min", "max", "spacing"):
            if not isinstance(a.get(k), (int, float)):
                problems["axes"].append(f"{a['id']}: {k} must be a number")
        if isinstance(a["min"], (int, float)) and isinstance(a["max"], (int, float)):
            if a["max"] <= a["min"]:
                problems["axes"].append(f"{a['id']}: max is not above min")
            if isinstance(a["spacing"], (int, float)):
                span = a["max"] - a["min"]
                if a["spacing"] <= 0:
                    problems["axes"].append(f"{a['id']}: spacing must be positive")
                else:
                    steps = span / a["spacing"]
                    if abs(steps - round(steps)) > 1e-6:
                        problems["axes"].append(
                            f"{a['id']}: {span:g} between min and max is not a whole number "
                            f"of {a['spacing']:g} steps")
        if a["scale"] == "log" and isinstance(a["min"], (int, float)) and a["min"] <= 0:
            problems["axes"].append(f"{a['id']}: a log axis cannot start at {a['min']!r}")
    for s in doc.get("series") or []:
        xa, ya = M.x_axis(doc, s), M.y_axis(doc, s)
        for point in s["points"]:
            for axis, key in ((xa, "x"), (ya, "y")):
                if not axis:
                    continue
                v = point.get(key)
                if not isinstance(v, (int, float)):
                    problems["axes"].append(f"{s['id']}: a point has no {key}")
                    continue
                if axis["scale"] == "log" and v <= 0:
                    problems["axes"].append(
                        f"{s['id']}: {key}={v!r} cannot sit on the log axis {axis['id']}")
                lo, hi = axis.get("min"), axis.get("max")
                if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
                    if not (lo - TOL <= v <= hi + TOL):
                        problems["axes"].append(
                            f"{s['id']}: {key}={v!r} lies outside {axis['id']} "
                            f"[{lo}, {hi}]")

    # ---- 像素校准（可选层）----------------------------------------------- #
    for a in doc.get("axes") or []:
        cal = a.get("calibration")
        if not cal:
            continue
        pairs = cal["pairs"]
        pxs = [p for p, _v in pairs]
        vals = [v for _p, v in pairs]
        if len(set(pxs)) < len(pxs) or len(set(vals)) < len(vals):
            problems["pixels"].append(
                f"{a['id']}: a calibration pair repeats a pixel or a value")
            continue
        if a["scale"] == "log" and any(v <= 0 for v in vals):
            problems["pixels"].append(
                f"{a['id']}: a log axis is calibrated with a non-positive value")
        dpx = [b - a0 for a0, b in zip(pxs, pxs[1:])]
        dvl = [b - a0 for a0, b in zip(vals, vals[1:])]
        if any(d == 0 for d in dpx):
            problems["pixels"].append(f"{a['id']}: two calibration pairs share a pixel")
        elif any(d0 * d1 < 0 for d0, d1 in zip(dpx, dpx[1:])) or \
                any(d0 * d1 < 0 for d0, d1 in zip(dvl, dvl[1:])):
            problems["pixels"].append(
                f"{a['id']}: the calibration pairs do not move monotonically")
        lo, hi = a.get("min"), a.get("max")
        if isinstance(lo, (int, float)) and isinstance(hi, (int, float)):
            span = hi - lo or 1.0
            cmin, cmax = min(vals), max(vals)
            if abs((cmin - lo) / span) > 0.01 or abs((cmax - hi) / span) > 0.01:
                problems["pixels"].append(
                    f"{a['id']}: the calibration covers {cmin:g}-{cmax:g} but the axis is "
                    f"declared {lo:g}-{hi:g}")
            if a["scale"] == "log" and len(pairs) >= 3:
                import math
                slopes = [(math.log10(vals[i + 1]) - math.log10(vals[i])) / dpx[i]
                          for i in range(len(dpx))]
                if max(slopes) - min(slopes) > 0.03 * abs(sum(slopes) / len(slopes) or 1):
                    problems["pixels"].append(
                        f"{a['id']}: the log calibration pairs are not log-spaced")
    for srs in doc.get("series") or []:
        xa, ya = M.x_axis(doc, srs), M.y_axis(doc, srs)
        if not xa or not ya:
            continue
        for k, point in enumerate(srs["points"], 1):
            px = point.get("px")
            if not px:
                continue
            for axis, key, coord in ((xa, "x", px[0]), (ya, "y", px[1])):
                if not axis.get("calibration"):
                    continue
                expected = M.value_at(axis, coord)
                if expected is None:
                    continue
                actual = point.get(key)
                if not isinstance(actual, (int, float)):
                    continue
                lo, hi = axis.get("min"), axis.get("max")
                tol = 0.015 * ((hi - lo) if isinstance(lo, (int, float))
                               and isinstance(hi, (int, float)) else abs(expected) or 1)
                if axis["scale"] == "log":
                    tol = max(tol, 0.02 * abs(expected))
                if abs(expected - actual) > tol:
                    problems["pixels"].append(
                        f"{srs['id']} point {k}: the pixel says {key}={expected:.3g} "
                        f"({axis['unit']}) but the value is {actual:g}")

    # ---- 提得全 ---------------------------------------------------------- #
    for s in doc.get("series") or []:
        if not s["legend"]:
            problems["elements"].append(f"{s['id']}: no legend label")
        if s["kind"] not in M.KINDS:
            problems["elements"].append(f"{s['id']}: kind {s['kind']!r} not allowed")
        if s["errorbar"] not in M.ERRORBARS:
            problems["elements"].append(
                f"{s['id']}: error bar {s['errorbar']!r} not allowed")
        if s["errorbar"] != "none" and not isinstance(s.get("n"), int):
            problems["elements"].append(
                f"{s['id']}: shows {s['errorbar']} error bars but declares no n")
        if not s["points"]:
            problems["elements"].append(f"{s['id']}: no data points")
        if s["panel"] and panels and s["panel"] not in panels:
            problems["elements"].append(f"{s['id']}: panel {s['panel']!r} is not declared")
        for point in s["points"]:
            for k in ("low", "high"):
                v = point.get(k)
                if v is None:
                    continue
                if not isinstance(v, (int, float)):
                    problems["elements"].append(f"{s['id']}: {k} must be a number")
                elif isinstance(point.get("y"), (int, float)):
                    if not (point["y"] - abs(point["y"]) - 1e12
                            <= v <= point["y"] + abs(point["y"]) + 1e12):
                        pass
                    if k == "low" and v > point["y"]:
                        problems["elements"].append(f"{s['id']}: low above the value")
                    if k == "high" and v < point["y"]:
                        problems["elements"].append(f"{s['id']}: high below the value")
    for p in doc.get("peaks") or []:
        s = series.get(p["series"])
        if not s:
            problems["elements"].append(f"{p['id']}: series {p['series']!r} does not exist")
            continue
        xs = [q["x"] for q in s["points"] if isinstance(q.get("x"), (int, float))]
        ys = [q["y"] for q in s["points"] if isinstance(q.get("y"), (int, float))]
        if xs and isinstance(p.get("x"), (int, float)) and not (min(xs) <= p["x"] <= max(xs)):
            problems["elements"].append(
                f"{p['id']}: x={p['x']!r} is outside the series range [{min(xs)}, {max(xs)}]")
        if ys and isinstance(p.get("y"), (int, float)):
            span = max(ys) - min(ys) or abs(max(ys)) or 1
            nearest = min((abs(p["y"] - y) for y in ys), default=span)
            if nearest > 0.1 * span:
                problems["elements"].append(
                    f"{p['id']}: y={p['y']!r} is not on any point of {s['id']} "
                    f"(nearest differs by {nearest:.3g})")
        if not p["label"]:
            problems["elements"].append(f"{p['id']}: no label")
    for sg in doc.get("significance") or []:
        if len(sg["between"]) != 2:
            problems["elements"].append(
                f"{sg['id']}: a significance marker compares exactly two series")
            continue
        a, b = (series.get(x) for x in sg["between"])
        if not a or not b:
            problems["elements"].append(f"{sg['id']}: names a series that does not exist")
            continue
        if a["panel"] != b["panel"]:
            problems["elements"].append(
                f"{sg['id']}: compares series in different panels "
                f"({a['panel']!r} vs {b['panel']!r})")
        if sg["panel"] and a["panel"] != sg["panel"]:
            problems["elements"].append(
                f"{sg['id']}: declared in panel {sg['panel']!r} but the series are in "
                f"{a['panel']!r}")
        if not sg["marker"]:
            problems["elements"].append(f"{sg['id']}: no marker (the star or bracket symbol)")

    # ---- 讲得清 ---------------------------------------------------------- #
    significant_pairs = {frozenset(sg["between"]) for sg in doc.get("significance") or []
                         if len(sg["between"]) == 2}
    for r in doc.get("readings") or []:
        if r["kind"] not in M.READING_KINDS:
            problems["claims"].append(
                f"{r['id']}: kind must be direct, inference or undetermined "
                f"(is {r['kind']!r})")
            continue
        if r["kind"] == "undetermined":
            if len(r["missing"]) < 8:
                problems["claims"].append(
                    f"{r['id']}: undetermined readings must say what is missing")
            continue
        if not r["series"]:
            problems["claims"].append(f"{r['id']}: cites no series")
            continue
        cited = [series[x] for x in r["series"] if x in series]
        if len(cited) != len(r["series"]):
            problems["claims"].append(f"{r['id']}: cites a series that does not exist")
        if r["kind"] == "direct":
            values = {M.fmt(p["y"], (M.y_axis(doc, s) or {}).get("spacing"))
                      for s in cited for p in s["points"]}
            raw = {str(p["y"]) for s in cited for p in s["points"]}
            for n in r["numbers"]:
                if n not in values and n not in raw:
                    problems["claims"].append(
                        f"{r['id']}: reads {n!r} but no cited series contains that value")
        low = r["text"].lower()
        if any(w in low for w in M.__dict__.get("DIFFERENCE", DIFFERENCE)) or \
                any(w in r["text"] for w in DIFFERENCE):
            if len(cited) == 2:
                pair = frozenset([cited[0]["id"], cited[1]["id"]])
                if pair not in significant_pairs:
                    problems["claims"].append(
                        f"{r['id']}: claims a difference between {cited[0]['id']} and "
                        f"{cited[1]['id']} with no significance marker")
            elif len(cited) == 1:
                problems["claims"].append(
                    f"{r['id']}: claims a difference but cites only one series")
        for s in cited:
            xa = M.x_axis(doc, s)
            if xa and xa["scale"] == "log" and any(w in low for w in LINEAR):
                problems["claims"].append(
                    f"{r['id']}: reads {s['id']} as linear but its x axis {xa['id']} is log")

    # ---- 交得出 ---------------------------------------------------------- #
    for a in doc.get("axes") or []:
        if not a["label"]:
            problems["extraction"].append(f"{a['id']}: no axis label")
    if not doc["meta"].get("caption"):
        problems["extraction"].append("no caption: the reading cannot be tied to the figure")
    if not doc.get("readings"):
        problems["extraction"].append("no readings: nothing was extracted into language")
    for s in doc.get("series") or []:
        ya = M.y_axis(doc, s)
        if ya and not ya["unit"]:
            problems["extraction"].append(
                f"{s['id']}: its y axis has no unit, so its values cannot be exported")

    problems = {k: list(dict.fromkeys(v)) for k, v in problems.items()}
    summary = {
        "figure_id": doc["meta"].get("figure_id"),
        "panels": len(panels),
        "axes": len(axes), "series": len(series), "points": sum(len(s["points"])
                                                               for s in series.values()),
        "peaks": len(doc.get("peaks") or []),
        "significance": len(doc.get("significance") or []),
        "readings": len(doc.get("readings") or []),
        "direct": sum(1 for r in doc.get("readings") or [] if r["kind"] == "direct"),
        "inference": sum(1 for r in doc.get("readings") or [] if r["kind"] == "inference"),
        "undetermined": sum(1 for r in doc.get("readings") or []
                            if r["kind"] == "undetermined"),
        "log_axes": sum(1 for a in axes.values() if a["scale"] == "log"),
        "units": sorted({a["unit"] for a in axes.values() if a["unit"]}),
        "precision": {a["id"]: M.precision(a["spacing"]) for a in axes.values()},
        "calibrated_axes": sum(1 for a in axes.values() if a.get("calibration")),
        "points_with_px": sum(1 for s in series.values() for p in s["points"] if p.get("px")),
        "problems": {k: len(v) for k, v in problems.items()},
    }
    summary["overall"] = _overall(summary)
    return {"schema": "figure-qa/1.0", "summary": summary, "problems": problems,
            "human_review": _checklist(problems)}


def _overall(s: dict) -> str:
    p = s["problems"]
    if p["axes"]:
        return "misread_axes"
    if p["pixels"]:
        return "pixel_mismatch"
    if p["elements"]:
        return "incomplete_extraction"
    if p["claims"]:
        return "unsupported_claim"
    if p["extraction"]:
        return "unexportable"
    return "pass"


def _checklist(problems: dict[str, list[str]]) -> list[dict]:
    action = {
        "axes": "fix the scale, the unit or the tick arithmetic; a log axis takes no "
                "non-positive value",
        "elements": "give the series a legend, an error-bar type and an n; put the peak on a "
                    "real point; compare two series in one panel",
        "claims": "a direct reading must quote a value that exists; a difference needs a "
                  "significance marker",
        "extraction": "add the axis label, the caption and the unit so the data can be exported",
        "pixels": "fix the calibration or the point: the pixel position and the declared value "
                  "must agree",
    }
    out = []
    for kind, items in problems.items():
        for it in items[:30]:
            out.append({"where": it.split(":")[0], "reason": it, "action": action[kind]})
    return out


# --------------------------------------------------------------------------- #
# self-test
# --------------------------------------------------------------------------- #

def _good() -> dict:
    return M.normalise({
        "meta": {"figure_id": "Figure 1",
                 "caption": "Residual after two-point correction (n = 3, mean ± SD).",
                 "panels": ["a"]},
        "axes": [{"id": "ax1", "role": "x", "label": "temperature", "unit": "K",
                  "scale": "linear", "min": 280, "max": 340, "spacing": 20,
                  "zero_baseline": False,
                  "calibration": {"pairs": [[44, 280], [404, 340]],
                                  "note": "left spine x=44 at 280 K, right x=404 at 340 K"}},
                 {"id": "ax2", "role": "y", "label": "residual", "unit": "mV",
                  "scale": "linear", "min": 0, "max": 5, "spacing": 1,
                  "zero_baseline": True,
                  "calibration": {"pairs": [[260, 0], [40, 5]],
                                  "note": "bottom y=260 at 0 mV, top y=40 at 5 mV"}}],
        "series": [
            {"id": "s1", "panel": "a", "legend": "two-point correction", "kind": "line",
             "x_axis": "ax1", "y_axis": "ax2", "errorbar": "sd", "n": 3,
             "points": [{"x": 280, "y": 4.1, "px": [44, 79.6], "low": 3.9, "high": 4.3},
                        {"x": 300, "y": 3.6, "px": [164, 101.6], "low": 3.4, "high": 3.8},
                        {"x": 320, "y": 3.3, "px": [284, 114.8], "low": 3.1, "high": 3.5},
                        {"x": 340, "y": 3.2, "px": [404, 119.2], "low": 3.0, "high": 3.4}]},
            {"id": "s2", "panel": "a", "legend": "single-point calibration", "kind": "line",
             "x_axis": "ax1", "y_axis": "ax2", "errorbar": "sd", "n": 3,
             "points": [{"x": 280, "y": 4.4, "px": [44, 66.4], "low": 4.2, "high": 4.6},
                        {"x": 300, "y": 4.5, "px": [164, 62.0], "low": 4.3, "high": 4.7},
                        {"x": 320, "y": 4.6, "px": [284, 57.6], "low": 4.4, "high": 4.8},
                        {"x": 340, "y": 4.7, "px": [404, 53.2], "low": 4.5, "high": 4.9}]},
        ],
        "peaks": [{"id": "pk1", "series": "s1", "x": 280, "y": 4.1,
                   "label": "largest residual, 280 K"}],
        "significance": [{"id": "sg1", "panel": "a", "between": ["s1", "s2"],
                          "marker": "* (p < 0.05, paired t-test)"}],
        "readings": [
            {"id": "r1", "text": "the residual falls from 4.1 mV at 280 K to 3.2 mV at 340 K",
             "kind": "direct", "series": ["s1"], "numbers": ["4.1", "3.2"], "missing": ""},
            {"id": "r2", "text": "two-point correction is lower than single-point calibration",
             "kind": "inference", "series": ["s1", "s2"], "numbers": [], "missing": ""},
            {"id": "r3", "text": "the mechanism behind the residual cannot be determined from "
                                 "this figure",
             "kind": "undetermined", "series": [],
             "numbers": [], "missing": "no device-level covariate or mechanism measurement"},
        ],
    })


def _log_axis_without_calibration(d):
    """Turn the x axis log, drop its pixel calibration and say the relation is linear.

    Without dropping the calibration the pixel check fires first: the old pairs no longer span
    the new axis range, which is correct behaviour, but it is not the rule this case tests.
    """
    d["axes"][0].update({"scale": "log", "min": 1, "max": 341, "calibration": None})
    for series in d["series"]:
        for point in series["points"]:
            point["px"] = None
    d["readings"][0].update({"text": "the residual is linear in temperature", "numbers": []})


def selftest() -> list[dict]:
    base = run(_good())
    out = [{"fault": "none", "expected": "pass", "got": base["summary"]["overall"],
            "ok": base["summary"]["overall"] == "pass"}]

    def mutate(fn):
        d = deep_copy(_good())
        fn(d)
        return run(M.normalise(d))

    cases = [
        ("point_outside_axis", lambda d: d["series"][0]["points"][0].update({"y": 9.9}),
         "misread_axes"),
        ("pixel_value_mismatch", lambda d: d["series"][0]["points"][0].update(
            {"y": 4.1, "px": [44, 40]}), "pixel_mismatch"),
        ("calibration_range_mismatch", lambda d: d["axes"][0]["calibration"].update(
            {"pairs": [[44, 280], [404, 320]]}), "pixel_mismatch"),
        ("calibration_not_monotone", lambda d: d["axes"][0]["calibration"].update(
            {"pairs": [[44, 280], [404, 340], [200, 300]]}), "pixel_mismatch"),
        ("log_axis_nonpositive", lambda d: d["axes"][0].update(
            {"scale": "log", "min": 0}), "misread_axes"),
        ("axis_without_unit", lambda d: d["axes"][1].update({"unit": ""}), "misread_axes"),
        ("tick_arithmetic", lambda d: d["axes"][0].update({"spacing": 7}), "misread_axes"),
        ("series_without_legend", lambda d: d["series"][0].update({"legend": ""}),
         "incomplete_extraction"),
        ("errorbar_without_n", lambda d: d["series"][0].update({"n": None}),
         "incomplete_extraction"),
        ("peak_off_series", lambda d: d["peaks"][0].update({"y": 2.0}),
         "incomplete_extraction"),
        ("significance_cross_panel", lambda d: d["significance"][0].update(
            {"between": ["s1", "s2"], "panel": "b"}), "incomplete_extraction"),
        ("undetermined_without_gap", lambda d: d["readings"][2].update({"missing": ""}),
         "unsupported_claim"),
        ("direct_reads_wrong_number", lambda d: d["readings"][0].update(
            {"numbers": ["9.9"]}), "unsupported_claim"),
        ("difference_without_marker", lambda d: d.update({"significance": []}),
         "unsupported_claim"),
        ("linear_reading_on_log_axis", _log_axis_without_calibration,
         "unsupported_claim"),
        ("no_caption", lambda d: d["meta"].update({"caption": ""}), "unexportable"),
        ("no_readings", lambda d: d.update({"readings": []}), "unexportable"),
    ]
    for name, fn, expect in cases:
        try:
            got = mutate(fn)["summary"]["overall"]
        except Exception as exc:                          # noqa: BLE001
            got = f"crash:{type(exc).__name__}"
        out.append({"fault": name, "expected": expect, "got": got, "ok": got == expect})
    return out


def deep_copy(obj):
    import copy as _c
    return _c.deepcopy(obj)
