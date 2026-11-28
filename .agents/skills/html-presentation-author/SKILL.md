---
name: html-presentation-author
description: Create standalone HTML investment presentations and decks from company run artifacts. Use for initial coverage, thesis updates, sector/company presentations, valuation summaries, and investment committee decks.
---

# HTML Presentation Author

Use this skill when a presentation/deck is requested. Default output is `deck.html` in the company run folder root.

## Read first

- `../../references/style/deck-design-system.md`
- `../../references/style/chart-style-guide.md`
- `../../references/contracts/chart_spec.schema.json`
- `../../references/contracts/model-data-contract.md`
- `./references/default-deck-template.html` (canonical template)
- `./scripts/build-deck.js` (builder; default output method)

## Role Boundary

This skill owns **how to build the standalone HTML deck**: layout, CSS, native charts, navigation, accessibility, validation, and file output.

It does **not** own the investment narrative or initial-coverage slide order. For initiating coverage, the slide sequence and content logic must come from `initiating-coverage` Task 6 (`deck.spec.json` or `presentation_outline.md`). For updates, use the update/thesis/model run's provided deck spec or outline.

## Output contract

**`deck.html` is saved directly in the run root.** Never create a `run/deck/` subfolder.

```text
<run>/deck.html
```

Optional source file (also in run root):

```text
<run>/deck.spec.json
```

## Prerequisites

Before building the deck, confirm these artifacts exist and are current:

- `<run>/model.xlsx`
- `<run>/outputs.json`
- `<run>/data/normalized/model_extracts/`
- Charts under `<run>/assets/charts/`
- Chart specs under `<run>/data/normalized/chart_specs/` when available
- `report.md` (for narrative, thesis, risks)
- `manifest.json` (run metadata)
- Passing model/output validations: `<run>/data/scripts/validation/recalc.py`, `validate_model.py`, and `validate_outputs.py` must have run successfully after the latest model change.

Do not start deck creation until the model, outputs, validations, and charts are ready.

## Workflow

1. Confirm the run folder and prerequisite source artifacts above.
2. Load the approved slide outline/spec first. For initial coverage, this should be the `initiating-coverage` Task 6 output (`deck.spec.json` or `presentation_outline.md`). Do not invent a new investment narrative unless the user explicitly asks.
3. Use only final assets from `<run>/assets/charts/` or `<run>/assets/screenshots/`; do not reference raw captures from `<run>/data/raw/`.
4. Every material number must trace to a named key in `outputs.json` or a `data/normalized/model_extracts/` entry; footnote the source run id. Do not manually type target prices, returns, multiples, or scenario values unless they are copied from `outputs.json` and the output key is recorded.
5. In `deck.spec.json`, slides may use `image`, `chartImage`, or `images` fields with paths relative to `deck.html` (for example `./assets/charts/revenue_mix.png`).
6. **Use the bundled builder by default.** The canonical HTML template and build script live under this skill. Run:

```bash
node .agents/skills/html-presentation-author/scripts/build-deck.js <run>/deck.spec.json <run>/deck.html
```

This builder reads `deck.spec.json`, resolves chart specs and images, and produces a standalone `deck.html` from `references/default-deck-template.html`. It handles all standard slide types (title, bullets, cards, chart, image, table, html), inline SVG chart rendering from `chart_specs`, navigation, light/dark toggle, and progress bar/dots. Do not hand-write deck.html unless the builder cannot satisfy a slide type; instead, extend the builder or use the `html` slide type for custom slides.

7. Optional: embed diagrams as inline SVG/CSS/HTML. Do not rely on external CDNs in standalone decks; if Mermaid is needed, pre-render it to an asset or bundle the renderer locally.
8. Before delivery, run `<run>/data/scripts/validation/validate_artifacts.py` (or create it if missing) to assert material numbers in `deck.spec.json` / `deck.html` match `outputs.json` within tolerance. Fix mismatches before delivery.

## Conventions

- **Slide-first, not webpage-first:** each slide must fit `100vw x 100vh`; no vertical scrolling by default. If content overflows, split it into more slides.
- One idea per slide.
- Title states the takeaway.
- Use standalone HTML/CSS/JS.
- Include keyboard navigation: ArrowRight/PageDown/Space advances, ArrowLeft/PageUp goes back, Home jumps to first slide, End jumps to last slide.
- Include visible Previous / Next controls, slide counter, and either progress bar or slide navigation dots.
- Include a visible Light/Dark toggle implemented with CSS variables; charts must respect theme tokens.
- Follow the approved deck spec/outline for slide count and content. Do not set the initial-coverage narrative order here; that belongs to `initiating-coverage` Task 6. For initial coverage, expect at least ~30 slides; there is no hard maximum, and complex multi-segment companies may require 60-120+ focused slides.
- **Thesis tracker content is REQUIRED when present in the approved spec**: pillars, evidence/counter-evidence, risk register, KPI thresholds, kill criteria, catalyst calendar, and conviction level should be rendered faithfully.
- **HTML-native charts are preferred** over static script-generated images. Use inline SVG, Canvas, CSS/HTML tables, or bundled/local JS to render charts from `chart_specs`, `outputs.json`, or `data/normalized/model_extracts/`. Avoid external CDNs in standalone decks. Reserve static PNG/JPG primarily for `report.md`.
- When static images from `assets/charts/` are necessary (e.g., complex multi-series charts, financial-model screenshots), reference them with paths relative to `deck.html` (e.g., `./assets/charts/revenue_mix.png`). Do not duplicate the same message as both PNG and HTML chart; use the chart spec/data to recreate HTML-native charts when practical.
- Use HTML-native charts for: revenue mix, margin trends, expense/margin bridges, FCF trends, DCF sensitivity heatmap, valuation football field, peer comparison, KPI tracking, and thesis scorecard visualizations.
- Every material number must trace to an `outputs.json` key, `data/normalized/model_extracts/` entry, approved deck spec source note, or explicit citation/source note. For workbook references, prefer named output keys over raw cell addresses in deck text.
- Chart readability requirements: units on axes, source line, direct labels where possible, readable font sizes, high contrast, and percentage labels on revenue-mix / stacked charts. Split dense charts across multiple slides rather than forcing unreadable labels.
- Avoid several small images on one slide. A primary chart should occupy roughly 55-75% of slide area; callout cards/insight rails support the visual but must not push it below the viewport.
- Embed Mermaid diagrams for thesis flow, catalyst timelines, or competitive maps when helpful.
- Treat the deck as a point-in-time snapshot of a run, not the source of truth.
- Include source run id in the footer or final methodology / End slide.
