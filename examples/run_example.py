#!/usr/bin/env python3
"""End-to-end regression for the figure-reading skill.

    python3 examples/run_example.py        # PASS/FAIL, exit 0/1
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLI = os.path.join(ROOT, "scripts", "fig.py")
sys.path.insert(0, HERE)


def run(args: list[str]) -> tuple[int, str]:
    r = subprocess.run([sys.executable, CLI] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def load(p):
    with open(p, encoding="utf-8-sig") as fh:
        return json.load(fh)


def dump(p, o):
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(o, fh, ensure_ascii=False, indent=1)


def main() -> int:
    import make_demo

    fails: list[str] = []

    def check(cond, msg):
        if not cond:
            fails.append(msg)

    tmp = tempfile.mkdtemp(prefix="fig-example-")
    out = os.path.join(tmp, "out")
    os.makedirs(out, exist_ok=True)
    dump(os.path.join(out, "figure.json"), make_demo.good())

    rc, o = run(["check", out])
    print(o.strip().splitlines()[0])
    qa = load(os.path.join(out, "figure-qa.json"))
    s = qa["summary"]
    check(rc == 0, "check failed on the good figure")
    check(s["overall"] == "pass", f"overall {s['overall']}")
    check(s["axes"] == 2 and s["series"] == 2 and s["points"] == 8,
          "axis/series/point counts off")
    check(s["peaks"] == 1 and s["significance"] == 1, "peak or significance missing")
    check(s["direct"] == 1 and s["inference"] == 1 and s["undetermined"] == 1,
          "the reading kinds are off")
    check(s["units"] == ["K", "mV"], f"units {s['units']}")
    check(s["precision"] == {"ax1": 1, "ax2": 1}, f"precision {s['precision']}")
    check(s["calibrated_axes"] == 2, f"{s['calibrated_axes']} calibrated axes")
    check(s["points_with_px"] == 8, f"{s['points_with_px']} points carry a pixel")

    rc, o = run(["export", out])
    for f in ("DATA.tsv", "AXES.md", "ELEMENTS.md", "READINGS.md", "plot.svg", "QA.md"):
        check(os.path.exists(os.path.join(out, f)), f"{f} missing")
    data = open(os.path.join(out, "DATA.tsv"), encoding="utf-8").read()
    rows = [l for l in data.splitlines() if l]
    check(len(rows) == 9, f"DATA.tsv has {len(rows)} rows, want a header + 8 points")
    check("mV" in data and "SD" not in data, "the unit column is wrong")
    check("4.1" in data, "the extracted value lost its precision")
    axes_md = open(os.path.join(out, "AXES.md"), encoding="utf-8").read()
    check("| ax2 | y | residual | mV | linear |" in axes_md, "AXES.md is wrong")
    check("**no**" in axes_md, "the non-zero baseline of the x axis is not flagged")
    read = open(os.path.join(out, "READINGS.md"), encoding="utf-8").read()
    check("`direct`" in read and "`inference`" in read and "`undetermined`" in read,
          "the three reading kinds are not labelled")
    check("what is missing" in read, "the undetermined reading does not say what is missing")
    svg = open(os.path.join(out, "plot.svg"), encoding="utf-8").read()
    check("<svg" in svg and "<circle" in svg and "</svg>" in svg, "the SVG is malformed")
    check("two-point correction" in svg, "the legend is not in the re-plot")

    # ---- damages ------------------------------------------------------- #
    for name, (fn, expect) in make_demo.DAMAGE.items():
        d = os.path.join(tmp, "bad_" + name)
        os.makedirs(d, exist_ok=True)
        dump(os.path.join(d, "figure.json"), make_demo.damage(fn))
        rc, _ = run(["check", d])
        got = load(os.path.join(d, "figure-qa.json"))["summary"]["overall"]
        caught = rc != 0 and got == expect
        print(f"damage {name:<28} caught: {'yes' if caught else 'NO'} ({got}, want {expect})")
        check(caught, f"damage {name} gave {got}, wanted {expect}")

    if fails:
        print("\nEXAMPLE FAILED")
        for f in fails:
            print("  - " + f)
        return 1
    print(f"\nEXAMPLE OK  axes={s['axes']} series={s['series']} points={s['points']} "
          f"readings={s['direct']}d/{s['inference']}i/{s['undetermined']}u "
          f"verdict={s['overall']}")
    print(f"artifacts: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
