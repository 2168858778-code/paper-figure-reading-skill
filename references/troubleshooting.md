# Troubleshooting: symptom → cause → action

## Setup

**`check` says `no figure.json`** — run `fig.py init -o work/ --figure-id "Figure 1"
--caption "..."` (or `run_case.py prepare`), then fill the axes and series.

**The precision looks wrong in `DATA.tsv`** — decimals are `spacing` decimals + 1. A spacing of
20 gives one decimal, a spacing of 0.5 gives two. Change `spacing` if the axis really is finer.

## The verdict

**`misread_axes`**
* `ax1: 60 between min and max is not a whole number of 7 steps` → the range or the spacing is
  misread; a real axis has ticks at both ends.
* `ax1: no unit -- mV read as V is the classic error` → add the unit.
* `ax1: a log axis cannot start at 0` → set a positive bound, or the axis is not log.
* `s1: y=9.9 lies outside ax2 [0, 5]` → the point was read from another series or another panel.
* `s1: x=0.5 cannot sit on the log axis ax1` → a non-positive value on a log axis.

**`incomplete_extraction`**
* `no legend label` → every series needs its legend text.
* `shows sd error bars but declares no n` → add `n`.
* `peak pk1: y=2.0 is not on any point of s1` → the peak was taken from the wrong point, or it
  is an interpolated maximum (allowed within 10% of the series span).
* `sg1: compares series in different panels ('a' vs 'b')` → a marker cannot cross panels.
* `significance_cross_panel`-style errors also fire when the marker's declared panel disagrees
  with its series' panel.

**`unsupported_claim`**
* `direct reads '9.9' but no cited series contains that value` → the number is not on the chart.
* `claims a difference between s1 and s2 with no significance marker` → either add the marker or
  soften the sentence to a description.
* `reads s1 as linear but its x axis ax1 is log` → the sentence misreads the scale.
* `undetermined readings must say what is missing` → name the measurement that would settle it.

**`unexportable`** — a missing axis label, caption or readings, or a series whose y axis has no
unit. Each of these makes the extracted table unusable downstream.

## Rendering

**`plot.svg` shows a point off the canvas** — that is the check working: the value is outside the
declared axis range and the verdict says so.

**`AXES.md` marks a `**no**` baseline** — the axis does not start at zero. For a bar chart that
exaggerates the differences, so it is worth a sentence in the reading.

**`READINGS.md` has no `what is missing` line** — that reading is not `undetermined`, or it is
missing the field and the verdict reports it.

## Workflow

**`finish` says `verdict pass` but contract fields are empty** — `finish` fills the figure
metrics; the contract fields are yours: `run_case.py set data_table=见 DATA.tsv --cite s1`.

**`run_case.py check` fails while `fig.py check` passes** — `result.json` is stale; run `finish`
again, then `set`.

**I added a series and the significance check complains** — a marker must name exactly two
series; adding a third series needs either another marker or no difference claim.

## Still stuck

1. `fig.py selftest` — if this fails, the environment is broken.
2. `fig.py data OUT` — print the table and compare against the figure by eye.
3. `python3 -c "import json;q=json.load(open('figure-qa.json'));print(q['summary'])"`.
