# Canonical Model Data Contract

Use this contract for company/run artifacts that feed models, charts, reports, and decks. Raw source extraction and model-ready data are separate steps.

## Layering

1. **Raw source captures** live under `<run>/data/raw/` and preserve source shape as much as possible.
2. **Source-normalized files** live under `<run>/data/normalized/source_<source>/` and only clean source mechanics: dates, column names, units, source identifiers, availability/errors.
3. **Canonical model data** lives directly under `<run>/data/normalized/` and is the only input layer for model building:
   - `actuals.json`
   - `consensus_estimates.json` when available
   - `model_config.json`
   - `assumptions.json`
4. **Workbook outputs** are produced only after `model.xlsx` is rebuilt and recalculated:
   - `outputs.json`
   - `data/normalized/model_extracts/`
   - `chart_data.json` when useful
   - `chart_specs/`

## Source of truth rules

- Koyfin, filings, transcripts, and screenshots are evidence, not model architecture.
- Forecast values should generally be driver-based: growth rates, margins, intensity ratios, volumes, prices, churn, take rates, etc. Forecast revenue, costs, EBITDA, capex, and FCF should be formulas in the workbook, not hardcoded final values.
- Actual historical values may be hardcoded/source-linked in the workbook. Growth, margins, and ratios for actuals are formulas.
- Estimates should place the assumption in `assumptions.json` / `Drivers & Assumptions`; the final dollar value should be calculated in `model.xlsx`.
- If a run has canonical files, downstream artifacts must use them or workbook-derived outputs. Do not bypass them by reading raw exports directly.
- Any update changes canonical data first, then rebuilds/recalculates workbook, then re-extracts outputs and chart data.

## Required canonical files

### `actuals.json`
Historical reported facts and source-backed actuals. Includes period metadata, metric id, optional segment id, value, unit, scale, currency, source, and confidence/status.

### `consensus_estimates.json`
Sell-side/third-party estimate series and revision snapshots. Keep vendor/source identity and timestamp. These inform assumptions but are not automatically the model forecast.

### `model_config.json`
Company-specific model schema: periods, scenarios, segments, metric registry, forecast methods, units/currency/scale, output keys, and required checks. Streams/segments vary by company and belong here.

### `assumptions.json`
Scenario-specific forward assumptions. Prefer driver assumptions: revenue YoY/QoQ growth, gross margin, opex as % revenue, capex intensity, WACC, terminal growth, share count, etc.

### `outputs.json`
Workbook-derived named outputs. Values must be extracted from recalculated workbook cells, not recomputed independently in Python.

## Standard folders

```text
<run>/data/normalized/
  actuals.json
  consensus_estimates.json
  model_config.json
  assumptions.json
  source_koyfin/
  model_extracts/
  chart_data.json
  chart_specs/
```

## Validation expectations

- All canonical JSON files validate against their schemas when schemas exist.
- `model_config.metrics[*].type` controls formatting; do not infer percent/currency from numeric values.
- Forecast methods in `model_config` must point to corresponding assumptions.
- `outputs.json` must validate against recalculated workbook cells.
- Chart specs must trace series to `outputs.json`, `model_extracts`, `actuals`, or `assumptions`.
