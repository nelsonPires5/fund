---
name: model-update
description: Update financial models with new data — quarterly earnings, management guidance, macro changes, or revised assumptions. Adjusts estimates, recalculates valuation, and flags material changes. Use after earnings, guidance updates, or when assumptions need refreshing. Triggers on "update model", "plug earnings", "refresh estimates", "update numbers for [company]", "new guidance", or "revise estimates".
---

# Model Update

**This skill is for UPDATE MODE ONLY.** Do not use it for initial coverage. Every update must start from a baseline initial-coverage run.

## Read first

- `../../references/contracts/model-data-contract.md`
- `../../references/style/workbook-style-guide.md`
- `../../references/style/chart-style-guide.md` when charts/reports/decks are affected

## Prerequisites (Non-Negotiable)

1. A completed initial-coverage run must exist with `model.xlsx`, `outputs.json`, `report.md`, and thesis tracker.
2. Locate the latest initial-coverage run as the baseline. Do not modify the old run.
3. Create a new `model-update` run folder.

## Workflow

### Step 0: Establish Baseline

Before making any changes, load the baseline from the initial-coverage run:
- Baseline thesis (pillars, KPI thresholds, kill criteria, risks, catalysts)
- Baseline canonical data (`actuals.json`, `model_config.json`, `assumptions.json`, `consensus_estimates.json` when available)
- Baseline model (`model.xlsx`, `outputs.json`, `model_extracts`)
- Baseline `report.md`
- Prior actuals and forward estimates

### Step 1: Collect New Data (BEFORE Model Changes)

Determine the update trigger and pull all new data:
- **Earnings release**: New quarterly actuals to plug in
- **Guidance change**: Company updated forward outlook
- **Estimate revision**: Analyst changing assumptions based on new data
- **Macro update**: Interest rates, FX, commodity prices changed
- **Event-driven**: M&A, restructuring, new product, management change

Pull from Koyfin and sources:
- New actuals, consensus estimates, price targets
- News, filings, transcripts since baseline date
- Web/news for industry, competitive, and macro developments

### Step 2: Update Thesis and KPIs FIRST

**Do this BEFORE changing any model numbers.** Re-evaluate each thesis pillar against new data:
- Does the new data confirm, weaken, or neutralize each pillar?
- Have any KPI thresholds been breached?
- Are any kill criteria approaching?
- Update evidence and counter-evidence for each pillar
- Update risk register probabilities and catalyst calendar

Only after thesis/KPI review is complete should you proceed to model changes.

### Step 3: Plug New Actuals

Update canonical data first. New reported actuals go into `<run>/data/normalized/actuals.json`; new/changed segments, metrics, units, or forecast methods go into `model_config.json`. Then rebuild/recalculate `model.xlsx`. Actual/historical quarters in the workbook are hardcoded/source-linked in black font and identical across all three model sheets.

**Compare by revenue stream, cost stream, and expense line — not just top-line totals:**

| Line Item | Prior Estimate | Actual | Delta | Notes |
|-----------|---------------|--------|-------|-------|
| Revenue - Stream A | | | | |
| Revenue - Stream B | | | | |
| Total Revenue | | | | |
| Cost of Rev - Stream A | | | | |
| Gross Profit - Stream A | | | | |
| Gross Margin - Stream A | | | | |
| S&M | | | | |
| R&D | | | | |
| G&A | | | | |
| EBITDA | | | | |
| EPS | | | | |
| [Key KPI 1] | | | | |
| [Key KPI 2] | | | | |

**Segment Detail** (if applicable):
- Update each segment's revenue and margin
- Note any segment mix shifts

**Balance Sheet / Cash Flow Updates**:
- Cash and debt balances
- Share count (buybacks, dilution)
- Capex actual vs. estimate
- Working capital changes

### Step 4: Revise Forward Estimates

Based on the new data, adjust forward estimates. **Estimates change first in `<run>/data/normalized/assumptions.json`** as driver assumptions: revenue growth, gross margin, opex % revenue, capex intensity, WACC, terminal g, etc. Then rebuild/update `Drivers & Assumptions`. The model sheets (`Model - Bear`, `Model - Base`, `Model - Bull`) are read-only formulas that read from `Drivers & Assumptions`, so they update automatically when assumptions change. **Update canonical assumptions before writing the note.**

