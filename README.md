# Prompts

## Initiating Coverage Prompt
```markdown
Run a full research-first initiating coverage workflow for [TICKER].

Important: do not write the final report or presentation until the data package is complete, canonical model data exists, the DCF/model workbook is built, outputs are extracted, and chart specs/assets are generated. Do NOT use the initiating-coverage skill for thesis updates or model updates; those routes go through model-update and thesis-tracker instead.

Use exactly these skills; do not substitute:
- workspace-manager: create the company/run folder, organize data/assets/scripts, and maintain manifest.
- initiating-coverage: orchestrate the initial coverage workflow, deep company/market research, report logic, and Task 6 presentation logic / deck assembly plan.
- koyfin-company-research: extract raw/source-normalized Koyfin data before modeling. Do not make Koyfin generate canonical model files directly.
- model-data-prep: transform Koyfin/filings/transcripts/research into canonical actuals.json, consensus_estimates.json, model_config.json, and assumptions.json.
- competitive-analysis: analyze competitors, positioning, market map, and strategic dynamics.
- sector-overview: build market/industry overview, TAM, regulation, and thematic context.
- thesis-tracker: create thesis pillars, risks, catalysts, KPIs, thresholds/kill criteria, and watch items. Qualitative KPIs not in the DCF are allowed when sourced and mapped to a revenue stream/model driver or thesis pillar.
- equity-news-reaction: classify recent news, filings, and market developments for thesis/model impact.
- model-builder-workflow: orchestrate public-equity financial modeling and valuation workflows.
- dcf-model: build the DCF/model logic, valuation, scenarios, sensitivities, and outputs.
- xlsx-author: create/update <run>/model.xlsx from canonical model data and keep workbook conventions/auditability.
- comps-analysis: build peer comps, valuation multiples, and implied valuation cross-checks.
- chart-creation: create reusable chart_specs, chart_data, rendered report assets, and chart index.
- html-presentation-author: technically build the HTML presentation from the Task 6 deck spec/outline if requested; owns standalone HTML, navigation, CSS, light/dark mode, and native charts, not the investment narrative.
- pptx-author: use only if I explicitly ask for PPTX.

Enforced workflow order:
1. Data + Full Driver Discovery — fetch and organize all required data first.
   - Quantitative data: use Koyfin for financial statements, actuals, estimates, consensus, valuation multiples, profitability, ROIC, solvency, ownership, price target, historical performance, comparison/peers, enterprise value, and any other relevant ticker tabs.
   - Qualitative data: use Koyfin ticker news, filings, press releases, transcripts, description/highlights, and web research.
   - Web sources must cover industry structure, competitors, market size/TAM, regulation, recent news, management commentary, product strategy, macro/industry trends, and relevant press from sources like Bloomberg, Yahoo Finance/news, Reuters, company IR, SEC/SEDAR/filings, and other credible publications.
   - Extract data from the peers of the company.
   - Save raw captures under the run's data/raw/ subfolders. Put source-normalized Koyfin outputs under data/normalized/source_koyfin/ if useful. Do not treat raw/source-normalized files as model-ready.
2. Write pre-model research artifacts:
   - business overview;
   - industry/market overview;
   - competitive landscape;
   - recent news and filings summary;
   - transcript/management commentary summary;
   - full discovery of reported revenue streams, products/services inside each stream, KPIs, qualitative signals, pricing/customer mechanics, cost-of-revenue breakdowns, expense-line details, and CapEx/investment drivers from filings, earnings releases, Koyfin, and management commentary;
   - source/citation register.
3. Thesis Tracker (MUST complete BEFORE model) — produce a thesis tracker with:
   - 3-5 thesis pillars with evidence and counter-evidence;
   - risk register with probability, severity, mitigants;
   - catalyst calendar with specific dates;
   - KPI thresholds and kill criteria;
   - conviction level and watch items;
   - mapping of qualitative KPIs to affected revenue stream/model driver or thesis pillar, even when the KPI is not a direct DCF input.
4. Canonical Model Data — use model-data-prep before workbook creation.
   - Create <run>/data/normalized/actuals.json.
   - Create <run>/data/normalized/consensus_estimates.json when available.
   - Create <run>/data/normalized/model_config.json defining periods, scenarios, segments, metric registry, types/formats, forecast methods, output keys, and checks.
   - Create <run>/data/normalized/assumptions.json with Bear/Base/Bull driver assumptions.
   - Forecasts should usually be based on growth, margin, intensity, or operating drivers; do not hardcode forecast revenue/cost/CapEx dollars unless explicitly justified.
5. DCF/Model — build <run>/model.xlsx as the quantitative source of truth only after research, driver discovery, thesis tracker, and canonical model data are complete.
   - **⛔ GATE: Must use `xlsx-author` builder (or a run-specific copied builder script). Do NOT hand-build the workbook with generic `openpyxl`/`xlsxwriter` calls.** Save the builder script under `<run>/data/scripts/model/>`.
   - Keep formulas live. Actual historical values may be source/hardcoded; forecast values should be formulas driven by assumptions.
   - Include revenue, cost/gross margin, opex, CapEx, FCF, scenario, DCF, sensitivity, and checks logic.
   - Recalculate and validate the workbook.
   - Write <run>/outputs.json with stable model output keys extracted from recalculated workbook cells only.
   - Export workbook-derived tables to <run>/data/normalized/model_extracts/.
   - Save run-specific Python scripts under <run>/data/scripts/ with small focused files.
6. Charts/Diagrams — generate only after the workbook and outputs exist.
   - **⛔ GATE: Must create `chart_specs/*.json` via `chart-creation` BEFORE rendering any static chart assets to `assets/charts/`.** Specs first, then the renderer produces assets deterministically.
   - Use chart-creation.
   - Create reusable chart specs under <run>/data/normalized/chart_specs/ before rendering static assets.
   - Charts must read from outputs.json, data/normalized/model_extracts/, canonical JSONs, or cited sources.
   - Final used visuals go under assets/charts/, assets/diagrams/, or assets/screenshots/.
   - Unused/intermediate visuals stay under data/intermediate/.
   - Follow chart-style-guide: no title/legend/source overlap, legend outside plot by default, direct labels where useful, clear actual vs estimate, source/path footer.
7. Report — write <run>/report.md after the workbook and charts are done.
   - Every material number must trace to outputs.json, model extracts, canonical files, or citations.
   - Must include: thesis tracker, company revenue lines, market+peer analysis, actuals+consensus, model drivers, valuation, risks+catalysts+KPIs at institutional depth.
   - Include DCF bridge, WACC build, sensitivity table, comps table, scenario summary, price target derivation, risks, catalysts, and thesis tracker.
8. Presentation Logic / Deck Assembly Plan — create after report.md, based on report.md, outputs.json, model extracts, chart specs/assets, thesis tracker, research artifacts, and final assets.
   - **⛔ GATE: Must NOT generate `<run>/deck.html` unless the user explicitly requests a built presentation. If HTML is requested, use `html-presentation-author` default builder/template — do not hand-build HTML slides from memory.**
   - initiating-coverage Task 6 owns the slide order and content logic.
   - Full initial coverage decks should be planned as at least ~30 slides unless I ask for a shorter IC memo. There is no hard maximum; complex/multi-segment companies may require 60, 80, or 120+ focused slides.
   - The narrative order should educate first: company/product/revenue streams, market/TAM, competitors, expenses/drivers, then thesis tracker, valuation, risks/catalysts.
   - Avoid crowded slides and several small unrelated images. Split content instead.
   - If I ask for HTML, use html-presentation-author to build from the Task 6 deck spec/outline with standalone HTML, 100vw x 100vh slides, no vertical scroll by default, keyboard/prev-next navigation, light/dark mode, and HTML-native readable charts from chart specs where possible.
   - Every material number in the deck must trace to outputs.json, model extracts, chart specs, source notes, or citations.

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Thesis Tracker / Thesis Check Prompt
```markdown
Run a thesis tracker / thesis check update for [TICKER].

Prerequisite: [TICKER] must already have an initial coverage run. Start by locating the latest initial coverage or the run I specify, and use its report.md, model.xlsx, outputs.json, canonical model data, thesis tracker, valuation framework, and presentation as the baseline. Do NOT route through initiating-coverage; this is a thesis-tracker update only.

Use exactly these skills; do not substitute:
- workspace-manager: locate/create the new run folder and update manifest.
- thesis-tracker: update thesis pillars, KPI thresholds, risks, catalysts, evidence/counter-evidence, kill criteria, and watch items.
- koyfin-company-research: extract Koyfin changes in sell-side estimates, price targets, revisions, news, filings, transcripts, and relevant ticker tabs.
- model-data-prep: use only if thesis changes require updating canonical KPIs/actuals/assumptions/model_config.
- equity-news-reaction: classify important news and estimate thesis/model impact.
- model-update: only if new data changes estimates or valuation assumptions.
- catalyst-calendar: update upcoming catalysts if events changed.
- html-presentation-author or pptx-author: only if I ask for a presentation.

Workflow:
1. Create a new thesis-track run. Do not modify the old initial coverage run.
2. Pull the baseline thesis from the prior run (pillars, KPI thresholds, kill criteria, risk register, catalyst calendar, conviction) plus outputs.json/model_extracts/canonical KPI data where relevant.
3. Use Koyfin to extract:
   - sell-side estimate revisions;
   - price target / rating changes;
   - earnings history and estimate trends;
   - recent news and press releases;
   - filings and transcripts;
   - any KPI or valuation tabs relevant to the thesis.
4. Use web/news sources to supplement Koyfin, especially for news reaction and industry/competitive developments.
5. Compare each pillar and KPI to the baseline:
   - classify each new datapoint as: thesis confirming, thesis weakening, neutral/noise, or requires model update;
   - update evidence and counter-evidence for each pillar;
   - re-evaluate KPI thresholds and kill criteria;
   - identify affected canonical metrics/files if model data needs updating.
6. Update the thesis tracker with:
   - current status by pillar (vs baseline);
   - evidence and counter-evidence;
   - KPI changes with threshold breaches flagged;
   - risk/catalyst changes;
   - kill criteria status;
   - sell-side estimate/reaction summary;
   - action items and next review date.
7. If the thesis/model changed materially, recommend whether to run model-data-prep + model-update next.

Output:
- <run>/thesis_tracker.md
- <run>/report.md as a concise thesis-check note, if useful
- updated manifest.json
- raw/source-normalized source captures under data/
- updated canonical files only if the thesis check explicitly changes canonical KPIs/assumptions

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Model Update Prompt
```markdown
Run a model update for [TICKER].

Prerequisite: [TICKER] must already have an initial coverage run. Locate the latest initial coverage run as the baseline. Do not modify the old run; create a new model-update run. Do NOT route through initiating-coverage; updates go through model-update and thesis-tracker only.

Use exactly these skills; do not substitute:
- workspace-manager: create the model-update run and update manifest.
- koyfin-company-research: pull updated raw/source-normalized financials, actuals, estimates, consensus, multiples, price targets, news, filings, transcripts, and peer comparison data.
- model-data-prep: update canonical actuals.json, consensus_estimates.json, model_config.json, and assumptions.json before workbook changes.
- thesis-tracker: update thesis pillars, risks, catalysts, KPI thresholds, evidence/counter-evidence affected by new data. Do this BEFORE model changes.
- equity-news-reaction: classify news/filings/transcripts that explain estimate or thesis changes.
- model-update: update the model with new canonical actuals/guidance/assumptions after thesis/KPI review.
- dcf-model: update DCF valuation logic and sensitivity if assumptions changed materially.
- xlsx-author: generate/update <run>/model.xlsx and workbook-derived outputs.
- chart-creation: regenerate affected chart_specs/assets.
- html-presentation-author or pptx-author: only if I ask for a presentation.

Workflow (enforced order):
1. Fetch new data first:
   - Koyfin financials, actuals, estimates, consensus, multiples, price target, earnings history, news, filings, transcripts, and comparison tabs;
   - company IR / filings / earnings release / transcript;
   - web/news sources for major business or industry changes.
2. Update thesis tracker BEFORE model changes:
   - compare new actuals/estimates/consensus vs baseline;
   - re-evaluate thesis pillars, evidence, counter-evidence;
   - update KPI thresholds, kill criteria;
   - classify news/filings impact on thesis.
3. Summarize what changed vs the baseline run:
   - actual results vs prior estimates;
   - consensus estimate revisions;
   - guidance changes;
   - KPI changes;
   - valuation multiple changes;
   - thesis developments.
4. Update canonical model data.
   - New reported actuals go to actuals.json.
   - New consensus goes to consensus_estimates.json.
   - Changed segments/metrics/forecast methods go to model_config.json.
   - Changed forecast drivers go to assumptions.json.
   - Prefer growth/margin/intensity/operating drivers over hardcoded forecast dollar values.
5. Update <run>/model.xlsx from canonical data.
   - **⛔ GATE: Must use `xlsx-author` builder (not generic `openpyxl`/`xlsxwriter` calls).**
   - Keep workbook formulas live.
   - Update Drivers & Assumptions from assumptions.json.
   - Update scenarios, DCF, checks, and outputs as needed.
6. Recalculate/validate the workbook.
7. Regenerate <run>/outputs.json and <run>/data/normalized/model_extracts/ from recalculated workbook cells only.
8. Regenerate updated `chart_specs/*.json` FIRST (via `chart-creation`), THEN render chart assets to `assets/charts/`. All charts trace through specs.
9. Write a model-update report.md summarizing changes vs baseline.
10. **⛔ GATE: Do NOT generate `<run>/deck.html` unless I explicitly ask. If asked, use `html-presentation-author` default builder/template.**

Output:
- <run>/data/normalized/actuals.json, consensus_estimates.json, model_config.json, assumptions.json as needed
- <run>/model.xlsx
- <run>/outputs.json
- <run>/data/normalized/model_extracts/
- <run>/data/normalized/chart_specs/ and <run>/assets/charts/ and/or assets/diagrams/ if charts changed
- <run>/report.md
- optional <run>/deck.html or deck.pptx if requested

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Changes Since Last Presentation / Given Run Prompt
```markdown
Create a report and presentation for [TICKER] showing what changed since the last presentation or since this specific run: [RUN_ID].

Prerequisite: [TICKER] must already have an initial coverage run. Use the latest presentation/run as the baseline unless I specify [RUN_ID]. Create a new thesis-update or model-update run; do not modify the old run.

At least use the skills below; use any additional relevant skills if needed:
- workspace-manager: create the comparison/update run and update manifest.
- thesis-tracker: compare thesis pillars, risks, catalysts, and KPI status vs baseline.
- koyfin-company-research: fetch updated estimates, price target, financials, multiples, news, filings, transcripts, and peer data since baseline.
- model-data-prep: update canonical data if the change analysis requires refreshed actuals/assumptions/model config.
- equity-news-reaction: classify news and filings that explain the changes.
- model-update: update the model only if the change analysis requires refreshed numbers.
- chart-creation: create delta chart_specs/assets.
- html-presentation-author: create the HTML presentation by default, using deck-design-system.
- pptx-author: use only if I explicitly request PPTX.
- catalyst-calendar: update catalyst timeline if needed.

Workflow:
1. Identify baseline artifacts:
   - prior report.md;
   - prior canonical data files;
   - prior model.xlsx;
   - prior outputs.json/model_extracts;
   - prior chart_specs/assets;
   - prior presentation;
   - prior thesis tracker / valuation framework.
2. Fetch new data and news since the baseline date:
   - Koyfin estimates, price target, financials, multiples, news, filings, transcripts;
   - company IR, SEC/SEDAR filings, press releases, earnings call transcripts;
   - web/news sources and industry developments.
3. Create a change log:
   - estimate changes;
   - valuation changes;
   - share price / multiple changes;
   - KPI changes;
   - thesis pillar status changes;
   - risk/catalyst changes;
   - management commentary changes.
4. If needed, update canonical data and model.xlsx.
   - **⛔ If building/updating model.xlsx: use `xlsx-author` builder, not generic `openpyxl`/`xlsxwriter`.**
   - Update outputs.json and model extracts from recalculated workbook cells only.
5. Generate chart specs/assets focused on deltas:
   - **⛔ Create `chart_specs/*.json` via `chart-creation` BEFORE rendering static chart assets.**
   - before/after valuation bridge;
   - estimate revision chart;
   - thesis status change table;
   - catalyst/risk change timeline;
   - price/multiple performance since baseline.
6. Write report.md explaining the changes since baseline.
7. **⛔ GATE: Do NOT generate `<run>/deck.html` unless I explicitly ask. If HTML is requested, use `html-presentation-author` default builder/template — do not hand-build HTML slides.** Create an HTML presentation only if explicitly requested. The HTML deck must be slide-first, no vertical scroll by default, with navigation, light/dark mode, and HTML-native charts where practical.

Output:
- <run>/report.md
- <run>/deck.html or deck.pptx if requested
- updated chart_specs and charts/diagrams under data/normalized/chart_specs/ and assets/
- source captures and change-log tables under data/
- updated canonical/model/output files only if refreshed numbers are needed

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Earnings Flash Analysis Prompt
```markdown
Run an earnings flash analysis for [TICKER].

Prerequisite: [TICKER] must already have an initial coverage run. Use the latest initial coverage/model as baseline. This is a fast first reaction, usually before a full call transcript is available.

At least use the skills below; use any additional relevant skills if needed:
- workspace-manager: create the earnings-flash run and update manifest.
- earnings-flash-reaction: produce the fast post-release read.
- koyfin-company-research: pull Koyfin actuals/consensus, earnings history, news, estimates, price targets, and available filings/transcripts.
- equity-news-reaction: classify market/news reaction and thesis impact.
- thesis-tracker: flag which thesis pillars and KPIs changed or need follow-up.
- model-data-prep: do not update canonical files unless I ask or the flash explicitly becomes a model update; identify likely files/metrics affected.
- model-update: do not run a full update unless I ask; use only to flag likely model-line changes.
- chart-creation: optional quick chart specs/assets if useful.

Workflow:
1. Fetch the earnings release, shareholder letter, guidance, presentation, 8-K/6-K, and any available Koyfin earnings/news/estimates data.
2. Pull baseline expectations from prior outputs/model extracts/canonical assumptions and Koyfin consensus:
   - revenue;
   - margins;
   - EPS/EBITDA/FCF;
   - segment KPIs;
   - CapEx / FCF / investment intensity;
   - guidance assumptions;
   - key thesis KPIs.
3. Compare actuals vs consensus, company guidance, and our model.
4. Classify the print:
   - clear beat / mixed / miss;
   - guidance raise / maintain / cut;
   - thesis positive / neutral / negative;
   - likely stock reaction and why.
5. Identify what matters for the call and what could change after the transcript.
6. Do not do a full model update unless I ask; list canonical files/metrics and model lines likely to change.

Output:
- <run>/report.md as an earnings flash note
- data/raw and source-normalized captures
- optional quick chart_specs/charts under data/normalized/chart_specs/ and assets/charts/

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Earnings Preview Prompt
```markdown
Run an earnings preview for [TICKER] ahead of the upcoming results.

Prerequisite: [TICKER] must already have an initial coverage run. Use the latest initial coverage/model as baseline. Create a new earnings-preview run.

At least use the skills below; use any additional relevant skills if needed:
- workspace-manager: create the earnings-preview run and update manifest.
- earnings-preview: build the pre-earnings setup, scenario framework, and key metrics to watch.
- koyfin-company-research: pull current consensus, estimate revisions, price target/rating changes, news, filings, transcripts, and multiples.
- thesis-tracker: connect watch items to thesis pillars and KPI thresholds.
- catalyst-calendar: capture earnings date and upcoming related catalysts.
- equity-news-reaction: classify recent news and market setup.
- model-data-prep: update assumptions.json only if a lightweight estimate refresh is needed.
- model-update: only for lightweight estimate refresh if needed.
- chart-creation: generate preview chart_specs/assets where applicable.

Workflow:
1. Fetch current Koyfin consensus, estimate revisions, price target/rating changes, recent news, filings, transcripts, and valuation/multiple data.
2. Use web/news sources and company IR to gather recent developments since the last run.
3. Compare current consensus vs our model outputs/canonical assumptions:
   - revenue and segment metrics;
   - margins;
   - EPS/EBITDA/FCF;
   - CapEx / FCF / investment intensity;
   - guidance ranges;
   - KPIs most likely to move the stock.
4. Build a setup framework:
   - what the market expects;
   - what our model expects;
   - bull/base/bear outcome scenarios;
   - key questions for management;
   - position/thesis implications.
5. Update lightweight canonical assumptions only if needed for the preview; do not overwrite old runs.
6. Generate preview chart specs/assets from outputs/model extracts/canonical data where applicable.

Output:
- <run>/report.md as an earnings preview
- scenario/watch-items table
- key chart_specs/charts under data/normalized/chart_specs/ and assets/charts/
- source captures under data/
- updated assumptions.json/model outputs only if a refresh is explicitly needed

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

## Full Earnings Analysis + Model Update Prompt
```markdown
Run a full post-earnings analysis and model update for [TICKER].

Prerequisite: [TICKER] must already have an initial coverage run. Use the latest initial coverage/model or the run I specify as baseline. Create a new earnings-review or model-update run; do not modify old runs.

At least use the skills below; use any additional relevant skills if needed:
- workspace-manager: create the earnings-review/model-update run and update manifest.
- earnings-analysis: write the full post-call earnings review.
- earnings-reviewer-workflow: orchestrate the complete earnings process when useful.
- koyfin-company-research: pull actuals/consensus, revisions, price targets, news, filings, transcripts, financials, multiples, and peer data.
- model-data-prep: update canonical actuals.json, consensus_estimates.json, model_config.json, and assumptions.json before workbook changes.
- model-update: actualize the reported period and update estimates/guidance from canonical data.
- dcf-model: refresh DCF valuation, scenarios, and sensitivities if valuation changed.
- xlsx-author: update <run>/model.xlsx, outputs.json, and model extracts.
- chart-creation: regenerate affected chart_specs/assets.
- thesis-tracker: update thesis pillars, KPI thresholds, risks, and catalysts.
- equity-news-reaction: classify news/sell-side reaction and market impact.
- html-presentation-author or pptx-author: only if I ask for a presentation.

Workflow:
1. Fetch and organize all earnings data first:
   - earnings release / shareholder letter;
   - presentation;
   - 8-K/6-K and filings;
   - call transcript;
   - Koyfin actuals, estimates, revisions, price target, news, multiples, financials;
   - web/news/sell-side reactions where available.
2. Compare actuals vs:
   - consensus;
   - company guidance;
   - prior model outputs;
   - prior canonical assumptions;
   - thesis KPI thresholds.
3. Write a results analysis:
   - beat/miss table;
   - guidance analysis;
   - segment/KPI analysis;
   - margin/FCF/CapEx analysis;
   - management commentary and transcript takeaways;
   - news/sell-side reaction summary;
   - thesis impact.
4. Update canonical model data.
   - Actualize the reported quarter/year in actuals.json.
   - Update consensus_estimates.json.
   - Update model_config.json if segments/metrics/forecast methods changed.
   - Update assumptions.json for guidance/scenarios/valuation drivers.
5. Update <run>/model.xlsx from canonical data.
   - **⛔ GATE: Must use `xlsx-author` builder (not generic `openpyxl`/`xlsxwriter` calls).**
   - Update Drivers & Assumptions, scenarios, DCF, comps references if any, thesis tracker links, risks/catalysts, and checks.
6. Recalculate and validate the workbook.
7. Regenerate <run>/outputs.json and <run>/data/normalized/model_extracts/ from recalculated workbook cells only.
8. Generate updated `chart_specs/*.json` FIRST (via `chart-creation`), THEN render chart assets to `assets/charts/`. All chart renders trace to specs.
9. Write <run>/report.md as a full earnings review and model update note.
10. **⛔ GATE: Do NOT generate `<run>/deck.html` unless I explicitly ask. If asked, use `html-presentation-author` default builder/template.**

Output:
- <run>/data/normalized/actuals.json, consensus_estimates.json, model_config.json, assumptions.json as needed
- <run>/model.xlsx
- <run>/outputs.json
- <run>/data/normalized/model_extracts/
- <run>/data/normalized/chart_specs/
- <run>/assets/charts/ and/or assets/diagrams/
- <run>/report.md
- optional presentation if requested

Do not modify old runs unless I explicitly ask. For meaningful revisions, create a new run folder.
Use only the subagent delegate. You just think, delegate, review and fix it. Do not make any question use your own reasoning.
```

# Old

## Initiating Coverage
```markdown
Use the initiating-coverage workflow for [TICKER]. Produce:
1. a complete investment report;
2. a thesis tracker with pillars, risks, catalysts and KPIs;
3. a valuation framework;
4. a list of assumptions required for the DCF model.

Use the initiating-coverage skill, but grab the info first from koyfin (using the koyfin skill). Grab all at once, using the script and next if have info missing search the web for additional information or use manual tab-by-tab extraction.
Use one subagent only to grab the koyfin info.
Use multiple subagents to search the web.
```

## Create the DCF
```markdown
Now I want that you create the DCF model in xlsx for [TICKER].
load all skills needed to do this
```

## Creating the Presentation
```markdown
Create an investment committee html presentation for [TICKER] based on the report, thesis tracker and valuation model.
```
