---
name: chart-creation
description: Create reusable chart specs, chart data, and final chart assets for investment reports and presentations from canonical model data, outputs.json, and model extracts. Use for report chart generation, deck-native chart preparation, earnings charts, valuation charts, and any workflow needing consistent financial visualizations.
---

# Chart Creation

Use this skill whenever charts or report/deck visuals are generated from model/research data.

## Read first

- `../../references/contracts/chart_spec.schema.json`
- `../../references/style/chart-style-guide.md`
- `../../references/contracts/model-data-contract.md`

## Role boundary

This skill owns chart specs and rendered chart assets. It does not own the deck layout (`html-presentation-author`) or the workbook (`xlsx-author`).

## Inputs

Preferred inputs, in order:

```text
<run>/outputs.json
<run>/data/normalized/model_extracts/
<run>/data/normalized/chart_data.json
<run>/data/normalized/actuals.json
<run>/data/normalized/assumptions.json
<run>/data/normalized/consensus_estimates.json
```

Raw screenshots/exports are evidence only. If using them, normalize or cite them before creating final visuals.

## Outputs

```text
<run>/data/normalized/chart_specs/*.json
<run>/data/normalized/chart_data.json          # optional shared chart dataset
<run>/assets/charts/*.{png,svg,html}           # final used assets only
<run>/assets/charts/chart_index.md
<run>/data/scripts/charts/                     # generation scripts
```

## Default pipeline: spec → renderer → assets

This is the canonical path from data to final chart assets:

```text
canonical data          chart_spec              rendered assets
(outputs.json,   →    chart_specs/*.json   →   assets/charts/*.{png,svg,html}
 model_extracts,                              chart_index.md
 actuals, etc.)
```

1. **Author specs:** Create one `chart_spec` JSON per chart under `<run>/data/normalized/chart_specs/`. Follow the schema and examples in `references/chart_spec.schema.json` and `references/chart_spec_examples.json`.
2. **Render assets:** Run the renderer on the spec directory:

   ```bash
   python .agents/skills/chart-creation/scripts/render_chart_spec.py \
     <run>/data/normalized/chart_specs/ \
     --output-dir <run>/assets/charts/ \
     --formats png,svg,html
   ```

   Render single specs directly:

   ```bash
   python .agents/skills/chart-creation/scripts/render_chart_spec.py \
     <run>/data/normalized/chart_specs/revenue_growth.json \
     --output-dir <run>/assets/charts/ \
     --formats png,svg
   ```

3. **Integrate:** Reference rendered assets in `report.md` (PNG/SVG) or `deck.pptx` (SVG/PNG). For decks using HTML-native charts, embed the SVG directly from the HTML output.
4. **Index:** Write/update `assets/charts/chart_index.md` with title, takeaway, sources, spec path, rendered paths, and intended use.
5. **QA:** Run visual QA from the chart style guide before publishing.

## Workflow steps (detailed)

1. Confirm `outputs.json` and `model_extracts` are current when charts use model numbers.
2. Identify each chart's single takeaway and intended use: report, deck, or both.
3. Write chart specs to `<run>/data/normalized/chart_specs/<id>.json` using the examples and schema as templates.
4. Render via `render_chart_spec.py` — this is the single source of truth for asset generation.
5. Avoid duplicate charts with the same message. Split dense charts rather than cramming.
6. Write/update `chart_index.md` with title, takeaway, sources, spec path, rendered paths, and intended use.
7. Run visual QA from the chart style guide.

## Supported chart types

| chart_type      | Description                          | Key spec fields                              |
|-----------------|--------------------------------------|----------------------------------------------|
| `bar_line`      | Revenue bars + growth line           | `bar_series`, `line_series`, `x_labels`      |
| `stacked_bar`   | Stacked revenue by segment           | `series`, `x_labels`, `show_total_labels`    |
| `line`          | Multi-series line (margins, trends)  | `series`, `x_labels`                         |
| `heatmap`       | DCF sensitivity matrix               | `rows`, `columns`, `values`, `base_case`     |
| `football_field`| Valuation method ranges              | `ranges`, `current_price`, `model_target`    |
| `stock_target`  | Price history + targets              | `price_history`, `current_price`, `model_target`, `consensus_target` |
| `table`         | Metric cards / data table fallback   | `columns`, `rows`                            |

See `references/chart_spec_examples.json` for complete annotated examples of each type.

## Renderer reference

`scripts/render_chart_spec.py` — validates, renders, and emits assets.

- Accepts one `.json` file or a directory (scanned with `--glob`).
- Emits PNG (150 dpi), SVG (vector), and standalone HTML (self-contained with inline SVG).
- Enforces style guide: legend outside plot, actual/estimate distinction (solid vs dashed/hatched), source/path footer, data labels for ≤10 points.
- Uses `Agg` backend; no display required.

## Rules

- Legend outside plot area by default.
- Title/subtitle/legend/source must never overlap.
- Actual vs estimate must be visually clear: solid fill/lines for actuals, dashed/hatched/lighter for estimates; estimate period labels end with `E`.
- Bar/line charts should use direct labels when readable (≤10 data points).
- Stock target charts must include current price, model target, and consensus/Koyfin target when available, with labels and legend entries.
- CapEx/FCF charts should separate FCF and CapEx intensity if one slide/image becomes crowded.
- Every material number traces to canonical data, `outputs.json`, `model_extracts`, or a cited source.
