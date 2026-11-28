#!/usr/bin/env node
/**
 * Build a standalone HTML presentation from a deck.spec.json.
 *
 * Usage:
 *   node .agents/skills/html-presentation-author/scripts/build-deck.js <deck.spec.json> <deck.html>
 *
 * Spec shape (deck.spec.json):
 * {
 *   "title":    "MSFT Initial Coverage",
 *   "run_id":   "2026-05-18-initial-coverage",
 *   "slides": [
 *     { "type": "title",     "title": "MSFT Investment Thesis", "subtitle": "May 2026" },
 *     { "type": "bullets",   "title": "Executive Summary", "body": ["- Thesis point 1", "- Thesis point 2"] },
 *     { "type": "cards",     "title": "Key Metrics", "cards": [{"label":"Revenue","value":"$245B","note":"FY26E","trend":"up"}] },
 *     { "type": "chart",     "title": "Revenue Mix", "chart_spec": "./data/normalized/chart_specs/revenue.json" },
 *     { "type": "chart",     "title": "FCF Bridge",  "chart_specs": ["./chart_specs/fcf.json"] },
 *     { "type": "image",     "title": "Peer Comp",  "image": "./assets/charts/peers.png" },
 *     { "type": "images",    "title": "Segment View","images": ["./a.png", "./b.png"] },
 *     { "type": "table",     "title": "Valuation",  "table": { "headers": [...], "rows": [[...], ...] } },
 *     { "type": "html",      "html":  "<h1>Custom</h1><p>Raw HTML slide</p>" }
 *   ]
 * }
 *
 * Slide properties:
 *   type          "title" | "bullets" | "cards" | "chart" | "image" | "images" | "table" | "html" | "end"
 *   title         Slide heading (takeaway)
 *   subtitle      Optional subheading
 *   body          Array of strings: "- " prefix = bullet, else paragraph
 *   cards         Array of {label, value, note?, trend?("up"|"down"|"flat")}
 *   chart_spec    Path to chart spec JSON (resolved relative to spec file dir)
 *   chart_specs   Array of chart spec paths (for two-panel comparison)
 *   image         Single image path (relative to deck.html)
 *   images        Array of image paths
 *   table         { headers: string[], rows: string[][] }
 *   html          Raw HTML (injected as-is)
 *   layout        "default" | "cover" | "chart-right" | "chart-left" | "two-panel" | "end"
 *   footnote      Footer text for the slide
 *   final         If true, treated as closing slide
 *
 * Auto-inferred slide layout:
 *   type=title     -> layout=cover
 *   type=end       -> layout=cover + final class
 *   type=chart     -> layout=chart-right if insight_panel present, else default
 *   type=cards     -> default
 *   Explicit layout always wins.
 */

const fs = require('fs');
const path = require('path');

// ── CLI ──────────────────────────────────────────────────────────
const [specArg, htmlArg] = process.argv.slice(2);
if (!specArg || !htmlArg) {
  console.error('Usage: node build-deck.js <deck.spec.json> <deck.html>');
  process.exit(2);
}
const specPath = path.resolve(specArg);
const htmlPath = path.resolve(htmlArg);
const specDir  = path.dirname(specPath);

const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
validateSpec(spec);

// Resolve the template relative to this script
const templatePath = path.resolve(__dirname, '..', 'references', 'default-deck-template.html');
if (!fs.existsSync(templatePath)) {
  throw new Error(`Template not found: ${templatePath}`);
}
const template = fs.readFileSync(templatePath, 'utf8');

// ── Build slides ─────────────────────────────────────────────────
const sourceSlides = [...spec.slides];

// Normalize legacy slides (no 'type' field) to internal format
const normalizedSlides = sourceSlides.map((s, i) => normalizeSlide(s, i, sourceSlides.length, specDir));

// Auto-append end slide if the last slide is not a closing slide
if (spec.autoFinalSlide !== false && !isClosingSlide(normalizedSlides[normalizedSlides.length - 1])) {
  const endSlide = {
    type: 'end',
    title: 'End',
    subtitle: `Source run: ${spec.run_id || 'N/A'}\nThank you — Q&A`,
    final: true,
  };
  normalizedSlides.push(endSlide);
}

