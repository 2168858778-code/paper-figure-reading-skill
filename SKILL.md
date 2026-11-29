---
name: weekly-skill
description: >-
  Read a scientific figure into structured data and check that the reading is honest: every
  axis declares its scale, unit, range and tick spacing and the arithmetic must agree (so a
  log axis read as linear, or mV read as V, is a defect), every series declares its legend, its
  error-bar type and its n, every peak must sit on a real point of its series, every
  significance marker must compare two series in the same panel, a `direct` reading may only
  quote values that exist in the data it cites, a claim about a difference needs a significance
  marker, and an `undetermined` reading must say what is missing. Exports a data table whose
  precision comes from the tick spacing, the readings with their kind, and an SVG re-plot
  regenerated from the extracted numbers. Use when a task asks to digitise a chart, extract
  values from a figure, or check a reading of one. 中文场景：科研图表解析、柱状图/折线图读数、
  坐标轴与刻度、误差线含义、峰位峰强、显著性标记、子图对应、结构化数据导出。
---

# 科研图表解析：读得准，提得全，讲得清，交得出

| 题目要求 | 这个 skill 怎么保证 |
|---|---|
| **读得准** | 每个轴必须声明 `scale`/`unit`/`min`/`max`/`spacing`，且 **min→max 必须是 spacing 的整数倍**；对数轴不许有非正值；每个点必须落在轴范围内；读数若把对数轴说成"线性/正比"→ 判错 |
| **提得全** | 每条曲线必须有图例、类型、误差棒类型与 `n`（有误差棒却无 n 判错）；峰必须落在该系列的真实点上（y 偏差超过该系列跨度的 10% 判错）；显著性标记必须比较**同一子图的两条系列**；子图编号必须已声明 |
| **讲得清** | 每条读数必须标 `direct`/`inference`/`undetermined`；**`direct` 引用的数值必须在所引系列里真实存在**；说"有差异/更高/显著"必须有显著性标记；`undetermined` 必须写清缺什么 |
| **交得出** | 导出 `DATA.tsv`（带单位、`n`、误差范围），**小数位由刻度间距决定**（刻度 20 → 1 位，刻度 0.5 → 2 位）；导出 `plot.svg`——**用抽出来的数重画**，画错了肉眼可见 |

## 它做什么，不做什么

它**不替你识别像素**。你填 `figure.json`（轴、系列与数据点、误差、峰、显著性、读数），它：

1. 校验上面四件事；
2. 输出 `DATA.tsv`（结构化数据）、`AXES.md`（轴表 + 小数位）、`ELEMENTS.md`（系列/峰/显著性清单）、`READINGS.md`（三类读数）、`plot.svg`（**重画图**，用于核对读取路径）、`QA.md`。

## 依赖

Python 3.9+，标准库，无模型、无网络。

## 五分钟流程

```bash
python3 "$SKILL_DIR/scripts/fig.py" init -o work/ --figure-id "Figure 1" --caption "..."
#  ... 填 work/figure.json ...
python3 "$SKILL_DIR/scripts/fig.py" check  work/
python3 "$SKILL_DIR/scripts/fig.py" export work/
python3 "$SKILL_DIR/scripts/fig.py" data work/       # 直接看数据表
```

Case 目录：

```bash
python3 "$SKILL_DIR/scripts/run_case.py" prepare --input /input --output /app/output
python3 "$SKILL_DIR/scripts/run_case.py" finish  --output /app/output
python3 "$SKILL_DIR/scripts/run_case.py" set data_table=... --cite s1 --output /app/output
python3 "$SKILL_DIR/scripts/run_case.py" check   --output /app/output
```

## figure.json

