---
name: model-data-prep
description: Transform raw/source-normalized company data from Koyfin, filings, transcripts, releases, and analyst judgment into canonical model-ready JSON files for financial models, charts, reports, and presentations. Use before building or updating model.xlsx, after earnings/data refreshes, or whenever actuals, consensus, segments, metric definitions, forecast methods, or assumptions need to be standardized.
---

# Model Data Prep

Use this skill to create or update the canonical data layer for a company run.

## Read first

- `../../references/contracts/model-data-contract.md`
- `../../references/contracts/actuals.schema.json`
- `../../references/contracts/model_config.schema.json`
- `../../references/contracts/assumptions.schema.json`

## Role boundary

This skill transforms source evidence into model-ready contracts. It does **not** build `model.xlsx` and does **not** create final charts/decks.

## Inputs

Read available run evidence:

```text
<run>/data/raw/koyfin/
<run>/data/normalized/source_koyfin/
<run>/data/raw/filings/
<run>/data/raw/transcripts/
<run>/report/research notes or thesis tracker when present
```

Koyfin/source skills should preserve source shape. This skill decides model architecture.

## Outputs

Write canonical files:

```text
<run>/data/normalized/actuals.json
<run>/data/normalized/consensus_estimates.json      # if available
<run>/data/normalized/model_config.json
<run>/data/normalized/assumptions.json
```

## Workflow

1. Inventory source files and note gaps/errors.
2. Map source metrics to canonical metric ids.
3. Define company-specific segments/streams in `model_config.json`.
4. Define metric registry: type, unit, scale, format, role, and calculation semantics. Never infer percent/currency from numeric value.
5. Load historical actuals into `actuals.json` with source metadata.
6. Load consensus into `consensus_estimates.json` with vendor/source metadata.
7. Choose forecast methods by metric/segment: YoY growth, QoQ growth, margin, intensity, volume × price, take-rate, etc.
8. Create `assumptions.json` with Bear/Base/Bull forward drivers. Prefer growth/margin/intensity assumptions over hardcoded forecast dollars.
9. Validate internally: required metrics present, actual/estimate period labels consistent, assumptions exist for selected forecast methods, units/currency/scale clear.

## Rules

- Forecast revenue is usually calculated from growth assumptions; do not hardcode forecast revenue unless there is a specific disclosed dollar guide and rationale.
- CapEx assumptions should be explicit when material: capex intensity, AI/data center capex, maintenance/growth capex, or equivalent sector driver.
- If a segment is unavailable in sources, mark status/gap; do not invent actuals.
- Keep traceability: every actual/assumption should have source/rationale or be explicitly analyst-derived.
- When updating a run, update canonical files first, then trigger workbook rebuild/recalc/output extraction.
