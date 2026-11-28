---
name: thesis-tracker
description: Maintain and update investment theses for portfolio positions and watchlist names. Track key data points, catalysts, and thesis milestones over time. Use when updating a thesis with new information, reviewing position rationale, or checking if a thesis is still intact. Triggers on "update thesis for [company]", "is my thesis still intact", "thesis check", "add data point to [company]", or "review my positions".
---

# Thesis Tracker

## Read first

- `../../references/contracts/model-data-contract.md` when thesis KPIs, thresholds, or valuation references use model data.

## Modes

This skill operates in two distinct modes:

### Mode A: Initial Coverage (New Thesis)

Used during initiating-coverage. Build a complete thesis from scratch with full structure. Output must be comprehensive — this is the institutional-quality baseline that all future updates compare against.

### Mode B: Thesis Update / Thesis Check

Used after an initial coverage run exists. Every update compares against the baseline thesis. Classify each new datapoint as confirming, weakening, neutral, or requiring model update.

## Workflow

### Mode A: Initial Coverage Thesis (New)

Create a comprehensive thesis with all of the following:

1. **Company and position**: Name, ticker, position (Long), core thesis statement (1-2 sentences).

2. **Thesis pillars** (3-5): Each pillar must have:
   - Clear, falsifiable statement
   - Supporting evidence (data, filings, management commentary, industry data)
   - Counter-evidence and disconfirming signals to watch
   - KPI thresholds tied to each pillar (e.g., "Revenue growth must stay above 15% YoY; below 10% for 2 quarters is a kill criterion")

3. **Risk register** (8-12 risks): Each risk includes:
   - Description and category (company-specific, industry/market, financial, macro)
   - Probability (Low/Medium/High)
   - Severity if triggered (Low/Medium/High)
   - Mitigants
   - Model/thesis impact if triggered

4. **Catalyst calendar**: Upcoming events with:
   - Date (or expected quarter)
   - Event description
   - Expected impact on thesis (confirm/weaken/neutral)
   - Specific KPI or pillar affected

5. **KPI thresholds and kill criteria**:
   - 3-5 critical KPIs with green/amber/red threshold ranges
   - Explicit kill criteria: conditions that would invalidate the thesis and trigger an exit

6. **Conviction level**: High / Medium / Low with rationale.

7. **Target price / valuation framework**: What the stock is worth if the thesis plays out, with scenario paths. Material numbers should reference `outputs.json` keys or canonical KPI/metric ids when available.

### Mode B: Thesis Update / Thesis Check

For each new data point or development since the baseline:

**Step 1: Load baseline** — Pull the thesis from the latest initial coverage or prior thesis-track run. Load pillars, KPI thresholds, kill criteria, risk register, catalyst calendar, and conviction.

**Step 2: Collect new data** — Gather Koyfin estimates/actuals/consensus, price targets, news, filings, transcripts, and web/news developments since the baseline date.

**Step 3: Compare to baseline** — For each pillar and KPI:

| Pillar | Baseline Status | New Evidence | Counter-Evidence | Trend | Threshold Status |
|--------|----------------|--------------|-------------------|-------|-----------------|
| Revenue growth >20% | On track | Q3 was 22% | Competitor gaining share in APAC | Stable | Green (above 15%) |
| Margin expansion | Behind | Margins flat YoY | Input costs rising | Concerning | Amber (flat for 2Q) |

**Step 4: Classify each datapoint**:
- **Thesis confirming**: strengthens one or more pillars
- **Thesis weakening**: weakens one or more pillars or approaches a kill threshold
- **Neutral/noise**: no material thesis impact
- **Requires model update**: new data that changes estimates or valuation assumptions materially

**Step 5: Update thesis tracker**:
- Current status by pillar (vs baseline)
- Evidence and counter-evidence per pillar
- KPI changes with threshold breaches flagged
- Risk/catalyst changes
- Kill criteria status: any breached or approaching
- Sell-side estimate/reaction summary
- Action items and next review date
- Updated conviction level

**Step 6: Recommend** — If thesis changed materially, recommend whether to run `model-data-prep`/`model-update` next and identify affected canonical files/metrics.

### Shared Output Format

```markdown
# Thesis Tracker: [TICKER]

## Core Thesis
[1-2 sentence thesis statement]

## Thesis Pillars
### Pillar 1: [Statement]
- **Evidence**: ...
- **Counter-evidence**: ...
- **KPI Thresholds**: Green > X, Amber Y-Z, Red < Z
- **Status**: On track / Watch / Concerning

[Repeat for each pillar]

## Risk Register
| Risk | Category | Probability | Severity | Mitigant | Model Impact |
|------|----------|-------------|----------|----------|-------------|

## Catalyst Calendar
| Date | Event | Expected Impact | Affected Pillar/KPI |
|------|-------|-----------------|---------------------|

## KPI Thresholds & Kill Criteria
| KPI | Green | Amber | Red | Kill Criterion |
|-----|-------|-------|-----|---------------|

## Conviction
High / Medium / Low — [rationale]

## Action Items
- [ ] ...

## Next Review Date
[Date]
```