const slidesHtml = normalizedSlides.map((slide, i) => renderSlide(slide, i, specDir)).join('\n');

// ── Assemble final HTML ──────────────────────────────────────────
const html = template
  .replace('{{TITLE}}', escapeHtml(spec.title || 'Presentation'))
  .replace('{{SLIDES}}', slidesHtml)
  .replace('{{RUN_ID}}', escapeHtml(spec.run_id || ''));

fs.mkdirSync(path.dirname(htmlPath), { recursive: true });
fs.writeFileSync(htmlPath, html);
console.log(JSON.stringify({
  status: 'success',
  html: htmlPath,
  slides: sourceSlides.length,
}, null, 2));

// ══════════════════════════════════════════════════════════════════
//  Legacy slide normalization
// ══════════════════════════════════════════════════════════════════

/**
 * Normalize a slide from the legacy initiating-coverage deck.spec schema
 * (slide_number, section, key_message, content_blocks, chart_or_table, source_notes)
 * into the builder's internal format with a 'type' field.
 */
function normalizeSlide(slide, index, totalSlides, specDir) {
  // Already has type — return as-is (backward compat)
  if (slide.type) return slide;

  const norm = { ...slide };
  const sn = slide.slide_number || (index + 1);
  const hasContent = slide.content_blocks && slide.content_blocks.length > 0;
  const cot = slide.chart_or_table || {};
  const hasAsset = !!(cot.primary_asset);
  const cotType = (cot.type || '').toLowerCase();
  const section = (slide.section || '').toLowerCase();

  // ── Infer slide type ──────────────────────────────────────────
  if (slide.final || section.includes('appendix') || section.includes('closing')) {
    norm.type = 'end';
    norm.layout = 'cover';
  } else if (sn === 1 || section.includes('title') || section.includes('recommendation')) {
    norm.type = 'title';
    norm.layout = 'cover';
  } else if (hasContent && hasAsset) {
    norm.type = 'chart';
    norm.layout = slide.layout || 'chart-left'; // content left, image right
  } else if (hasContent && (cotType.includes('table') || cotType.includes('html-native'))) {
    norm.type = 'bullets'; // render structured content_blocks natively
  } else if (hasAsset && !hasContent) {
    norm.type = 'image';
  } else if (hasContent) {
    norm.type = 'bullets';
  } else {
    norm.type = 'bullets';
  }

  // ── Map key_message → subtitle (if not already set) ────────────
  if (slide.key_message && !slide.subtitle) {
    norm.subtitle = slide.key_message;
  }

  // ── Map content_blocks to structured internal fields ───────────
  if (hasContent) {
    norm._contentBlocks = slide.content_blocks;
    // Also produce a flat body for insight panels and fallback rendering
    norm.body = flattenContentBlocks(slide.content_blocks);
  }

  // ── Map chart_or_table ─────────────────────────────────────────
  if (hasAsset) {
    norm.image = cot.primary_asset;
    // If also has secondary assets, combine
    if (cot.secondary_assets && cot.secondary_assets.length) {
      norm.images = [cot.primary_asset, ...cot.secondary_assets];
    }
  }
  if (cot.source_output_keys && cot.source_output_keys.length) {
    norm.source_output_keys = cot.source_output_keys;
  }
  // Preserve chart_or_table for traceability in renderInsightPanel
  norm._chartOrTable = cot;

  // ── Map source_notes → footnote ────────────────────────────────
  if (slide.source_notes && slide.source_notes.length) {
    norm.footnote = slide.source_notes.join(' | ');
  }

  // ── Parse build_notes for layout hints (only when layout not already inferred) ──
  if (!norm.layout && slide.build_notes_for_html_presentation_author) {
    const notes = Array.isArray(slide.build_notes_for_html_presentation_author)
      ? slide.build_notes_for_html_presentation_author.join(' ').toLowerCase()
      : String(slide.build_notes_for_html_presentation_author).toLowerCase();
    // Only apply two-panel when slide has multiple chart_specs (not for legacy content+image)
    if (notes.includes('two-panel') && norm.type === 'chart' && (slide.chart_specs || slide.chart_spec)) {
      norm.layout = 'two-panel';
    }
  }

  // ── Build insight_html for chart slides (content in left rail) ─
  if (norm.type === 'chart' && hasContent) {
    norm.insight_html = renderContentBlocks(slide.content_blocks, norm.source_output_keys);
  }

  return norm;
}

