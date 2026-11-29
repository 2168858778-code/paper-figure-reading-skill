# 科研图表解析 — read the axes, extract every element, claim only what is there

**Challenge:** `challenge-f35e4ca5` — 阅读02｜科研图表解析
**Entry point:** [`SKILL.md`](SKILL.md)

A figure read into structured data and checked: the axes must be arithmetically consistent (so a
log axis read as linear, or mV read as V, is a defect), every series declares its legend, error
bar and n, every peak sits on a real point, a difference claim needs a significance marker, and
a `direct` reading may only quote values that exist. Exports a data table whose precision comes
from the tick spacing plus an SVG re-plot.

## Quick start

```bash
python3 scripts/fig.py init -o work/ --figure-id "Figure 1" --caption "..."
#  ... fill work/figure.json ...
python3 scripts/fig.py check  work/
python3 scripts/fig.py export work/     # DATA.tsv / AXES.md / ELEMENTS.md / READINGS.md / plot.svg
python3 scripts/fig.py data work/       # print the table

python3 examples/run_example.py         # fixture + 14 injected damages
```

Case directory:

```bash
python3 scripts/run_case.py prepare --input /input --output /app/output
python3 scripts/run_case.py finish  --output /app/output
python3 scripts/run_case.py set data_table=见 DATA.tsv --cite s1 --output /app/output
python3 scripts/run_case.py check   --output /app/output
```

## Layout

| path | what |
|-|-|
| `SKILL.md` | the contract: the four checks, the schema, limits |
| `scripts/fig.py` | CLI: `init`, `check`, `export`, `data`, `selftest` |
| `scripts/run_case.py` | case runner: `prepare`, `finish`, `set`, `check` |
| `scripts/figkit/model.py` | axes, series, peaks, significance, readings; precision from spacing |
| `scripts/figkit/verify_fig.py` | axis arithmetic, element completeness, claim support |
| `scripts/figkit/render_fig.py` | DATA.tsv, AXES.md, ELEMENTS.md, READINGS.md, **plot.svg** |
| `references/figure-schema.md` | every field, the precision rule, the verdicts |
| `references/method.md` | why these rules, and the two set by a failure |
| `references/limitations.md` · `references/troubleshooting.md` | what is not done · symptom → action |
| `examples/make_demo.py` | one panel, two series with SD bars, a peak, a marker, 14 damages |
| `examples/run_example.py` | the regression gate |

## Measured, not asserted

| what | result |
|-|-|
| Fixture (2 axes with units, 2 series × 4 points with SD error bars and n = 3, 1 peak, 1 significance marker, readings 1 direct / 1 inference / 1 undetermined) | **pass** |
| 14 injected damages (point outside the axis, log axis with a non-positive bound, axis without a unit, tick arithmetic, series without a legend, error bars without n, peak off the series, significance crossing panels, undetermined without a gap, a direct reading quoting a value that is not there, a difference without a marker, a linear reading of a log axis, no caption, no readings) | **14/14 caught**, each with its intended verdict |
| `fig.py selftest` | **15/15** — 14 verdicts, a clean figure, the renderers |
| Exports | `DATA.tsv` header + 8 rows with units and precision; `AXES.md` flagging the truncated x baseline; `READINGS.md` labelling all three kinds; `plot.svg` with 8 circles and the legend |

## The four questions

* **读得准 — axes.** `(max − min) / spacing` must be a whole number, every axis has a unit, a
  log axis rejects non-positive values, and every point lies inside its axes. A direct reading on
  a log axis may not call the relation linear.
* **提得全 — elements.** Legend, kind, error-bar type and `n` on every series; error bars demand
  an `n`; peaks must sit within 10% of a real point; a significance marker names exactly two
  series in the same panel.
* **讲得清 — claims.** Each reading declares `direct` / `inference` / `undetermined`; a direct
  reading's numbers must exist in the cited series; a difference claim needs a marker; an
  undetermined reading must say what is missing.
* **交得出 — export.** `DATA.tsv` with units and precision derived from the tick spacing, plus
  `plot.svg` re-drawn from the extracted numbers — the reading path a reviewer can follow.

## Design decisions worth arguing about

1. **The axis is arithmetic.** One division (`span / spacing`) catches most "read approximately"
   errors, and it costs nothing.
2. **The `n` is required with error bars.** "Mean ± SD" without an n cannot be reused.
3. **A difference needs a marker.** The rule a referee applies first, and the one a generated
   sentence drops most easily.
4. **Precision is derived from the ticks**, not chosen by the writer: one decimal more than the
   spacing needs.
5. **The re-plot is the audit.** A table is checkable row by row, a re-draw at a glance; a misread
   value shows up in both.
6. **The checker is tested against itself.** Two rules it got wrong during bring-up are recorded
   in `references/method.md` §7.

## Requirements

Python 3.9+, standard library only. No model, no network, no OCR. Verified: Python 3.12.14,
Windows 11.

---

## Repository

Public: <https://github.com/2168858778-code/paper-figure-reading-skill>

## Change log

* `1.1.0` — **pixel calibration**: an axis may declare `calibration.pairs` (`[pixel, value]`)
  and a point may declare `px`; the verifier inverts the mapping and reports
  `pixel_mismatch` when the value and the position disagree, when the pairs do not span the
  declared range, when they are not monotone, or when a log axis is calibrated on a non-log
  spacing. The self-test grew three pixel cases and the example six.

* `1.0.0` — axis arithmetic with units and log rules, element completeness including peaks and
  significance panels, three-kind readings with number verification, precision from tick spacing,
  a data table and an SVG re-plot, a fixture with 14 damages, a 15-case self-test.
* fixes during bring-up: the log-scale mutation also broke the tick arithmetic, so the *reading*
  rule was never exercised (the mutation was corrected); the precision rule initially used the
  spacing's own decimals, which truncated `4.1` to `4` on a 1 mV axis.
