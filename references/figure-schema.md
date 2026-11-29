# figure.json — fields, rules and exports

## `meta{}`

| field | type | req | meaning |
|-|-|-|-|
| `figure_id` | string | ✔ | `Figure 1`, `图 2` — the handle used in the text |
| `caption` | string | ✔ | the caption; without it the reading cannot be tied to the figure |
| `panels[]` | string[] | ✔ | the sub-panel letters that exist |

## `axes[]`

| field | type | req | meaning |
|-|-|-|-|
| `id` | string | ✔ | `ax1`, … |
| `role` | string | ✔ | `x` or `y` (a second y axis is a second entry with role `y`) |
| `label` | string | ✔ | what is plotted |
| `unit` | string | ✔ | `mV`, `K`, `%` — the classic mV/V error is caught here |
| `scale` | string | ✔ | `linear` or `log` |
| `min`, `max` | number | ✔ | the axis range |
| `spacing` | number | ✔ | the tick spacing; `(max − min) / spacing` must be a whole number |
| `zero_baseline` | bool | | false means the axis is truncated — worth saying for a bar chart |

## The optional pixel layer

An axis may carry a calibration, and a point may carry its pixel position:

```jsonc
{"id": "ax1", "role": "x", ..., 
 "calibration": {"pairs": [[44, 280], [404, 340]],
                 "note": "left spine x=44 at 280 K, right x=404 at 340 K"}}

{"x": 300, "y": 3.6, "px": [164, 101.6], "low": 3.4, "high": 3.8}
```

`pairs` states that a known axis value sits at a known pixel coordinate. Two pairs fix the
mapping; a third lets the spacing be checked. The verifier then:

* requires the pairs to move monotonically and not repeat a pixel or a value;
* requires the covered values to span the declared `min`–`max` (within 1%);
* on a log axis, rejects non-positive values and a non-log-spaced set of pairs;
* inverts the mapping for every point that carries `px` and compares the result with the
  declared value — a disagreement is `pixel_mismatch`.

This is not OCR. The pixels come from the caller (anyone can read two tick positions); what
the tool adds is the arithmetic that ties a value to its position, so a plausible-looking but
misread number is caught.

## `series[]`

| field | type | req | meaning |
|-|-|-|-|
| `id` | string | ✔ | `s1`, … |
| `panel` | string | ✔ | a declared panel |
| `legend` | string | ✔ | the legend label |
| `kind` | string | ✔ | `line` `scatter` `bar` `spectrum` `box` |
| `x_axis`, `y_axis` | string | | axis ids; defaults to the first `x`/`y` axis |
| `errorbar` | string | ✔ | `sd` `sem` `ci` `none` |
| `n` | int | ✔ when `errorbar != none` | the sample size behind the error bar |
| `points[]` | array | ✔ | `{x, y, low?, high?}` |

Every point must lie inside both axes; on a `log` axis it must be positive; `low ≤ y ≤ high`.

## `peaks[]`

| field | type | req | meaning |
|-|-|-|-|
| `id` | string | ✔ | `pk1`, … |
| `series` | string | ✔ | the series the peak belongs to |
| `x`, `y` | number | ✔ | the position; `y` must be near an actual point (within 10% of the series span) |
| `label` | string | ✔ | e.g. "largest residual, 280 K" |

## `significance[]`

| field | type | req | meaning |
|-|-|-|-|
| `id` | string | ✔ | `sg1`, … |
| `panel` | string | ✔ | must match the panel of both series |
| `between[]` | string[2] | ✔ | exactly two series |
| `marker` | string | ✔ | the symbol and, if stated, the test |

## `readings[]` — the prose about the figure

| field | type | req | meaning |
|-|-|-|-|
| `id` | string | ✔ | `r1`, … |
| `text` | string | ✔ | the statement |
| `kind` | string | ✔ | `direct` · `inference` · `undetermined` |
| `series[]` | string[] | ✔ (except `undetermined`) | the series it rests on |
| `numbers[]` | string[] | for `direct` | the values quoted; each must exist in the cited series |
| `missing` | string | ✔ for `undetermined` | what the figure cannot settle (≥8 characters) |

A reading that says *higher / lower / larger / difference / significant* must cite a pair of
series covered by a `significance` marker. A `direct` reading on a `log` axis may not call the
relation linear or proportional.

## Precision

The decimals in `DATA.tsv` come from the tick spacing: one more decimal than the spacing needs.
Spacing 20 → one decimal (`280.0`), spacing 1 → one decimal (`4.1`), spacing 0.5 → two.

## Checks and verdicts

| verdict | triggered by |
|-|-|-|
| `misread_axes` | an unknown scale; a missing unit; a non-numeric min/max/spacing; max not above min; a span that is not a whole number of steps; a log axis with a non-positive bound or value; a point outside its axes |
| `incomplete_extraction` | no legend; an unknown kind; an unknown error bar; error bars without an `n`; no points; an undeclared panel; `low` above or `high` below the value; a peak off the series, outside the range or without a label; a significance marker that is not exactly two series, crosses panels, or has no marker |
| `unsupported_claim` | an unknown reading kind; no series cited; a `direct` value that is in none of the cited series; a difference claim without a significance marker; a linear reading of a log axis; an `undetermined` reading that does not say what is missing |
| `unexportable` | a missing axis label, caption or readings; a series whose y axis has no unit |
| `pass` | none of the above |

## Exports

| file | content |
|-|-|
| `DATA.tsv` | `series, legend, kind, panel, x, x_unit, y, y_unit, low, high, errorbar, n` — one row per point, precision from the tick spacing |
| `AXES.md` | every axis with its unit, scale, range, spacing, decimals and whether the baseline is truncated |
| `ELEMENTS.md` | the series table, the peaks and the significance markers |
| `READINGS.md` | each reading labelled `direct` / `inference` / `undetermined`, with what it cites and what is missing |
| `plot.svg` | the figure **re-drawn from the extracted numbers** on the declared axes |
| `QA.md` / `figure-qa.json` | verdict, counts, precision table, fix list |
