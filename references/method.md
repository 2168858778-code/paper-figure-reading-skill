# How it works, and why each rule is what it is

## 1. The axis is arithmetic, not a label

An axis declares `min`, `max` and `spacing`. If `(max − min) / spacing` is not a whole number,
the declared reading of the ticks is wrong — either the range is misread or the spacing is. That
single division catches a large share of "the axis was read approximately", and it costs
nothing. The unit is required on every axis because `mV` and `V` are the same shape of number
with a factor of a thousand between them, and a chart gives no hint which was meant.

A log axis additionally may not carry a non-positive bound or value, which is the mechanical
version of "不把对数轴当线性轴". The reading-level rule is the complement: a `direct` reading on
a log axis may not call the relation linear or proportional.

## 2. Every element must be declared

A series has a legend, a kind, an error-bar type and an `n`. The `n` is required exactly when
error bars are drawn, because "mean ± SD" without an n is a figure nobody can reuse. A peak must
sit on a real point of its series (within 10% of that series' span), and a significance marker
must name exactly two series in the same panel — a star that compares sub-panel `a` with
sub-panel `b` is the "跨子图错配" the brief names.

## 3. Direct / inference / undetermined

The brief asks the reading to separate what is directly readable from what is inferred from what
cannot be decided. Making `kind` a required field is the only way that distinction survives into
the output: a summary paragraph always drifts toward "inference presented as direct". Two rules
make the field do work:

* a `direct` reading's `numbers` must exist in the cited series — if the chart's maximum is
  4.7 mV, "the value is 9.9 mV" is invented, not read;
* an `undetermined` reading must say what is missing (≥8 characters), so it cannot be used as a
  silent placeholder.

## 4. A difference needs a marker

"Higher", "lower", "significant", "更大" — a claim about a difference between two series must be
covered by a significance marker in the same panel. This is the rule a referee applies first and
the one a language model drops most easily, because the sentence *sounds* like a reading.

## 5. Precision is derived, not chosen

Decimals come from the tick spacing: one more than the spacing needs. A 20 K spacing justifies
`280.0`; a 1 mV spacing justifies `4.1`; a 0.5 spacing justifies two decimals. This is why
`DATA.tsv` can be trusted: the precision column in `AXES.md` shows the derivation.

## 6. The re-plot is the audit

`plot.svg` is regenerated from the extracted numbers on the declared axes. If a value was
misread, the re-plot shows it — an out-of-range point, a series that should be flat but is not,
a peak that does not look like a peak. A rendered table is checkable row by row; a re-plot is
checkable at a glance, and the two together are what "可复核的读取路径" means in practice.

## 7. Rules set by a failure

1. **The tick arithmetic rejected the log-scale mutation before the reading did.** Setting a log
   axis with `min = 0` also broke the span/spacing division, so `misread_axes` fired first. The
   mutation was corrected (a valid log range) so the *reading* rule was exercised; both are real
   defects and the ordering — axes before claims — is deliberate, because a wrong axis invalidates
   every reading on it.
2. **The precision rule was initially "decimals of the spacing"**, which gave zero decimals for a
   1 mV spacing and truncated `4.1` to `4`. The convention that a reader can interpolate to about
   a tenth of the smallest tick makes it "spacing decimals + 1", and the fixture exposed it
   immediately.

## 8. What is not measured, on purpose

Whether the pixels really contain those numbers. The tool proves the declared reading is
internally consistent, arithmetically possible on the declared axes, complete in its elements,
and that its prose says no more than the data supports. Judgement about the *image* stays with
the reader — and the re-plot is the bridge between the two.