/**
 * Flatten structured content_blocks into a bullet/paragraph list
 * suitable for renderBody(). Uses **Heading** markers for block titles.
 */
function flattenContentBlocks(blocks) {
  const lines = [];
  for (const block of blocks) {
    if (!block) continue;
    if (block.heading) {
      lines.push(`**${block.heading}**`);
    }
    if (block.bullets) {
      for (const b of block.bullets) {
        lines.push(`- ${b}`);
      }
    }
    if (block.body) {
      if (Array.isArray(block.body)) {
        lines.push(...block.body);
      } else {
        lines.push(String(block.body));
      }
    }
    if (block.cards) {
      // Inline cards as bullet lines for flat rendering
      for (const c of block.cards) {
        lines.push(`- ${c.label || ''}: ${c.value || ''}${c.note ? ' (' + c.note + ')' : ''}`);
      }
    }
  }
  return lines;
}

/**
 * Render structured content_blocks as HTML cards with headings and bullets.
 * Each content_block → a card with heading + bullet list.
 */
function renderContentBlocks(blocks, sourceOutputKeys) {
  if (!blocks || blocks.length === 0) return '';
  const parts = [];
  for (const block of blocks) {
    if (!block) continue;
    let html = '<div class="content-block">';
    if (block.heading) {
      html += `<h3 class="content-block-heading">${escapeHtml(block.heading)}</h3>`;
    }
    if (block.bullets && block.bullets.length) {
      html += '<ul class="content-block-bullets">';
      for (const b of block.bullets) {
        html += `<li>${escapeHtml(b)}</li>`;
      }
      html += '</ul>';
    }
    if (block.body) {
      const bodyLines = Array.isArray(block.body) ? block.body : [String(block.body)];
      for (const line of bodyLines) {
        if (String(line).trim()) {
          html += `<p>${escapeHtml(String(line).trim())}</p>`;
        }
      }
    }
    if (block.cards) {
      html += renderCards(block.cards);
    }
    html += '</div>';
    parts.push(html);
  }
  return `<div class="content-blocks">${parts.join('\n')}</div>`;
}

// ══════════════════════════════════════════════════════════════════
//  Renderers
// ══════════════════════════════════════════════════════════════════

