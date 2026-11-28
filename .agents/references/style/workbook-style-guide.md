# Workbook Style Guide

Applies to `model.xlsx` generated for company/run workspaces.

## Architecture

- Canonical flow: `actuals.json` + `model_config.json` + `assumptions.json` → `model.xlsx` → recalc → `outputs.json` + `model_extracts`.
- Do not edit model sheets directly. Editable forward drivers live in `Drivers & Assumptions`.
- Historical actuals may be hardcoded/source-linked. Forecast values are formulas driven by assumptions.
- `outputs.json` values are extracted from recalculated workbook cells only.

## Sheet layout

- Avoid redundant title rows like company name/model name on every tab. Start with useful content.
- Freeze headers and first label column where useful.
- Period columns should use compact labels like `FY2025 Q1A`, `FY2026 Q1E`; do not repeat fiscal year/quarter/status across multiple header rows.
- Keep related metrics adjacent:
  - revenue
  - QoQ growth
  - YoY growth
  - cost of revenue
  - cost QoQ / YoY
  - gross profit
  - gross margin
  - margin bps change
- Opex blocks should show dollar amount, % revenue, QoQ, YoY.
- CapEx block is required when material: CapEx dollars, CapEx intensity, QoQ, YoY, maintenance/growth or AI/data center split when relevant.
- FCF block should show FCF, FCF margin, FCF conversion, QoQ, YoY.

## Assumption layout

- Group by segment/driver so Bear/Base/Bull are close together.
- Prefer driver rows over forecast dollar rows: revenue growth, gross margin, opex % revenue, capex intensity, WACC, terminal g, share count.
- Include source/rationale as comments on assumption cells where practical; high-level source columns are acceptable.

## Semantic colors

- Black font: actual/historical hardcoded source values.
- Bright blue: editable inputs / assumptions.
- Dark blue: formula outputs.
- Purple: cross-sheet/cross-file references.
- Red: errors.
- Scenario fills only for scenario assumption cells: soft red Bear, light amber Base, soft green Bull.

## Forecast logic examples

- Actual revenue = source value.
- Actual YoY/QoQ growth = formulas.
- Estimate YoY growth = assumption.
- Estimate revenue = prior-year same-quarter revenue × `(1 + YoY assumption)`.
- Estimate QoQ growth = assumption when selected forecast method is QoQ.
- Estimate revenue = prior-quarter revenue × `(1 + QoQ assumption)`.
- Gross profit = revenue × gross margin assumption.
- Opex dollars = revenue × opex % revenue assumption.
- CapEx = revenue × capex intensity assumption.

## QA checklist

- [ ] No forecast revenue/cost/capex hardcoded unless explicitly justified.
- [ ] Growth/margins/intensities typed as percentages by metric registry.
- [ ] QoQ/YoY formulas visible inline for material lines.
- [ ] CapEx and FCF blocks included.
- [ ] Checks tab returns TRUE/FALSE checks.
- [ ] Workbook recalculated before outputs extraction.
