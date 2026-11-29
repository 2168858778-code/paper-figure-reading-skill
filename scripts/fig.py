#!/usr/bin/env python3
"""fig -- read a scientific figure into structured data and check the reading.

    init -o OUT                     -> figure.json (the one file you fill)
    check OUT                       -> figure-qa.json (axes, elements, claims, extraction)
    export OUT                      -> DATA.tsv / AXES.md / ELEMENTS.md / READINGS.md / plot.svg
    selftest                        prove the checker catches a log axis read as linear
"""

from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def die(msg: str, code: int = 2) -> None:
    print(f"ERROR {msg}", file=sys.stderr)
    raise SystemExit(code)


def P(out: str) -> dict[str, str]:
    return {"fig": os.path.join(out, "figure.json"),
            "qa": os.path.join(out, "figure-qa.json")}


def load(p: str):
    if not os.path.exists(p):
        die(f"no figure.json at {p}")
    with open(p, encoding="utf-8-sig") as fh:
        return json.load(fh)


def save(p: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(p)) or ".", exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def cmd_init(a) -> int:
    from figkit import model as M
    os.makedirs(a.out, exist_ok=True)
    p = P(a.out)
    doc = M.scaffold(a.caption or "")
    if a.figure_id:
        doc["meta"]["figure_id"] = a.figure_id
    save(p["fig"], doc)
    print(f"OK wrote {p['fig']}")
    print("   fill: axes (scale/unit/ticks), series (legend/errorbar/n/points), peaks, "
          "significance, readings")
    return 0


def cmd_check(a) -> int:
    from figkit import model as M, verify_fig as V
    p = P(a.out)
    doc = M.normalise(load(p["fig"]))
    qa = V.run(doc)
    save(p["qa"], qa)
    s = qa["summary"]
    print(f"OK overall={s['overall']} axes={s['axes']} series={s['series']} "
          f"points={s['points']} peaks={s['peaks']} sig={s['significance']} "
          f"readings={s['direct']}d/{s['inference']}i/{s['undetermined']}u log={s['log_axes']}")
    for kind, items in qa["problems"].items():
        for it in items[:6]:
            print(f"   {kind}: {it}")
    return 0 if s["overall"] == "pass" else 1


def cmd_export(a) -> int:
    from figkit import model as M, render_fig as R, verify_fig as V
    p = P(a.out)
    doc = M.normalise(load(p["fig"]))
    qa = V.run(doc)
    save(p["qa"], qa)
    for k, v in R.write_all(a.out, doc, qa).items():
        print(f"WROTE {k}: {v}")
    print(f"VERDICT {qa['summary']['overall']}")
    return 0 if qa["summary"]["overall"] == "pass" else 1


def cmd_data(a) -> int:
    from figkit import model as M, render_fig as R
    p = P(a.out)
    doc = M.normalise(load(p["fig"]))
    print(R.data_tsv(doc), end="")
    return 0


def cmd_selftest(a) -> int:
    from figkit import model as M, render_fig as R, verify_fig as V
    results = V.selftest()
    bad = [r for r in results if not r["ok"]]
    print(f"{'fault':<30}{'expected':<24}{'got'}")
    for r in results:
        print(f"{r['fault']:<30}{str(r['expected']):<24}{r.get('got')}"
              f"{'' if r['ok'] else '   <-- NO'}")
    try:
        doc = M.normalise(V._good())
        qa = V.run(doc)
        data = R.data_tsv(doc)
        svg = R.plot_svg(doc)
        read = R.readings_md(doc, qa)
        ok = ("4.1" in data and "mV" in data and "<svg" in svg and "<circle" in svg
              and "`direct`" in read)
        print(f"{'render:data+svg+readings':<30}{'all present':<24}"
              f"{'ok' if ok else 'missing'}{'' if ok else '   <-- NO'}")
        if not ok:
            bad.append({"fault": "render"})
    except Exception as exc:                              # noqa: BLE001
        print(f"render failed: {exc}")
        bad.append({"fault": "render"})
    if bad:
        print(f"\nSELFTEST FAILED ({len(bad)})")
        return 1
    print("\nSELFTEST OK (axes read correctly, elements complete, claims supported)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fig", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--caption", default=None)
    p.add_argument("--figure-id", default=None)
    p.set_defaults(func=cmd_init)
    for name, fn in (("check", cmd_check), ("export", cmd_export), ("data", cmd_data)):
        p = sub.add_parser(name)
        p.add_argument("out")
        p.set_defaults(func=fn)
    sub.add_parser("selftest").set_defaults(func=cmd_selftest)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