```jsonc
{
  "meta": {"figure_id": "Figure 1",
           "caption": "Residual after two-point correction (n = 3, mean ± SD).",
           "panels": ["a"]},
  "axes": [
    {"id": "ax1", "role": "x", "label": "temperature", "unit": "K", "scale": "linear",
     "min": 280, "max": 340, "spacing": 20, "zero_baseline": false},
    {"id": "ax2", "role": "y", "label": "residual", "unit": "mV", "scale": "linear",
     "min": 0, "max": 5, "spacing": 1, "zero_baseline": true}
  ],
  "series": [{"id": "s1", "panel": "a", "legend": "two-point correction", "kind": "line",
              "x_axis": "ax1", "y_axis": "ax2", "errorbar": "sd", "n": 3,
              "points": [{"x": 280, "y": 4.1, "low": 3.9, "high": 4.3}]}],
  "peaks": [{"id": "pk1", "series": "s1", "x": 280, "y": 4.1, "label": "largest residual"}],
  "significance": [{"id": "sg1", "panel": "a", "between": ["s1", "s2"],
                    "marker": "* (p < 0.05, paired t-test)"}],
  "readings": [{"id": "r1", "text": "...", "kind": "direct", "series": ["s1"],
                "numbers": ["4.1", "3.2"], "missing": ""}]
}
```

轴类型：`linear` `log`。系列类型：`line` `scatter` `bar` `spectrum` `box`。
误差棒：`sd` `sem` `ci` `none`。读数类型：`direct` `inference` `undetermined`。
字段字典见 `references/figure-schema.md`。

## 设计取舍

1. **刻度算术是硬的。** `max - min` 不是 `spacing` 的整数倍，说明刻度读数本身错了——这是"读得准"里最容易被忽略、又最容易判的一条。
2. **小数位由刻度决定。** 刻度 20 K 读出 280.0 K 是自欺，刻度 1 mV 读出 4.1 mV 才合理；精度不应该是写作者的口味。
3. **`direct` 不许引用不存在的数据。** "从图上读到 9.9 mV"而这系列最大值是 4.7，那是编的。
4. **说有差异必须有显著性标记。** 这是"讲得清"最锋利的一条，也是审稿人第一眼看的地方。
5. **重画图是核对手段。** 用抽出来的数重画一张 SVG，读数错了图就塌了——比任何文字描述都直接。
6. **检查器对自己做测试**：14 类破坏必须各自被抓。

## 限制

* **不做像素识别/OCR**：数值由你（或上游工具）读入；本 skill 校验读得对不对、讲得对不对。
* 误差棒只校验"有类型 + 有 n + low/high 不穿越均值"，不校验它是 SD 还是 SEM 的实际数值。
* 显著性只用"有没有标记 + 是否同子图 + 是否两系列"，不校验检验方法本身。
* 双轴图按两条独立轴处理，不检验两轴的对应关系。
* 重画图是 SVG 折线/散点，不做箱线图与显微图标尺。

## 出错怎么办

| 症状 | 原因 | 处理 |
|-|-|-|
| `misread_axes` | 刻度算术不符 / 点超范围 / 对数轴有非正值 / 轴缺单位 | 按点名改轴或改点 |
| `incomplete_extraction` | 缺图例/误差棒类型/n / 峰不在系列上 / 显著性跨子图 | 补齐元素 |
| `unsupported_claim` | 直接读数引用了不存在的值 / 说有差异无标记 / 对数轴当线性 | 改读数或补标记 |
| `unexportable` | 缺轴标签/图注/读数 | 补齐后才能导出 |

## 最小示例

```bash
$ python3 "$SKILL_DIR/scripts/fig.py" check work/
OK overall=pass axes=2 series=2 points=8 peaks=1 sig=1 readings=1d/1i/1u log=0

$ python3 examples/run_example.py
EXAMPLE OK  axes=2 series=2 points=8 readings=1d/1i/1u verdict=pass
```

*(示意输出 —— 来自 `examples/` 的样本，不是评测案例。)* 完整闭环（含 14 类破坏注入）：
`python3 examples/run_example.py`。

更多：`references/figure-schema.md`、`references/method.md`、
`references/limitations.md`、`references/troubleshooting.md`。
