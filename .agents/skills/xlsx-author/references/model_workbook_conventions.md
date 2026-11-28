# Model Workbook Conventions

Read with `../../references/contracts/model-data-contract.md` and `../../references/style/workbook-style-guide.md`.

## Default builder

`scripts/model_workbook_builder.py` is the canonical default builder for company/run workbooks.
It consumes `model_config.json`, `actuals.json`, and `assumptions.json` and produces `model.xlsx`
with all mandated blocks.  Do not copy/edit binary `.xlsx` templates; always use this builder plus
run-specific canonical JSON inputs.

```bash
python .agents/skills/xlsx-author/scripts/model_workbook_builder.py \
  --run <run> \
  --output <run>/model.xlsx
```

The builder reads:

```text
<run>/data/normalized/model_config.json
<run>/data/normalized/actuals.json
<run>/data/normalized/assumptions.json
```

Then validation/recalc/extraction produces:

```text
<run>/outputs.json
<run>/data/normalized/model_extracts/
```

## Model sheet layout (imposed by builder)

The builder enforces a structured quarterly layout with no redundant title rows and compact
period headers (`FY2025 Q1A` / `FY2026 Q1E`).  Each Model sheet (Bear / Base / Bull) contains
these blocks in order:

1. **Per-segment revenue block** (10 rows per segment):
   - Revenue (actuals sourced; forecasts formula-driven)
   - QoQ Growth
   - YoY Growth
   - Cost of Revenue
   - Cost QoQ
   - Cost YoY
   - Gross Profit
   - Gross Margin (forecast = assumption input; actual = formula)
   - Margin bps Change

2. **Total revenue block**:
   - Total Revenue (SUM of segment revenues)
   - QoQ Growth
   - YoY Growth

3. **Total gross profit**:
   - Total Gross Profit (SUM of segment gross profits)
   - Gross Margin

4. **Opex block**:
   - Total Opex (actuals sourced; estimate = Total Revenue × opex % assumption)
   - % Revenue
   - QoQ Growth
   - YoY Growth

5. **CapEx block**:
   - CapEx (actuals sourced; estimate = –(Total Revenue × capex intensity))
   - CapEx Intensity (estimate = assumption; actual = formula)
   - QoQ Growth
   - YoY Growth

6. **FCF block**:
   - Free Cash Flow (= Total GP – Total Opex + CapEx)
   - FCF Margin (= FCF / Total Revenue)
   - FCF Conversion (= FCF / Total Gross Profit)
   - QoQ Growth
   - YoY Growth

All forecast dollar values are formulas driven by assumptions on the `Drivers & Assumptions`
sheet.  Actual/historical values are sourced from `actuals.json`.

## Metric registry

`model_config.metrics` is the source for type/format. Streams differ by company, so
segment-specific metric definitions and forecast methods belong in `model_config.json`,
not hardcoded in the builder.

## Forecast methods

Supported methods should include at minimum:

- `actual`: source value from `actuals.json`.
- `yoy_growth`: forecast value = same quarter prior year × `(1 + assumption)`.
- `qoq_growth`: forecast value = prior quarter × `(1 + assumption)`.
- `margin`: dollar value = linked revenue × margin assumption.
- `percent_of_revenue`: dollar value = revenue × assumption.
- `manual_input`: only for disclosed guidance or values that cannot be formula-derived; explain in rationale.

## Required sheets

- Summary
- Drivers & Assumptions
- Model - Bear
- Model - Base
- Model - Bull
- DCF
- Scenarios / Sensitivity
- Checks

## Required model detail

- Revenue by reported stream with QoQ and YoY lines directly below each stream.
- Cost of revenue/gross profit/gross margin by stream when available.
- Opex dollars, % revenue, QoQ, YoY.
- CapEx dollars, CapEx intensity, QoQ, YoY; split growth/maintenance or AI/data-center capex where relevant.
- FCF, FCF margin, FCF conversion, QoQ, YoY.

## Output extraction

`outputs.json` must be extracted from recalculated workbook cells only. Do not recompute
output values independently in extraction scripts.
