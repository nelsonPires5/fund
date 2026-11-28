# Task 6: Presentation Logic / Deck Assembly Plan

## Task Overview

**Purpose**: Create the investment narrative and slide-by-slide plan for an initial coverage presentation after the report is complete. This task owns **what the deck says, the order of the argument, and which data supports each slide**. The `html-presentation-author` or `pptx-author` skill owns only the technical build.

**⛔ HARD GATE — Builder Constraint**: When a built deck is requested, the HTML deck MUST be produced by `html-presentation-author` using its default builder and template. Do NOT hand-write `<run>/deck.html` from memory, and do NOT generate `deck.html` unless the user explicitly requests a built presentation. `html-presentation-author` owns: standalone slide rendering, 100vw × 100vh slide-first layout, keyboard/prev-next navigation, light/dark mode, and HTML-native chart rendering from `chart_specs/*.json`. If the user requests PPTX, use `pptx-author` instead.

**Prerequisites**:
- `<run>/report.md` complete and publication-ready
- `<run>/model.xlsx`, `<run>/outputs.json`, and `data/normalized/model_extracts/` complete
- Thesis tracker complete
- Task 1 company/market research artifacts complete
- Chart inventory/assets and `data/normalized/chart_specs/` from Task 4 complete

## Output

Create one of:
- `<run>/deck.spec.json` — preferred structured source for a deck build
- `<run>/presentation_outline.md` — acceptable if a structured spec is not practical

Only create `<run>/deck.html` or `<run>/deck.pptx` if the user explicitly requested a built presentation. Otherwise hand off the spec/outline to the relevant presentation skill.

## Required Initial Coverage Narrative Order

The deck must educate before it argues. Do **not** lead with thesis tracker/KPI thresholds before the reader understands the company and market.

1. **Title / Recommendation** — ticker, rating, price target, date, source run.
2. **Executive Summary / Key Debates** — why the stock matters now; main controversy.
3. **Company Snapshot** — what the company does, scale, segments, key financials.
4. **Product and Revenue Stream Map** — products/services inside each reported revenue stream.
5. **Revenue Stream Deep Dives** — mechanics, pricing, customers, growth drivers for each stream.
6. **Expense / Margin Structure** — gross margin by segment/product where available; COGS, R&D, S&M, G&A, CapEx, FCF implications.
7. **Market / TAM / Industry Structure** — market size, growth, value chain, regulation.
8. **Competitive Landscape / Peers** — market share, positioning, competitor strategies, peer financial comparison.
9. **Actuals, Consensus, and Estimate Context** — historical actuals, consensus estimates, revisions, company guidance.
10. **Model Drivers and Forecast Build** — how research maps into revenue, margin, CapEx, FCF assumptions.
11. **Thesis Tracker** — pillars, evidence/counter-evidence, KPIs, thresholds, kill criteria, conviction.
12. **Valuation** — DCF bridge, WACC, sensitivity, scenario analysis, comps/SOTP if relevant.
13. **Risks and Catalysts** — risk register, catalyst calendar, what would change the view.
14. **Investment Decision / Appendix** — recommendation, sizing/action notes, source/methodology.

## Slide Count Standard

- Full initial coverage deck: **minimum ~30 slides** unless user explicitly asks for a short IC memo.
- There is no hard maximum. Complex, mega-cap, or multi-segment companies may need 60, 80, or 120+ slides.
- Condensed IC memo: 12-18 slides only when explicitly requested.
- Prefer more focused slides over congested slides. If a slide would require vertical scrolling or several small unrelated images, split it.

## Slide Spec Requirements

For every slide, include:

```json
{
  "slide_number": 1,
  "title": "Takeaway-style slide title",
  "section": "Company / Market / Model / Thesis / Valuation / Risks",
  "purpose": "Why this slide exists",
  "key_message": "One-sentence conclusion",
  "content_blocks": [],
  "chart_or_table": {
    "type": "html-native chart | table | diagram | static image if necessary",
    "chart_spec": "data/normalized/chart_specs/chart_##.json when available",
    "data_source": "outputs.json key, model_extract path, canonical JSON, Task 1 source, or citation",
    "readability_notes": "labels, units, percentage labels, direct labels"
  },
  "source_notes": [],
  "build_notes_for_html_presentation_author": []
}
```

## Data and Source Discipline

- Material model outputs must trace to `outputs.json` or model extracts; charts should trace to chart specs when available.
- Qualitative KPIs not in the DCF are allowed when sourced and mapped to a revenue stream, model driver, or thesis pillar.
- Clearly distinguish model-derived numbers from Koyfin/company/source-derived qualitative KPIs.
- Do not use unsourced numbers in slide titles or chart labels.

## Required Slide Families

A full initial coverage deck should normally include:

- 1-2 title / agenda / key debate slides
- 3-5 company and product education slides
- 3-5 revenue stream deep-dive slides
- 2-3 expense / margin / CapEx / FCF slides
- 2-4 market / TAM / industry slides
- 2-4 competitor / peer slides
- 2-3 actuals / consensus / estimate-context slides
- 3-5 model driver / forecast slides
- 2-3 thesis tracker / KPI threshold slides
- 3-5 valuation / sensitivity / scenario slides
- 2-3 risk / catalyst / what-would-change-view slides
- 1 methodology / appendix / end slide

## Chart Readability Requirements for the Spec

When requesting charts from `html-presentation-author`, specify:
- prefer HTML-native charts from `chart_specs`;
- units on every axis;
- source note on every chart/table;
- direct labels where possible;
- percentage labels on revenue-mix and stacked charts;
- readable text sizes and high contrast;
- minimal legend dependence when labels can be placed directly;
- avoid cluttered charts; split into multiple slides if needed;
- do not duplicate the same message as both static PNG and HTML-native chart.

## Handoff

After Task 6, hand the spec/outline to:
- `html-presentation-author` for standalone HTML build (default builder/template); or
- `pptx-author` only if the user explicitly asked for PPTX.

**⛔ `chart_specs` are required.** Every chart in the deck plan must reference a `chart_specs/*.json` from Task 4 when an HTML-native chart is specified. Static images must trace to `<run>/assets/charts/>` files that were deterministically rendered from chart specs. Do not invent chart data or visual encoding in the deck spec — it all flows from `chart_specs` → renderer → `assets/charts/` → deck plan.
