# Known limitations

Visible at run time: `figure-qa.json` (`problems`), `AXES.md`, `QA.md`,
`result.json` → `uncertainty`.

## What is not done

| not done | consequence |
|---|---|
| **no pixel reading or OCR** | the pixels come from the caller; the skill checks that the declared value agrees with the declared pixel position, not that either matches the file |
| no curve fitting beyond a least-squares slope helper | a trend claim is only checked for its kind, not fitted |
| no unit conversion | `mV` and `V` are flagged as missing units, not converted |
| no check that the caption matches the data | the caption is required, not verified |

## Axes

* The tick arithmetic requires `(max − min)` to be a whole number of `spacing` steps. Charts
  whose labelled range is not a whole number of ticks (a truncated axis ending mid-tick) are
  reported even though they are legitimate.
* Only `linear` and `log` are supported; a symlog, a categorical axis or a broken axis has to be
  described as linear with a note.
* A second y axis is just another `y` entry; nothing checks that the two are aligned or that a
  series uses the right one beyond the declared `y_axis`.

## Elements

* The peak rule allows a 10% deviation from the nearest point; a peak that is a genuine
  interpolation between points may be reported.
* Error bars are checked for presence and ordering (`low ≤ y ≤ high`), not for their magnitude:
  a symmetric ±0.1 SD on a noisy series passes.
* `n` is checked for presence, not plausibility.
* Panel ids are checked against `meta.panels`, but nothing verifies the panel letters on the
  image.

## The pixel layer

* The calibration is only as good as the two pairs: a wrong pair moves every point together,
  so all points can agree with a wrong axis.
* Point-level check tolerance is 1.5% of the axis span (2% on a log axis); a genuinely
  imprecise reading can sit just inside it.
* Nothing reads the image file. A `px` value invented by the caller is checked only against
  the other numbers in the same file.
* Anti-aliased marker centres, error-bar caps and multi-panel offset axes all shift the true
  pixel, and every one of those shifts counts as a reading error.

## Claims

* The difference vocabulary is a finite list of English and Chinese words. `outperforms`,
  `exceeds` and `优于` are in it; `is appreciably above` is not.
* A difference between *more than two* series cannot be checked: the rule needs a marker that
  names exactly two.
* The "linear on a log axis" rule fires only when the reading contains one of `linear`,
  `proportional`, `线性`, `正比`.
* `inference` readings are only required to cite a series; nothing checks that the inference is
  a reasonable one.

## Precision and export

* The decimals are a single global rule (spacing decimals + 1). A chart with a 20 K spacing is
  exported with one decimal even though the original probably had none.
* `plot.svg` is a line/scatter re-draw; bars, box plots and spectra are drawn as their points,
  and log axes are plotted as their log10 transform without labelled ticks.

## Scale

* Dozens of series and thousands of points run instantly; the SVG grows linearly.
