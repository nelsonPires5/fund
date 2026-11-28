# Investment Chart Style Guide

Applies to report images, deck-native charts, and chart specs.

## General rules

- Every chart must have one clear takeaway. If two charts say the same thing, keep the better one or split into separate use cases.
- Prefer a reusable `chart_spec.json` backed by `outputs.json`, `model_extracts`, `actuals`, or `assumptions`. Static PNGs are render targets, not the source of truth.
- Do not use `Chart 01:` prefixes in visible titles. Put filename/path in source or chart index.
- Title, subtitle, plot area, legend, and source must not overlap.
- Legends should be outside the plot area, usually right or top. Never place a legend over data.
- Add source/path footer: `Source: company filings, Koyfin, model outputs; Path: assets/charts/...` when rendered as an image.
- Use direct labels when readable. For crowded charts, label endpoints/key points and keep full values in tooltip/table.

## Formatting conventions

- Currency values: no decimals unless needed; show scale in axis/title (`USD mm`, `USD bn`).
- Percentages: one decimal for growth/margins unless precision matters.
- Multiples: `0.0x`.
- Bps changes: `+120 bps`.
- Actual vs estimate: actual periods use solid/base tone; estimates use darker/lighter tone, dashed line, or subtle pattern. Estimate period labels end with `E`.
- Use consistent segment colors within a run and across report/deck.

## Required chart patterns

### Stock price + target snapshot
- Show historical stock price, current price marker, model target line, Koyfin/consensus average target line when available.
- Current price appears in legend and may have a vertical/date marker.
- Target values should be labeled near the right axis/line.
- Legend outside plot; no line should cross the legend.

### Revenue bars + growth line
- Bars show revenue; line shows YoY or QoQ growth.
- Bar labels inside bars when legible; no decimals for large currency values.
- Line labels on each point if <= 10 points, otherwise endpoints/key inflections.
- Use secondary axis for percentage growth.

### Stacked revenue by segment
- Use consistent segment colors.
- Put legend right.
- If forecast periods continue the stack, mark estimate years with `E` rather than changing every segment color unless needed.
- Include total labels above bars/areas when readable.

### Margin / expense / capex intensity trends
- Lines or bars must label key inflections and final forecast period.
- CapEx intensity = CapEx / Revenue; show both CapEx dollars and intensity when the thesis depends on investment cycle.

### DCF sensitivity / valuation football field
- Heatmaps must include center/base case highlight.
- Football fields must show method ranges, selected target, current price, and upside/downside.

## QA checklist

- [ ] No overlap among title/subtitle/legend/plot/source.
- [ ] Legend outside plot area.
- [ ] Units and scale clear.
- [ ] Actual vs estimate clear.
- [ ] Data labels present where useful.
- [ ] Source/path included.
- [ ] Chart spec traces to canonical data or workbook outputs.