| | Old FY Est | New FY Est | Change | Old Next FY | New Next FY | Change |
|---|-----------|-----------|--------|------------|------------|--------|
| Revenue | | | | | | |
| EBITDA | | | | | | |
| EPS | | | | | | |

**Key Assumption Changes:**
- What assumptions are you changing and why?
- Revenue growth rate: old → new (reason)
- Margin assumption: old → new (reason)
- CapEx intensity / investment cycle: old → new (reason)
- Any new items (restructuring charges, one-time gains, etc.)

### Step 5: Valuation Impact

Recalculate valuation with updated estimates. **Regenerate scenario valuations** — since `Model - Bear`, `Model - Base`, and `Model - Bull` projections are live formulas reading from `Drivers & Assumptions`, DCF and Scenarios recompute automatically after assumption changes. Run `recalc.py` to recalculate the workbook with LibreOffice headless and scan recalculated values for errors.

| Valuation Method | Prior | Updated | Change |
|-----------------|-------|---------|--------|
| DCF fair value (Base) | | | |
| DCF fair value (Bear) | | | |
| DCF fair value (Bull) | | | |
| **Price Target** | | | |

### Step 6: Summary & Action

**Estimate Change Summary:**
- One paragraph: what changed, why, and what it means for the stock
- Is this a thesis-changing event or noise?

**Rating / Price Target:**
- Maintain or change rating?
- New price target (if changed) with methodology
- Upside/downside to current price

### Step 7: Validation and Output

After updating canonical data and rebuilding/updating the workbook:

1. Validate canonical files against the model data contract where schemas exist.
2. Run workbook recalculation and formula-error scan (`recalc.py`) using LibreOffice headless (or native Excel in live Excel). The script must open/recalculate/save first, then scan recalculated values for `#REF!`, `#VALUE!`, `#DIV/0!`, etc.
3. Run `validate_model.py` to catch model-sanity errors:
   - output cells contain no Excel errors
   - Summary target/base case ties to DCF/Scenarios outputs
   - scenario ordering is logical (Bear ≤ Base ≤ Bull for values/returns)
   - rating/recommendation is consistent with base upside and 1Y/3Y return thresholds, unless an explicit override note is documented
   - 1Y return and 3Y IRR math ties
   - terminal value, WACC/Ke, revenue-driver, BS, and CF checks pass
   - `Model - Bear`, `Model - Base`, `Model - Bull` sheets are consistent: actual quarters identical across all three, projected quarters reference correct Drivers & Assumptions columns
   - Diluted Shares / Shares Outstanding inputs and linked EPS/DCF cells are number-formatted, not percentage-formatted
4. If any formula errors are found, fix them, rerun LibreOffice-headless `recalc.py`, and confirm the recalculated workbook is clean before continuing.
5. Regenerate `outputs.json` and `model_extracts` from recalculated workbook cells only.
6. Run `validate_outputs.py` to verify `outputs.json` equals workbook cells.
7. If charts are impacted, regenerate affected `chart_specs` and assets via chart-creation logic.
8. If `report.md`, `deck.spec.json`, `deck.html`, or `deck.pptx` exists, run `validate_artifacts.py` and update downstream artifacts or flag that they are stale.

Outputs:

- Updated canonical JSON files and Excel model
- Regenerated `<run>/outputs.json` and model extracts when a run folder exists
- Updated affected `chart_specs` / chart assets when relevant
- Passing validation scripts under `<run>/data/scripts/validation/`
- Estimate change summary (markdown or Word)
- Updated price target derivation

## Important Notes

- Always reconcile your estimates to the company's reported figures before projecting forward
- Note any non-recurring items and whether your estimates are GAAP or adjusted
- Track your estimate revision history — it shows your analytical progression
- If the quarter was noisy, separate signal from noise in your estimate changes
- Check consensus after updating — how do your revised estimates compare to the Street?
- Share count matters — dilution from stock comp, converts, or buybacks can materially affect EPS
- Do not leave a stale rating/price-target mismatch: if the update creates a Buy with base-case downside or a Sell with base-case upside, either change the rating/target or document an explicit override and flag it in validation output
- Do not deliver updated reports/decks until `outputs.json` and downstream artifact validations pass