function renderSlide(slide, index, specDir) {
  const type = slide.type || 'bullets';
  const layout = slide.layout || inferLayout(slide);
  const finalClass = slide.final ? ' slide-end' : '';

  // Section badge for legacy slides
  const sectionBadge = slide.section ? `<div class="section-badge">${escapeHtml(slide.section)}</div>` : '';

  // Key message as thesis subtitle (legacy format); avoid dup with subtitle
  let keyMessageHtml = '';
  let subtitleHtml = '';
  if (slide.key_message || slide.subtitle) {
    const km = slide.key_message || '';
    const sub = slide.subtitle || '';
    if (km) {
      keyMessageHtml = `<p class="key-message">${escapeHtml(km)}</p>`;
    }
    // Only render subtitle if it differs from key_message
    if (sub && sub !== km) {
      subtitleHtml = `<p class="subtitle">${renderMultiline(sub)}</p>`;
    }
  }

  const titleHtml    = slide.title    ? `<h1>${escapeHtml(slide.title)}</h1>` : '';
  const headerHtml    = sectionBadge + titleHtml + keyMessageHtml + subtitleHtml;

  let bodyHtml = '';
  let chartPanelHtml  = '';
  let insightPanelHtml = '';

  switch (type) {
    case 'title':
    case 'end':
      // Center-only: header is enough; optional body below
      bodyHtml = renderBody(slide.body);
      break;

    case 'bullets':
      bodyHtml = slide._contentBlocks
        ? renderContentBlocks(slide._contentBlocks, slide.source_output_keys)
        : renderBody(slide.body);
      break;

    case 'cards':
      bodyHtml = renderCards(slide.cards);
      break;

    case 'chart': {
      const chartContent = renderCharts(slide, specDir);
      const insight = renderInsightPanel(slide);
      if (layout === 'chart-right' || layout === 'chart-left') {
        chartPanelHtml   = `<div class="chart-panel">${chartContent}</div>`;
        // Fallback: if no insight_html was pre-rendered, render content_blocks directly
        const insightBody = insight || (slide._contentBlocks ? renderContentBlocks(slide._contentBlocks, slide.source_output_keys) : '');
        insightPanelHtml = `<div class="insight-panel">${headerHtml}${insightBody}</div>`;
        const { attrs, footnoteHtml } = buildSectionFooter(slide);
        return `<section class="slide slide-layout-${layout}${finalClass}"${attrs}>${chartPanelHtml}${insightPanelHtml}${footnoteHtml}</section>`;
      }
      if (layout === 'two-panel') {
        chartPanelHtml = `<div class="chart-panel">${chartContent}</div>`;
        const { attrs, footnoteHtml } = buildSectionFooter(slide);
        return `<section class="slide slide-layout-two-panel${finalClass}"${attrs}>${headerHtml}${chartPanelHtml}${footnoteHtml}</section>`;
      }
      // default layout: chart below header
      bodyHtml = chartContent;
      break;
    }

    case 'image': {
      const imgPath = slide.image || (slide.images ? slide.images[0] : '');
      bodyHtml = `<img class="slide-image" src="${escapeAttr(imgPath)}" alt="${escapeAttr(slide.title || 'slide image')}" />`;
      break;
    }

    case 'images': {
      const imgs = slide.images || [];
      if (imgs.length === 1) {
        bodyHtml = `<img class="slide-image" src="${escapeAttr(imgs[0])}" alt="${escapeAttr(slide.title || 'slide image')}" />`;
      } else if (imgs.length === 2) {
        bodyHtml = `<div class="image-2up">${imgs.map(img => `<img class="slide-image" src="${escapeAttr(img)}" alt="${escapeAttr(slide.title || 'slide image')}" />`).join('')}</div>`;
      } else {
        bodyHtml = `<div class="image-2up">${imgs.map(img => `<img class="slide-image" src="${escapeAttr(img)}" alt="${escapeAttr(slide.title || 'slide image')}" />`).join('')}</div>`;
      }
      break;
    }

    case 'table':
      bodyHtml = renderTable(slide.table, slide.footnote);
      break;

    case 'html':
      // Raw HTML — inject as-is (caller is responsible for safe content)
      const { attrs: htmlAttrs, footnoteHtml: htmlFn } = buildSectionFooter(slide);
      return `<section class="slide slide-layout-${layout}${finalClass}"${htmlAttrs}>${headerHtml}${slide.html || ''}${htmlFn}</section>`;

    default:
      bodyHtml = slide._contentBlocks
        ? renderContentBlocks(slide._contentBlocks, slide.source_output_keys)
        : renderBody(slide.body);
      break;
  }

  // Source output keys as data attributes for traceability
  const { attrs: sourceKeyAttr, footnoteHtml } = buildSectionFooter(slide);
  return `<section class="slide slide-layout-${layout}${finalClass}"${sourceKeyAttr}>${headerHtml}${bodyHtml}${footnoteHtml}</section>`;
}

function inferLayout(slide) {
  if (slide.layout) return slide.layout;
  const type = slide.type || 'bullets';
  if (type === 'title' || type === 'end') return 'cover';
  if (type === 'chart') {
    // If there's an insight/bullet panel alongside chart, use chart-right
    if (slide.insight_title || slide.insight_body || slide.insight_cards) return 'chart-right';
    if (slide.chart_specs && Array.isArray(slide.chart_specs) && slide.chart_specs.length >= 2) return 'two-panel';
    return 'default';
  }
  return 'default';
}

// ── Body rendering ───────────────────────────────────────────────

function renderBody(body) {
  if (!body) return '';
  const lines = Array.isArray(body) ? body : String(body).split('\n');
  const out = [];
  let inList = false;

  for (const raw of lines) {
    const line = String(raw).trim();
    if (!line) {
      if (inList) { out.push('</ul>'); inList = false; }
      continue;
    }

    // Detect **Heading** markers (from flattened content_blocks)
    const headingMatch = line.match(/^\*\*(.+?)\*\*$/);
    if (headingMatch) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<h3 class="content-block-heading">${escapeHtml(headingMatch[1])}</h3>`);
      continue;
    }

    if (line.startsWith('- ') || line.startsWith('* ')) {
      if (!inList) { out.push('<ul>'); inList = true; }
      out.push(`<li>${escapeHtml(line.slice(2))}</li>`);
    } else {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<p>${escapeHtml(line)}</p>`);
    }
  }
  if (inList) out.push('</ul>');
  return out.join('\n');
}

