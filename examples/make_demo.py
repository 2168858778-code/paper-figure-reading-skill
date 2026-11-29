#!/usr/bin/env python3
"""The fixture: one panel, two series with SD error bars, a peak, a significance marker.

The good figure lives in `figkit.verify_fig._good()` so the self-test and the example cannot
drift apart.

    python3 examples/make_demo.py --out DIR
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from figkit import model as M        # noqa: E402
from figkit import verify_fig as V   # noqa: E402


def good() -> dict:
    return M.normalise(V._good())


def damage(fn) -> dict:
    d = copy.deepcopy(V._good())
    fn(d)
    return M.normalise(d)


def _log_linear(d):
    """Log x axis, no calibration, and a reading that calls the relation linear."""
    d["axes"][0].update({"scale": "log", "min": 1, "max": 341, "calibration": None})
    for series in d["series"]:
        for point in series["points"]:
            point["px"] = None
    d["readings"][0].update({"text": "the residual is linear in temperature", "numbers": []})


DAMAGE = {
    "point_outside_axis": (
        lambda d: d["series"][0]["points"][0].update({"y": 9.9}), "misread_axes"),
    "pixel_value_mismatch": (
        lambda d: d["series"][0]["points"][0].update({"px": [44, 40]}), "pixel_mismatch"),
    "calibration_range_mismatch": (
        lambda d: d["axes"][0]["calibration"].update({"pairs": [[44, 280], [404, 320]]}),
        "pixel_mismatch"),
    "calibration_not_monotone": (
        lambda d: d["axes"][0]["calibration"].update(
            {"pairs": [[44, 280], [404, 340], [200, 300]]}), "pixel_mismatch"),
    "log_axis_nonpositive": (
        lambda d: d["axes"][0].update({"scale": "log", "min": 0}), "misread_axes"),
    "axis_without_unit": (lambda d: d["axes"][1].update({"unit": ""}), "misread_axes"),
    "tick_arithmetic": (lambda d: d["axes"][0].update({"spacing": 7}), "misread_axes"),
    "series_without_legend": (
        lambda d: d["series"][0].update({"legend": ""}), "incomplete_extraction"),
    "errorbar_without_n": (
        lambda d: d["series"][0].update({"n": None}), "incomplete_extraction"),
    "peak_off_series": (lambda d: d["peaks"][0].update({"y": 2.0}),
                        "incomplete_extraction"),
    "significance_cross_panel": (
        lambda d: d["significance"][0].update({"panel": "b"}), "incomplete_extraction"),
    "undetermined_without_gap": (
        lambda d: d["readings"][2].update({"missing": ""}), "unsupported_claim"),
    "direct_reads_wrong_number": (
        lambda d: d["readings"][0].update({"numbers": ["9.9"]}), "unsupported_claim"),
    "difference_without_marker": (
        lambda d: d.update({"significance": []}), "unsupported_claim"),
    "linear_reading_on_log_axis": (_log_linear, "unsupported_claim"),
    "no_caption": (lambda d: d["meta"].update({"caption": ""}), "unexportable"),
    "no_readings": (lambda d: d.update({"readings": []}), "unexportable"),
}


def build(outdir: str) -> str:
    os.makedirs(outdir, exist_ok=True)
    p = os.path.join(outdir, "figure.json")
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(good(), fh, ensure_ascii=False, indent=1)
    return p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    print(f"wrote {build(a.out)}")
    print(f"{len(DAMAGE)} damages available to run_example")
