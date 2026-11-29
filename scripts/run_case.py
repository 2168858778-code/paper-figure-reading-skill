#!/usr/bin/env python3
"""run_case -- a case directory (case.json + task.md) -> an extracted figure reading.

    python3 run_case.py prepare   # scaffold figure.json
    python3 run_case.py finish    # check, export, fill result.json
    python3 run_case.py set FIELD=VALUE
    python3 run_case.py check     # verify result.json against the contract
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CLI = os.path.join(HERE, "fig.py")
DEFAULT_INPUTS = ["/input", "./input", "./case"]
FIELD_KEYS = ["output_contract", "outputContract", "expected_output", "expectedOutput",
              "output_schema", "outputSchema", "deliverables", "required_fields",
              "requiredFields", "answers", "fields"]
TASK_KEYS = ["task", "prompt", "question", "instruction", "instructions", "request",
             "task_text", "taskText", "description"]
ID_KEYS = ["case_id", "caseId", "id", "slug", "name", "case"]


def cli(*args: str) -> tuple[int, str]:
    r = subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _load(p):
    with open(p, encoding="utf-8-sig") as fh:
        return json.load(fh)


def _dump(p, o):
    with open(p, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(o, fh, ensure_ascii=False, indent=1)


def find_dir(cands, explicit):
    if explicit:
        return explicit if os.path.isdir(explicit) else None
    for c in cands:
        if os.path.isdir(c):
            return c
    return None


def load_case(indir):
    if not indir:
        return {}
    for name in ("case.json", "input.json", "task.json"):
        p = os.path.join(indir, name)
        if os.path.exists(p):
            try:
                return _load(p) or {}
            except Exception as exc:
                print(f"WARN unreadable {p}: {exc}", file=sys.stderr)
    return {}


def pick(d, keys):
    for k in keys:
        if k in d and d[k] not in (None, "", [], {}):
            return d[k]
    return None


def contract_fields(case):
    raw = pick(case, FIELD_KEYS)
    out = []
    if raw is None:
        return out
    items = raw
    if isinstance(raw, dict):
        inner = pick(raw, ["fields", "properties", "required", "items"])
        items = inner if isinstance(inner, list) else list(raw.keys())
    if isinstance(items, list):
        for it in items:
            if isinstance(it, str):
                out.append({"name": it})
            elif isinstance(it, dict) and (it.get("name") or it.get("id")):
                out.append({"name": str(it.get("name") or it.get("id")),
                            "description": it.get("description")})
    return out


def task_text(indir, case):
    t = pick(case, TASK_KEYS)
    parts = [t] if isinstance(t, str) else (list(t) if isinstance(t, list) else [])
    if indir:
        for name in ("task.md", "prompt.md", "TASK.md"):
            p = os.path.join(indir, name)
            if os.path.exists(p):
                with open(p, encoding="utf-8-sig") as fh:
                    parts.append(fh.read())
    return "\n\n".join(dict.fromkeys(p for p in parts if isinstance(p, str) and p)).strip()


def cmd_prepare(a):
    indir = find_dir(DEFAULT_INPUTS, a.input)
    outdir = a.output or os.environ.get("CASE_OUTPUT_DIR") or "./output"
    os.makedirs(outdir, exist_ok=True)
    case = load_case(indir)
    cid = pick(case, ID_KEYS) or (os.path.basename(os.path.abspath(indir)) if indir else "case")
    task = task_text(indir, case)
    fields = contract_fields(case)
    result = {
        "case_id": str(cid), "status": "cannot_answer", "status_reason": "",
        "input": {"input_dir": os.path.abspath(indir) if indir else None,
                  "case_json": "loaded" if case else "absent", "task_chars": len(task),
                  "contract_fields": [f["name"] for f in fields]},
        "result": {f["name"]: None for f in fields},
        "figure": None, "evidence": {}, "artifacts": {},
        "sources": [], "uncertainty": [],
        "change_log": [{"step": "prepare", "note": "scaffold figure.json"}],
    }
    args = ["init", "-o", outdir]
    cap = pick(case, ["caption", "title", "figure_caption"]) or ""
    if cap:
        args += ["--caption", str(cap)]
    fid = pick(case, ["figure_id", "figureId"]) or ""
    if fid:
        args += ["--figure-id", str(fid)]
    rc, out = cli(*args)
    print(out.strip())
    result["status"] = "partial"
    result["status_reason"] = ("figure.json scaffolded. Fill the axes, the series with their "
                              "error bars and n, the peaks, the significance markers and the "
                              "readings, then `finish`.")
    _write(outdir, result, task)
    print(f"\nCASE {cid} status=partial")
    print(f"OUTPUT {os.path.abspath(outdir)}")
    print(f"NEXT  fill {os.path.join(outdir, 'figure.json')}, then: run_case.py finish")
    return 0


def cmd_finish(a):
    outdir = a.output or os.environ.get("CASE_OUTPUT_DIR") or "./output"
    p = os.path.join(outdir, "result.json")
    if not os.path.exists(p):
        print(f"ERROR no result.json in {outdir}", file=sys.stderr)
        return 2
    result = _load(p)
    rc, out = cli("check", outdir)
    print(out.strip())
    cli("export", outdir)
    qa_p = os.path.join(outdir, "figure-qa.json")
    qa = _load(qa_p) if os.path.exists(qa_p) else {}
    s = qa.get("summary") or {}
    result["figure"] = {k: s.get(k) for k in
                        ("overall", "axes", "series", "points", "peaks", "significance",
                         "readings", "direct", "inference", "undetermined", "log_axes")}
    result["artifacts"] = {
        "data": os.path.join(outdir, "DATA.tsv"),
        "axes_md": os.path.join(outdir, "AXES.md"),
        "elements": os.path.join(outdir, "ELEMENTS.md"),
        "readings": os.path.join(outdir, "READINGS.md"),
        "plot": os.path.join(outdir, "plot.svg"),
        "qa_md": os.path.join(outdir, "QA.md"),
        "qa": qa_p,
    }
    for kind, items in (qa.get("problems") or {}).items():
        for it in items[:20]:
            result["uncertainty"].append({"code": kind, "detail": it})
    ok = s.get("overall") == "pass"
    empty = [k for k, v in (result.get("result") or {}).items() if v is None]
    result["status"] = "success" if (ok and not empty) else "partial"
    result["status_reason"] = (
        f"{s.get('series')} series, {s.get('points')} points, {s.get('peaks')} peak(s), "
        f"{s.get('significance')} significance marker(s), readings "
        f"{s.get('direct')}d/{s.get('inference')}i/{s.get('undetermined')}u"
        if (ok and not empty) else
        (f"verdict {s.get('overall')}; " +
         (f"{len(empty)} contract field(s) empty: {empty}" if empty else "see figure-qa.json")))
    result["change_log"].append({"step": "finish", "note": f"status={result['status']}"})
    _write(outdir, result)
    print(f"\nSTATUS {result['status']}  {result['status_reason']}")
    if empty:
        print("CONTRACT FIELDS still empty: " + ", ".join(empty))
    return 0 if result["status"] == "success" else 1


def cmd_set(a):
    outdir = a.output or "./output"
    p = os.path.join(outdir, "result.json")
    if not os.path.exists(p):
        print(f"ERROR no result.json in {outdir}", file=sys.stderr)
        return 2
    result = _load(p)
    n = 0
    for pair in a.pairs:
        if "=" not in pair:
            continue
        k, v = pair.split("=", 1)
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        result.setdefault("result", {})[k] = v
        result.setdefault("evidence", {})[k] = [
            {"ref": c, "resolved": bool(re.match(r"^(?:ax|s|pk|sg|r)\d+$", c))}
            for c in (a.cite or [])]
        n += 1
    fields = result.get("input", {}).get("contract_fields") or []
    missing = [f for f in fields if result["result"].get(f) is None]
    nok = (result.get("figure") or {}).get("overall") == "pass"
    result["status"] = "success" if (not missing and nok) else "partial"
    result["status_reason"] = ("all contract fields populated" if not missing
                              else f"{len(missing)} field(s) still empty: {missing}")
    result["change_log"].append({"step": "set",
                                 "fields": [x.split("=")[0] for x in a.pairs if "=" in x]})
    _write(outdir, result)
    print(f"OK wrote {n} field(s); status={result['status']}")
    if missing:
        print("STILL EMPTY: " + ", ".join(missing))
    return 0


def cmd_check(a):
    outdir = a.output or "./output"
    p = os.path.join(outdir, "result.json")
    if not os.path.exists(p):
        print(f"ERROR no result.json in {outdir}", file=sys.stderr)
        return 2
    result = _load(p)
    problems = []
    for k in ("case_id", "status", "result", "evidence", "change_log"):
        if k not in result:
            problems.append(f"missing key {k!r}")
    if result.get("status") == "success":
        for f in result.get("input", {}).get("contract_fields") or []:
            if result["result"].get(f) is None:
                problems.append(f"contract field {f!r} empty while status=success")
        fg = result.get("figure") or {}
        if fg.get("overall") != "pass":
            problems.append(f"verdict {fg.get('overall')} while status=success")
        if not fg.get("points"):
            problems.append("no data point was extracted")
    if problems:
        print("CHECK FAILED")
        for x in dict.fromkeys(problems):
            print("  - " + x)
        return 1
    fg = result.get("figure") or {}
    print(f"CHECK OK  case={result['case_id']} status={result['status']} "
          f"verdict={fg.get('overall')} series={fg.get('series')} points={fg.get('points')} "
          f"readings={fg.get('readings')}")
    return 0


def _write(outdir: str, result: dict, task: str = "") -> None:
    os.makedirs(outdir, exist_ok=True)
    _dump(os.path.join(outdir, "result.json"), result)
    if task:
        with open(os.path.join(outdir, "TASK.md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(task)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_case", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--input", default=None); p.add_argument("--output", default=None)
    p.set_defaults(func=cmd_prepare)
    p = sub.add_parser("finish")
    p.add_argument("--output", default=None); p.set_defaults(func=cmd_finish)
    p = sub.add_parser("set")
    p.add_argument("pairs", nargs="+"); p.add_argument("--cite", action="append", default=[])
    p.add_argument("--output", default=None); p.set_defaults(func=cmd_set)
    p = sub.add_parser("check")
    p.add_argument("--output", default=None); p.set_defaults(func=cmd_check)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