// ── Cards ────────────────────────────────────────────────────────

function renderCards(cards) {
  if (!cards || cards.length === 0) return '';
  const items = cards.map(c => {
    const trendClass = c.trend === 'up' ? 'trend-up' : (c.trend === 'down' ? 'trend-down' : '');
    const trendHtml  = c.trend ? `<span class="card-trend ${trendClass}">${c.trend === 'up' ? '▲' : (c.trend === 'down' ? '▼' : '—')}</span>` : '';
    const noteHtml   = c.note  ? `<div class="card-note">${escapeHtml(c.note)}</div>` : '';
    return `<div class="metric-card">
      <div class="card-label">${escapeHtml(c.label)}</div>
      <div class="card-value">${escapeHtml(String(c.value))}${trendHtml}</div>
      ${noteHtml}
    </div>`;
  }).join('\n');
  return `<div class="cards-grid">${items}</div>`;
}

// ── Section footer helper (attrs + footnote for traceability) ───

/**
 * Build data-source-keys attribute and footnote HTML for a slide.
 * Returns { attrs, footnoteHtml } for inclusion in <section> tag.
 */
function buildSectionFooter(slide) {
  const sourceKeys = slide.source_output_keys;
  const attrs = (sourceKeys && sourceKeys.length)
    ? ` data-source-keys="${escapeAttr(sourceKeys.join(','))}"`
    : '';
  const footnoteHtml = slide.footnote ? `<div class="slide-footnote">${escapeHtml(slide.footnote)}</div>` : '';
  return { attrs, footnoteHtml };
}

// ── Insight panel (right rail for chart slides) ──────────────────

function renderInsightPanel(slide) {
  const parts = [];
  if (slide.insight_title)    parts.push(`<h2>${escapeHtml(slide.insight_title)}</h2>`);
  if (slide.insight_body)     parts.push(renderBody(slide.insight_body));
  if (slide.insight_cards)    parts.push(renderCards(slide.insight_cards));
  if (slide.insight_html)     parts.push(slide.insight_html); // raw
  return parts.join('\n');
}

// ── Charts ───────────────────────────────────────────────────────

function renderCharts(slide, specDir) {
  const specs = [];

  // Single chart_spec path
  if (slide.chart_spec) {
    specs.push(resolveChartSpec(slide.chart_spec, specDir));
  }
  // chart_specs array
  if (slide.chart_specs && Array.isArray(slide.chart_specs)) {
    for (const s of slide.chart_specs) {
      specs.push(resolveChartSpec(s, specDir));
    }
  }

  if (specs.length === 0) {
    // No chart data: show image if provided as fallback
    if (slide.image) return `<img class="slide-image" src="${escapeAttr(slide.image)}" alt="${escapeAttr(slide.title || 'chart')}" />`;
    return '<p class="subtitle">(No chart data provided)</p>';
  }

  return specs.map(s => renderChartSVG(s)).join('\n');
}

