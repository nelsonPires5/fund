# HTML Deck Design System

Applies to `deck.html` and HTML-native presentation artifacts.

## Principle

Build a presentation, not a scrolling webpage. Prefer more focused slides over congested slides.

## Slide mechanics

- Each slide is a fixed viewport: `100vw x 100vh`.
- No vertical scroll inside slides by default. If content overflows, split into additional slides.
- Use a stable grid with generous margins and predictable title/subtitle/footer zones.
- Initial coverage target: minimum ~30 slides. No hard max; depth can expand to 60, 80, or 120+ slides for complex/multi-segment companies.

## Navigation

Required controls:
- ArrowRight / PageDown / Space: next slide.
- ArrowLeft / PageUp: previous slide.
- Home / End: first/last slide.
- Visible Prev/Next buttons.
- Slide counter and progress bar or dots.

## Light/dark mode

- Include a visible Light/Dark toggle.
- Use CSS variables for all colors.
- Charts must read theme variables or provide theme-specific palettes.
- Default may be dark for investment decks, but toggle must work without layout shift.

Suggested tokens:

```css
:root {
  --bg: #f8fafc; --panel: #ffffff; --text: #0f172a; --muted: #64748b;
  --accent: #2563eb; --positive: #16a34a; --negative: #dc2626;
  --grid: #e2e8f0; --border: #cbd5e1;
}
[data-theme="dark"] {
  --bg: #0b1020; --panel: #111827; --text: #e5e7eb; --muted: #9ca3af;
  --accent: #60a5fa; --positive: #4ade80; --negative: #f87171;
  --grid: #243047; --border: #334155;
}
```

## Layout rules

- One core message per slide.
- Title states the takeaway, not just the topic.
- A primary chart should occupy roughly 55-75% of slide area.
- Insight cards/callouts should support the main visual, not force it below the fold.
- Two-chart slides are only for direct comparison. Otherwise split.
- Avoid several small images on one slide. Convert to HTML-native charts or split into a sequence.
- Use appendix slides for dense tables/details.

## Standard components

- Cover / title slide.
- Executive summary with 3-5 thesis cards.
- Valuation snapshot with hero metrics.
- Single-chart slide.
- Chart + right-side insight rail.
- Two-panel direct comparison.
- Table slide.
- Thesis pillar slide.
- Risk/catalyst/KPI tracker slide.
- Appendix / methodology slide.

## Chart handling in decks

- Prefer HTML-native charts from `chart_specs` and `model_extracts`/`outputs.json`.
- PNG/JPG allowed only when necessary; never duplicate the same message as both PNG and HTML chart.
- If a report PNG is based on available data/script, recreate it as HTML-native for the deck when practical.
- Every material number traces to `outputs.json`, `model_extracts`, `chart_specs`, or cited source data.

## QA checklist

- [ ] No slide requires vertical scrolling.
- [ ] Light/dark toggle works.
- [ ] Keyboard and visible navigation work.
- [ ] Each slide has one takeaway.
- [ ] No crowded multi-image slide.
- [ ] Material numbers trace to canonical outputs/data.