function resolveChartSpec(chartRef, specDir) {
  // If it's a string path, load it; if it's an object, use inline
  if (typeof chartRef === 'object' && chartRef !== null) return chartRef;
  const p = path.resolve(specDir, String(chartRef));
  try {
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch (e) {
    console.warn(`Warning: cannot load chart spec ${chartRef}: ${e.message}`);
    return null;
  }
}

/**
 * Render a chart spec as an inline SVG.
 * Supports chart_type: "bar", "column", "line", "stacked-bar", "pie".
 */
function renderChartSVG(spec) {
  if (!spec) return '<p class="subtitle">(Chart data unavailable)</p>';

  const chartType = spec.chart_type || 'bar';
  const title     = spec.title || '';
  const width     = spec.width  || 700;
  const height    = spec.height || 420;
  const margin    = { top: 40, right: 40, bottom: 60, left: 70 };
  const plotW     = width  - margin.left - margin.right;
  const plotH     = height - margin.top  - margin.bottom;

  const series    = spec.series || [];
  const colors    = spec.colors || ['#2563eb', '#16a34a', '#dc2626', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316'];

  // Collect all category labels across all series
  const categories = [];
  const categorySet = new Set();
  for (const s of series) {
    if (s.data && Array.isArray(s.data)) {
      for (const d of s.data) {
        const cat = (d && d.label !== undefined) ? String(d.label) : String(typeof d === 'object' ? d.x || d[0] : d);
        if (!categorySet.has(cat)) {
          categorySet.add(cat);
          categories.push(cat);
        }
      }
    }
  }

  // Determine value extent
  let allValues = [];
  for (const s of series) {
    if (s.data && Array.isArray(s.data)) {
      for (const d of s.data) {
        const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d;
        allValues.push(Number(v) || 0);
      }
    }
  }
  const yMin = 0;
  const yMax = allValues.length > 0 ? Math.max(...allValues) : 100;
  const yExtent = yMax - yMin || 1;

  // Scale helpers
  function xScale(i) {
    if (chartType === 'bar' || chartType === 'column' || chartType === 'stacked-bar') {
      const perBand = plotW / Math.max(categories.length, 1);
      return margin.left + i * perBand + perBand / 2;
    }
    // line: evenly space
    return margin.left + (categories.length > 1 ? (i / (categories.length - 1)) * plotW : plotW / 2);
  }
  function yScale(v) { return margin.top + plotH - ((Number(v) - yMin) / yExtent) * plotH; }

  // Preserve as-is: ensure consistent baseline
  const zeroY = yScale(0);

  let svgContent = '';

  switch (chartType) {
    case 'bar': {
      const numSeries = series.length;
      const groupWidth = plotW / Math.max(categories.length, 1);
      const barWidth = (groupWidth * 0.7) / Math.max(numSeries, 1);
      const barGap = groupWidth * 0.15;
      series.forEach((s, si) => {
        const color = colors[si % colors.length];
        (s.data || []).forEach((d, di) => {
          const label = (d && d.label !== undefined) ? String(d.label) : String(typeof d === 'object' ? d.x || d[0] : d);
          const ci = categories.indexOf(label);
          if (ci === -1) return;
          const x = xScale(ci) - (numSeries > 1 ? ((numSeries - 1) / 2 - si) * barWidth : 0) - barWidth / 2;
          const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d;
          const h = (Number(v) / yExtent) * plotH;
          svgContent += `<rect x="${x}" y="${yScale(v)}" width="${barWidth}" height="${h}" fill="${color}" rx="2" />`;
        });
      });
      // Legend
      if (series.length > 1) {
        series.forEach((s, i) => {
          svgContent += `<rect x="${margin.left + i * 120}" y="${height - 15}" width="12" height="12" fill="${colors[i % colors.length]}" rx="2" />`;
          svgContent += `<text x="${margin.left + i * 120 + 18}" y="${height - 4}" font-size="11" fill="var(--text)">${escapeXml(s.name)}</text>`;
        });
      }
      break;
    }

    case 'column':
    case 'stacked-bar': {
      const numSeries = series.length;
      const groupWidth = plotW / Math.max(categories.length, 1);
      const barWidth = groupWidth * 0.8;
      const barX = (i) => margin.left + i * groupWidth + groupWidth * 0.1;

      if (chartType === 'stacked-bar') {
        // Stacked: accumulate positive values
        for (let ci = 0; ci < categories.length; ci++) {
          let accumY = zeroY;
          for (let si = 0; si < series.length; si++) {
            const s = series[si];
            const d = (s.data || [])[ci];
            const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : (d || 0);
            const val = Math.abs(Number(v) || 0);
            const h = (val / yExtent) * plotH;
            svgContent += `<rect x="${barX(ci)}" y="${accumY - h}" width="${barWidth}" height="${h}" fill="${colors[si % colors.length]}" rx="1" />`;
            accumY -= h;
          }
        }
      } else {
        // Grouped column
        const perBar = barWidth / Math.max(numSeries, 1);
        for (let ci = 0; ci < categories.length; ci++) {
          for (let si = 0; si < series.length; si++) {
            const s = series[si];
            const d = (s.data || [])[ci];
            const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : (d || 0);
            const val = Number(v) || 0;
            const h = (val / yExtent) * plotH;
            svgContent += `<rect x="${barX(ci) + si * perBar}" y="${yScale(val)}" width="${perBar * 0.85}" height="${h}" fill="${colors[si % colors.length]}" rx="1" />`;
          }
        }
      }

      // Legend
      if (series.length > 1) {
        series.forEach((s, i) => {
          svgContent += `<rect x="${margin.left + i * 120}" y="${height - 15}" width="12" height="12" fill="${colors[i % colors.length]}" rx="2" />`;
          svgContent += `<text x="${margin.left + i * 120 + 18}" y="${height - 4}" font-size="11" fill="var(--text)">${escapeXml(s.name)}</text>`;
        });
      }
      break;
    }

    case 'line': {
      series.forEach((s, si) => {
        const color = colors[si % colors.length];
        let pathD = '';
        (s.data || []).forEach((d, di) => {
          const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d;
          const x = xScale(di);
          const y = yScale(Number(v) || 0);
          pathD += (di === 0 ? 'M' : 'L') + `${x},${y} `;
        });
        if (pathD) {
          svgContent += `<path d="${pathD}" fill="none" stroke="${color}" stroke-width="2.5" />`;
          // Dots
          (s.data || []).forEach((d, di) => {
            const v = typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d;
            const x = xScale(di);
            const y = yScale(Number(v) || 0);
            svgContent += `<circle cx="${x}" cy="${y}" r="3.5" fill="${color}" />`;
          });
        }
      });
      // Legend
      series.forEach((s, i) => {
        svgContent += `<line x1="${margin.left + i * 120}" y1="${height - 10}" x2="${margin.left + i * 120 + 20}" y2="${height - 10}" stroke="${colors[i % colors.length]}" stroke-width="2.5" />`;
        svgContent += `<text x="${margin.left + i * 120 + 25}" y="${height - 4}" font-size="11" fill="var(--text)">${escapeXml(s.name)}</text>`;
      });
      break;
    }

    case 'pie': {
      const cx = margin.left + plotW / 2;
      const cy = margin.top + plotH / 2;
      const r = Math.min(plotW, plotH) / 2 - 10;
      let total = 0;
      const data = series[0] ? series[0].data || [] : [];
      for (const d of data) {
        total += Number(typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d);
      }
      let angle = 0;
      data.forEach((d, i) => {
        const v = Number(typeof d === 'object' ? (d.y ?? d.value ?? d[1] ?? 0) : d);
        const slice = (v / total) * 2 * Math.PI;
        const x1 = cx + r * Math.sin(angle);
        const y1 = cy - r * Math.cos(angle);
        const x2 = cx + r * Math.sin(angle + slice);
        const y2 = cy - r * Math.cos(angle + slice);
        const large = slice > Math.PI ? 1 : 0;
        svgContent += `<path d="M${cx},${cy} L${x1},${y1} A${r},${r} 0 ${large},1 ${x2},${y2} Z" fill="${colors[i % colors.length]}" />`;
        // Label
        const midAngle = angle + slice / 2;
        const labelR = r * 0.65;
        const lx = cx + labelR * Math.sin(midAngle);
        const ly = cy - labelR * Math.cos(midAngle);
        const pct = ((v / total) * 100).toFixed(0) + '%';
        const lbl = (d && d.label) || '';
        svgContent += `<text x="${lx}" y="${ly}" font-size="11" fill="white" text-anchor="middle" dominant-baseline="central">${pct}</text>`;
        angle += slice;
      });
      // Legend
      data.forEach((d, i) => {
        const lbl = (d && d.label) || `Slice ${i + 1}`;
        svgContent += `<rect x="${margin.left}" y="${cy + r + 15 + i * 20}" width="12" height="12" fill="${colors[i % colors.length]}" rx="2" />`;
        svgContent += `<text x="${margin.left + 18}" y="${cy + r + 25 + i * 20}" font-size="11" fill="var(--text)">${escapeXml(lbl)}</text>`;
      });
      break;
    }

    default:
      return `<div class="chart-container"><p class="subtitle">Unsupported chart type: ${escapeHtml(chartType)}</p></div>`;
  }

  // Axes for non-pie charts
  if (chartType !== 'pie') {
    // Y-axis
    svgContent += `<line x1="${margin.left}" y1="${margin.top}" x2="${margin.left}" y2="${margin.top + plotH}" stroke="var(--grid)" stroke-width="1" />`;
    // X-axis
    svgContent += `<line x1="${margin.left}" y1="${margin.top + plotH}" x2="${margin.left + plotW}" y2="${margin.top + plotH}" stroke="var(--grid)" stroke-width="1" />`;
    // Y ticks
    const yTicks = 5;
    for (let i = 0; i <= yTicks; i++) {
      const y = margin.top + (plotH / yTicks) * i;
      const val = yMax - (yExtent / yTicks) * i;
      svgContent += `<text x="${margin.left - 8}" y="${y + 4}" font-size="11" fill="var(--muted)" text-anchor="end">${formatNum(val, spec.unit)}</text>`;
      if (i > 0) svgContent += `<line x1="${margin.left}" y1="${y}" x2="${margin.left + plotW}" y2="${y}" stroke="var(--grid)" stroke-width="0.5" stroke-dasharray="4,4" />`;
    }
    // X labels
    categories.forEach((cat, i) => {
      const x = xScale(i);
      svgContent += `<text x="${x}" y="${margin.top + plotH + 20}" font-size="11" fill="var(--muted)" text-anchor="middle">${escapeXml(cat)}</text>`;
    });
  }

  // Title
  if (title) {
    svgContent = `<text x="${width / 2}" y="20" font-size="14" fill="var(--muted)" text-anchor="middle">${escapeXml(title)}</text>` + svgContent;
  }

  // Unit / source line
  if (spec.unit) {
    svgContent += `<text x="${margin.left}" y="${height - 6}" font-size="10" fill="var(--muted)" text-anchor="start">Unit: ${escapeXml(spec.unit)}</text>`;
  }

  return `<div class="chart-container"><svg viewBox="0 0 ${width} ${height}" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" style="max-width:100%;max-height:65vh;">${svgContent}</svg></div>`;
}

// ── Table ────────────────────────────────────────────────────────

function renderTable(table, footnote) {
  if (!table) return '';
  const headers = table.headers || [];
  const rows    = table.rows    || [];
  const caption = table.caption || footnote || '';

  const thead = headers.length > 0
    ? `<thead><tr>${headers.map(h => `<th>${escapeHtml(String(h))}</th>`).join('')}</tr></thead>`
    : '';
  const tbody = `<tbody>${rows.map(row =>
    `<tr>${row.map(cell => `<td>${escapeHtml(String(cell))}</td>`).join('')}</tr>`
  ).join('\n')}</tbody>`;
  const captionHtml = caption ? `<caption>${escapeHtml(caption)}</caption>` : '';

  return `<table class="data-table">${captionHtml}${thead}${tbody}</table>`;
}

// ── Helpers ──────────────────────────────────────────────────────

function renderMultiline(text) {
  return String(text).split('\n').map(line => escapeHtml(line.trim())).filter(Boolean).join('<br>');
}

function isClosingSlide(slide) {
  if (!slide) return false;
  if (slide.type === 'end' || slide.final) return true;
  const text = `${slide.title || ''} ${slide.subtitle || ''} ${(slide.body || []).join(' ')}`.toLowerCase();
  return /\b(end|q\s*&?\s*a|questions\?|thank you|closing|appendix)\b/i.test(text);
}

function escapeHtml(value) {
  if (value === null || value === undefined) return '';
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function escapeXml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function escapeAttr(value) {
  return String(value).replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function formatNum(value, unit) {
  const v = Number(value);
  if (v === 0) return '0';
  if (Math.abs(v) >= 1e9) return (v / 1e9).toFixed(1) + 'B';
  if (Math.abs(v) >= 1e6) return (v / 1e6).toFixed(1) + 'M';
  if (Math.abs(v) >= 1e3) return (v / 1e3).toFixed(1) + 'K';
  if (Number.isInteger(v)) return v.toString();
  return v.toFixed(1);
}

// ── Validation ───────────────────────────────────────────────────

function validateSpec(spec) {
  if (!spec) throw new Error('deck.spec.json is empty');
  if (!Array.isArray(spec.slides) || spec.slides.length === 0) {
    throw new Error('deck.spec.json must include a non-empty "slides" array');
  }
}
