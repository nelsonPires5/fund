#!/usr/bin/env python3
"""
render_chart_spec.py — Canonical chart-spec renderer.

Reads one chart_spec JSON file (or a directory of them), validates required
fields, and emits PNG / SVG / standalone HTML outputs.

Supports: bar_line, stacked_bar, line, heatmap, football_field, stock_target,
          table (metric cards fallback).

Style conventions enforced (see ../../references/style/chart-style-guide.md):
  - title / subtitle / legend / source never overlap
  - legend outside plot area (right, top if crowded)
  - actual vs. estimate visually distinct (solid / dashed)
  - source/path footer on every rendered image
  - data labels when readable (≤10 points per series)

Usage:
  python render_chart_spec.py <spec.json> [...]                     # single file(s)
  python render_chart_spec.py <dir/> [--glob '*.json']             # directory
  python render_chart_spec.py <spec.json> --formats png,svg        # subset
  python render_chart_spec.py <spec.json> --output-dir /tmp/out    # output dir

Dependencies: matplotlib >= 3.5, numpy
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.lines import Line2D


# ---------------------------------------------------------------------------
# Color palette and style constants
# ---------------------------------------------------------------------------

# Base palette consistent with the style guide's segment-color convention
PALETTE = [
    "#4472C4",  # blue
    "#ED7D31",  # orange
    "#70AD47",  # green
    "#FFC000",  # gold
    "#5B9BD5",  # light blue
    "#A5A5A5",  # grey
    "#264478",  # dark blue
    "#9B59B6",  # purple
    "#E74C3C",  # red
    "#1ABC9C",  # teal
]

ACTUAL_ALPHA = 1.0
ESTIMATE_ALPHA = 0.65
DASHED_LINESTYLE = (0, (6, 3))  # dashes for estimate periods
FIG_DPI = 150
TITLE_SIZE = 14
SUBTITLE_SIZE = 10
SOURCE_SIZE = 7
TICK_SIZE = 9
LABEL_SIZE = 8
LEGEND_SIZE = 9

# Default output dimensions (inches)
DEFAULT_FIGSIZE = (10, 5.5)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _is_estimate_mask(series: Dict[str, Any], idx: int) -> bool:
    """Return True if data point at idx is an estimate."""
    mask = series.get("estimate_mask")
    if mask and idx < len(mask):
        return bool(mask[idx])
    label = series.get("x_labels")  # sometimes labels carry "E" suffix
    return False


def _fmt_value(val, fmt: str = "") -> str:
    """Format a numeric value for data labels."""
    if val is None:
        return ""
    if fmt == "percent":
        return f"{val:.1f}%"
    if fmt == "currency":
        abs_val = abs(val)
        if abs_val >= 1000:
            return f"{val:,.0f}"
        return f"{val:,.1f}"
    if fmt == "multiple":
        return f"{val:.1f}x"
    if isinstance(val, float):
        return f"{val:,.1f}"
    return str(val)


def _pick_axis_label(spec: Dict[str, Any], axis: str) -> str:
    unit = spec.get("unit", "")
    return unit if unit else ""


def _source_footer(spec: Dict[str, Any]) -> str:
    """Build source/path footer string."""
    parts = []
    for s in spec.get("sources", []):
        name = s.get("name", "")
        typ = s.get("type", "")
        note = s.get("note", "")
        label = name
        if typ:
            label += f" ({typ})"
        if note:
            label += f": {note}"
        parts.append(label)
    src_str = "; ".join(parts) if parts else "Source: model outputs"
    return f"Source: {src_str}"


def _validate_spec(spec: Dict[str, Any]) -> List[str]:
    """Return list of validation error messages (empty = valid)."""
    errors = []
    for key in ("id", "title", "chart_type"):
        if key not in spec or not spec[key]:
            errors.append(f"Missing required field: {key}")
    chart_type = spec.get("chart_type", "")
    supported = {"bar_line", "stacked_bar", "line", "heatmap",
                 "football_field", "stock_target", "table"}
    if chart_type and chart_type not in supported:
        errors.append(f"Unsupported chart_type: {chart_type}. Supported: {sorted(supported)}")
    if chart_type in ("bar_line", "stacked_bar", "line"):
        series = spec.get("series") or spec.get("bar_series", []) + spec.get("line_series", [])
        if not series:
            errors.append("Chart type requires 'series' (bar_line requires bar_series or line_series)")
    return errors


def _apply_style(fig: plt.Figure, ax: plt.Axes, spec: Dict[str, Any],
                 legend_ax: Optional[plt.Axes] = None) -> None:
    """Apply consistent title/subtitle/legend/source layout."""
    title = spec.get("title", "")
    subtitle = spec.get("subtitle", "")
    source = _source_footer(spec)

    # Title area
    if subtitle:
        fig.suptitle(title, fontsize=TITLE_SIZE, fontweight="bold", x=0.02, ha="left", y=0.98)
        ax.set_title(subtitle, fontsize=SUBTITLE_SIZE, fontstyle="italic",
                     color="#555555", loc="left", pad=2)
    else:
        ax.set_title(title, fontsize=TITLE_SIZE, fontweight="bold", loc="left")

    # Source footer
    fig.text(0.02, 0.01, source, fontsize=SOURCE_SIZE, color="#888888", ha="left",
             va="bottom", fontstyle="italic")

    # Legend – defer to caller if they set it; else place outside right
    legend_target = legend_ax if legend_ax else ax
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        legend_target.legend(handles, labels, fontsize=LEGEND_SIZE,
                             loc="upper left", bbox_to_anchor=(1.01, 1.0),
                             frameon=False, borderaxespad=0)

    # Grid
    ax.grid(True, which="major", axis="y", linestyle=":", color="#CCCCCC", alpha=0.6)
    ax.set_axisbelow(True)


def _save_outputs(fig: plt.Figure, spec: Dict[str, Any], output_base: Path,
                  formats: List[str]) -> Dict[str, str]:
    """Save figure to requested formats; return path map."""
    paths: Dict[str, str] = {}
    _ensure_dir(output_base.parent)

    if "png" in formats:
        png_path = str(output_base) + ".png"
        fig.savefig(png_path, dpi=FIG_DPI, bbox_inches="tight",
                    facecolor="white", edgecolor="none")
        paths["png"] = png_path

    if "svg" in formats:
        svg_path = str(output_base) + ".svg"
        fig.savefig(svg_path, format="svg", bbox_inches="tight",
                    facecolor="white", edgecolor="none")
        paths["svg"] = svg_path

    if "html" in formats:
        html_path = str(output_base) + ".html"
        # Write standalone HTML embedding the SVG inline
        svg_buf = str(output_base) + ".tmp.svg"
        fig.savefig(svg_buf, format="svg", bbox_inches="tight",
                    facecolor="white", edgecolor="none")
        with open(svg_buf, "r") as f:
            svg_content = f.read()
        os.remove(svg_buf)

        title = spec.get("title", "Chart")
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  body {{ margin: 0; padding: 20px; background: #fff; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
  .chart-container {{ max-width: 1100px; margin: 0 auto; }}
  .chart-container svg {{ width: 100%; height: auto; }}
</style>
</head>
<body>
  <div class="chart-container">
    {svg_content}
  </div>
</body>
</html>"""
        with open(html_path, "w") as f:
            f.write(html)
        paths["html"] = html_path

    # Patch spec outputs
    spec.setdefault("outputs", {}).update(paths)
    return paths


# ---------------------------------------------------------------------------
# Per-chart-type renderers
# ---------------------------------------------------------------------------

def _render_bar_line(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Revenue bars + growth line on dual axes."""
    ax1 = fig.add_subplot(111)

    bar_series = spec.get("bar_series", [])
    line_series = spec.get("line_series", [])
    x_labels = spec.get("x_labels", [])
    n = len(x_labels)
    x = np.arange(n)

    # Bars
    width = 0.55
    for i, bs in enumerate(bar_series):
        data = [d if d is not None else 0 for d in bs.get("data", [])]
        mask = bs.get("estimate_mask", [False] * len(data))
        color = bs.get("color", PALETTE[i % len(PALETTE)])
        # Split actual/estimate for visual distinction if mixed
        actual_data = [d if not (mask[j] if j < len(mask) else False) else 0 for j, d in enumerate(data)]
        est_data = [d if (mask[j] if j < len(mask) else False) else 0 for j, d in enumerate(data)]
        bars_actual = ax1.bar(x, actual_data, width, color=color, alpha=ACTUAL_ALPHA, label=bs.get("name", ""))
        if any(est_data):
            ax1.bar(x, est_data, width, color=color, alpha=ESTIMATE_ALPHA,
                    hatch="///", label="_nolegend_")

    # Data labels on bars
    for bs in bar_series:
        data = bs.get("data", [])
        fmt = bs.get("format", "currency")
        for j, d in enumerate(data):
            if d and d != 0 and n <= 10:
                ax1.text(x[j], d, _fmt_value(d, fmt), ha="center", va="bottom",
                         fontsize=LABEL_SIZE, color="#333333", rotation=0)

    ax1.set_xticks(x)
    ax1.set_xticklabels(x_labels, fontsize=TICK_SIZE, rotation=30, ha="right")
    ax1.set_ylabel(_pick_axis_label(spec, "left"), fontsize=TICK_SIZE)
    ax1.tick_params(axis="y", labelsize=TICK_SIZE)

    # Line on secondary axis
    if line_series:
        ax2 = ax1.twinx()
        for i, ls in enumerate(line_series):
            data = ls.get("data", [])
            mask = ls.get("estimate_mask", [False] * len(data))
            color = ls.get("color", PALETTE[(len(bar_series) + i) % len(PALETTE)])
            # Plot actual portion solid, estimate dashed
            actual_x, actual_y = [], []
            est_x, est_y = [], []
            for j, d in enumerate(data):
                is_est = mask[j] if j < len(mask) else False
                if is_est:
                    est_x.append(x[j])
                    est_y.append(d)
                else:
                    actual_x.append(x[j])
                    actual_y.append(d)
            # Draw connecting line across all points
            line = ax2.plot(x, data, color=color, marker="o", markersize=5,
                           linewidth=2, label=ls.get("name", ""), zorder=5)
            # Overlay dashed portion for estimates
            if len(est_x) >= 2:
                ax2.plot(est_x, est_y, color=color, linestyle=DASHED_LINESTYLE,
                        linewidth=2, marker="o", markersize=5, alpha=ESTIMATE_ALPHA, zorder=5)
            elif len(est_x) == 1:
                # Single estimate point: mark with dashed indicator
                pass

            # Data labels on line
            fmt = ls.get("format", "percent")
            for j, d in enumerate(data):
                if d is not None and n <= 10:
                    ax2.annotate(_fmt_value(d, fmt), (x[j], d),
                                textcoords="offset points", xytext=(0, 8),
                                ha="center", fontsize=LABEL_SIZE, color=color)

        ax2.set_ylabel(_pick_axis_label(spec, "right"), fontsize=TICK_SIZE)
        ax2.tick_params(axis="y", labelsize=TICK_SIZE)

    _apply_style(fig, ax1, spec)
    return ax1


def _render_stacked_bar(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Stacked bar chart with optional total labels."""
    ax = fig.add_subplot(111)
    series_list = spec.get("series", [])
    x_labels = spec.get("x_labels", [])
    n = len(x_labels)
    x = np.arange(n)
    width = 0.55
    bottom = np.zeros(n)
    colors_used: List[str] = []

    for i, s in enumerate(series_list):
        data = [d if d is not None else 0 for d in s.get("data", [])]
        mask = s.get("estimate_mask", [False] * len(data))
        color = s.get("color", PALETTE[i % len(PALETTE)])
        colors_used.append(color)
        ax.bar(x, data, width, bottom=bottom, color=color,
               alpha=ACTUAL_ALPHA, label=s.get("name", ""))
        # If estimate mask indicates mixed actual/estimate, add subtle pattern
        if mask and any(mask):
            est_data = [d if (mask[j] if j < len(mask) else False) else 0 for j, d in enumerate(data)]
            est_bottom = [bottom[j] + (data[j] - est_data[j]) for j in range(n)]
            ax.bar(x, est_data, width, bottom=est_bottom, color=color,
                   alpha=ESTIMATE_ALPHA, hatch="///", label="_nolegend_")
        bottom += np.array(data)

    # Total labels
    if spec.get("show_total_labels", False):
        for j in range(n):
            total = bottom[j]
            if total > 0:
                ax.text(x[j], total, _fmt_value(total, "currency"),
                        ha="center", va="bottom", fontsize=LABEL_SIZE,
                        fontweight="bold", color="#333333")

    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, fontsize=TICK_SIZE, rotation=30, ha="right")
    ax.set_ylabel(_pick_axis_label(spec, "left"), fontsize=TICK_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    _apply_style(fig, ax, spec)
    return ax


def _render_line(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Multi-series line chart."""
    ax = fig.add_subplot(111)
    series_list = spec.get("series", [])
    x_labels = spec.get("x_labels", [])
    n = len(x_labels)
    x = np.arange(n)

    for i, s in enumerate(series_list):
        data = s.get("data", [])
        mask = s.get("estimate_mask", [False] * len(data))
        color = s.get("color", PALETTE[i % len(PALETTE)])
        fmt = s.get("format", "")

        actual_x, actual_y = [], []
        est_x, est_y = [], []
        for j, d in enumerate(data):
            if d is None:
                continue
            is_est = mask[j] if j < len(mask) else False
            if is_est:
                est_x.append(x[j])
                est_y.append(d)
            else:
                actual_x.append(x[j])
                actual_y.append(d)

        ax.plot(actual_x + est_x if actual_x else est_x,
                actual_y + est_y if actual_y else est_y,
                color=color, marker="o", markersize=5, linewidth=2,
                label=s.get("name", ""), zorder=4)
        # Overlay dashed on estimate portion
        if est_x:
            ax.plot(est_x, est_y, color=color, linestyle=DASHED_LINESTYLE,
                    linewidth=2, marker="o", markersize=5,
                    alpha=ESTIMATE_ALPHA, zorder=4, label="_nolegend_")

        # Data labels for ≤10 points
        if n <= 10:
            for j, d in enumerate(data):
                if d is not None:
                    ax.annotate(_fmt_value(d, fmt), (x[j], d),
                               textcoords="offset points", xytext=(0, 7),
                               ha="center", fontsize=LABEL_SIZE, color=color)

    ax.set_xticks(x)
    ax.set_xticklabels(x_labels, fontsize=TICK_SIZE, rotation=30, ha="right")
    ax.set_ylabel(_pick_axis_label(spec, "left"), fontsize=TICK_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    _apply_style(fig, ax, spec)
    return ax


def _render_heatmap(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """DCF sensitivity heatmap with base-case highlight."""
    ax = fig.add_subplot(111)
    rows = spec.get("rows", [])
    cols = spec.get("columns", [])
    values = spec.get("values", [])
    base = spec.get("base_case", {})
    current_price = spec.get("current_price")

    arr = np.array(values, dtype=float)
    nr, nc = arr.shape

    # Build annotation text with formatting
    annot = np.empty_like(arr, dtype=object)
    for i in range(nr):
        for j in range(nc):
            v = arr[i, j]
            annot[i, j] = f"${v:.0f}"

    # Color scale
    cmap_name = spec.get("color_scale", "RdYlGn")
    cmap = plt.get_cmap(cmap_name)

    im = ax.imshow(arr, cmap=cmap, aspect="auto")

    # Annotate cells
    for i in range(nr):
        for j in range(nc):
            txt = annot[i, j]
            is_base = (base.get("row") == i and base.get("col") == j)
            kw = {"ha": "center", "va": "center", "fontsize": 10}
            if is_base:
                kw["fontweight"] = "bold"
                kw["color"] = "white"
                # Draw thick border around base case
                rect = Rectangle((j - 0.5, i - 0.5), 1, 1,
                                 fill=False, edgecolor="black", linewidth=2.5)
                ax.add_patch(rect)
            else:
                kw["color"] = "white" if arr[i, j] < np.median(arr) else "#333333"
            ax.text(j, i, txt, **kw)

    ax.set_xticks(range(nc))
    ax.set_xticklabels(cols, fontsize=TICK_SIZE, rotation=30, ha="right")
    ax.set_yticks(range(nr))
    ax.set_yticklabels(rows, fontsize=TICK_SIZE)
    ax.set_xlabel(spec.get("col_label", ""), fontsize=TICK_SIZE)
    ax.set_ylabel(spec.get("row_label", ""), fontsize=TICK_SIZE)

    # Colorbar
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=7)

    # Current price marker note
    if current_price:
        ax.text(0.5, -0.18, f"Current price: ${current_price:,.2f}",
                transform=ax.transAxes, ha="center", fontsize=SOURCE_SIZE,
                color="#555555", fontstyle="italic")

    _apply_style(fig, ax, spec)
    return ax


def _render_football_field(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Valuation football field with method ranges, current price, and model target."""
    ax = fig.add_subplot(111)
    ranges = spec.get("ranges", [])
    current_price = spec.get("current_price")
    model_target = spec.get("model_target")
    n = len(ranges)

    if n == 0:
        ax.text(0.5, 0.5, "No valuation ranges provided", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        _apply_style(fig, ax, spec)
        return ax

    y_positions = list(range(n))
    method_names = [r.get("method", f"Method {i+1}") for i, r in enumerate(ranges)]

    for i, r in enumerate(ranges):
        low = r.get("low", 0)
        high = r.get("high", 0)
        target = r.get("target")
        color = PALETTE[i % len(PALETTE)]

        # Range bar
        ax.barh(i, high - low, height=0.45, left=low, color=color,
                alpha=0.7, edgecolor="white", linewidth=0.5)

        # Target marker
        if target is not None:
            ax.plot(target, i, marker="D", color="black", markersize=8,
                    zorder=5, markeredgecolor="white", markeredgewidth=1)

        # Range endpoint labels
        ax.text(low, i + 0.22, f"${low:.0f}", va="bottom", ha="center",
                fontsize=LABEL_SIZE, color="#333333")
        ax.text(high, i + 0.22, f"${high:.0f}", va="bottom", ha="center",
                fontsize=LABEL_SIZE, color="#333333")

    # Current price vertical line
    if current_price is not None:
        ax.axvline(x=current_price, color="#E74C3C", linestyle="--", linewidth=1.5,
                   alpha=0.8, zorder=4)

    # Model target vertical line
    if model_target is not None:
        ax.axvline(x=model_target, color="#2C3E50", linestyle="-", linewidth=1.5,
                   alpha=0.8, zorder=4)

    # Custom legend
    legend_elements = []
    if current_price is not None:
        legend_elements.append(Line2D([0], [0], color="#E74C3C", linestyle="--",
                                      linewidth=1.5, label=f"Current: ${current_price:,.2f}"))
    if model_target is not None:
        legend_elements.append(Line2D([0], [0], color="#2C3E50", linestyle="-",
                                      linewidth=1.5, label=f"Model Target: ${model_target:,.0f}"))
    legend_elements.append(Line2D([0], [0], marker="D", color="w",
                                  markerfacecolor="black", markersize=8,
                                  label="Method Target"))

    ax.set_yticks(y_positions)
    ax.set_yticklabels(method_names, fontsize=TICK_SIZE)
    ax.set_xlabel(spec.get("unit", "USD / share"), fontsize=TICK_SIZE)
    ax.invert_yaxis()

    _apply_style(fig, ax, spec)
    # Place legend below plot to avoid overlap with wide ranges
    if legend_elements:
        ax.legend(handles=legend_elements, fontsize=LEGEND_SIZE,
                  loc="lower center", bbox_to_anchor=(0.5, -0.25),
                  frameon=False, ncol=3)
    return ax


def _render_stock_target(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Stock price history + current + model target + consensus target."""
    ax = fig.add_subplot(111)
    history = spec.get("price_history", [])
    current_price = spec.get("current_price")
    model_target = spec.get("model_target")
    consensus_target = spec.get("consensus_target")
    consensus_high = spec.get("consensus_high")
    consensus_low = spec.get("consensus_low")

    if history:
        dates = [h.get("date", "") for h in history]
        prices = [h.get("value") for h in history]
        x = np.arange(len(dates))
        ax.fill_between(x, prices, alpha=0.15, color=PALETTE[0])
        ax.plot(x, prices, color=PALETTE[0], linewidth=2, label="Price History")
        # Show abbreviated date labels
        n_ticks = min(len(dates), 8)
        tick_idx = np.linspace(0, len(dates) - 1, n_ticks, dtype=int)
        ax.set_xticks(tick_idx)
        ax.set_xticklabels([dates[i][:7] if len(dates[i]) > 7 else dates[i] for i in tick_idx],
                           fontsize=TICK_SIZE, rotation=30, ha="right")

    # Current price marker
    if current_price is not None:
        ax.axhline(y=current_price, color="#E74C3C", linestyle="-", linewidth=2,
                   alpha=0.8, label=f"Current: ${current_price:,.2f}")
        # Label at right edge
        xlim = ax.get_xlim()
        ax.text(xlim[1] * 0.98, current_price, f"${current_price:,.2f}",
                va="bottom", ha="right", fontsize=LABEL_SIZE, color="#E74C3C",
                fontweight="bold")

    # Model target
    if model_target is not None:
        ax.axhline(y=model_target, color="#2C3E50", linestyle="--", linewidth=1.5,
                   alpha=0.8, label=f"Model Target: ${model_target:,.0f}")
        ax.text(xlim[1] * 0.98, model_target, f"${model_target:,.0f}",
                va="bottom", ha="right", fontsize=LABEL_SIZE, color="#2C3E50",
                fontweight="bold")

    # Consensus target
    if consensus_target is not None:
        ax.axhline(y=consensus_target, color="#70AD47", linestyle="--", linewidth=1.5,
                   alpha=0.8, label=f"Consensus: ${consensus_target:,.0f}")

    # Consensus band
    if consensus_low is not None and consensus_high is not None:
        ax.axhspan(consensus_low, consensus_high, alpha=0.08, color="#70AD47",
                   label=f"Consensus Range (${consensus_low:.0f}–${consensus_high:.0f})")

    ax.set_ylabel(spec.get("unit", "USD"), fontsize=TICK_SIZE)
    ax.tick_params(axis="y", labelsize=TICK_SIZE)
    _apply_style(fig, ax, spec)
    return ax


def _render_table(fig: plt.Figure, spec: Dict[str, Any]) -> plt.Axes:
    """Metric cards / data table rendered as matplotlib table."""
    ax = fig.add_subplot(111)
    ax.axis("off")

    columns = spec.get("columns", [])
    rows_data = spec.get("rows", [])

    if not columns or not rows_data:
        ax.text(0.5, 0.5, "No table data provided", ha="center", va="center",
                transform=ax.transAxes, fontsize=12, color="#999")
        _apply_style(fig, ax, spec)
        return ax

    col_labels = [c.get("label", c.get("key", "")) for c in columns]
    col_keys = [c.get("key", c.get("label", "")) for c in columns]
    cell_text = [[str(row.get(k, "")) for k in col_keys] for row in rows_data]

    n_rows = len(cell_text)
    n_cols = len(col_labels)

    table = ax.table(cellText=cell_text, colLabels=col_labels,
                     cellLoc="center", loc="center",
                     colWidths=[0.35] + [0.16] * (n_cols - 1) if n_cols > 1 else [0.5])
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1.0, 1.4)

    # Style header
    for j in range(n_cols):
        cell = table[0, j]
        cell.set_facecolor("#4472C4")
        cell.set_text_props(color="white", fontweight="bold")

    # Alternate row colors
    for i in range(n_rows):
        for j in range(n_cols):
            cell = table[i + 1, j]
            if i % 2 == 0:
                cell.set_facecolor("#F2F2F2")
            else:
                cell.set_facecolor("white")
            # Bold first column
            if j == 0:
                cell.set_text_props(fontweight="bold", ha="left")
                cell._loc = "left"

    _apply_style(fig, ax, spec)
    return ax


# ---------------------------------------------------------------------------
# Renderer registry
# ---------------------------------------------------------------------------

RENDERERS = {
    "bar_line": _render_bar_line,
    "stacked_bar": _render_stacked_bar,
    "line": _render_line,
    "heatmap": _render_heatmap,
    "football_field": _render_football_field,
    "stock_target": _render_stock_target,
    "table": _render_table,
}


def render_spec(spec: Dict[str, Any], output_base: Path,
                formats: Optional[List[str]] = None) -> Dict[str, str]:
    """Render a single chart spec to PNG/SVG/HTML.

    Returns dict of format -> file path.
    """
    if formats is None:
        formats = ["png", "svg", "html"]

    # Validate
    errors = _validate_spec(spec)
    if errors:
        print(f"  [WARN] Validation issues for '{spec.get('id', '?')}':", file=sys.stderr)
        for e in errors:
            print(f"    - {e}", file=sys.stderr)

    chart_type = spec.get("chart_type", "table")
    render_fn = RENDERERS.get(chart_type, _render_table)

    figsize = spec.get("figsize", DEFAULT_FIGSIZE)
    fig = plt.figure(figsize=figsize, dpi=FIG_DPI, facecolor="white")

    try:
        render_fn(fig, spec)
        paths = _save_outputs(fig, spec, output_base, formats)
    finally:
        plt.close(fig)

    return paths


def collect_specs(paths: List[Path], glob_pattern: str = "*.json") -> List[Path]:
    """Collect chart spec JSON files from paths (files or dirs)."""
    spec_files: List[Path] = []
    for p in paths:
        if p.is_file():
            spec_files.append(p)
        elif p.is_dir():
            for f in sorted(p.glob(glob_pattern)):
                if f.is_file():
                    spec_files.append(f)
    return spec_files


def main():
    parser = argparse.ArgumentParser(
        description="Render chart specs to PNG/SVG/HTML assets"
    )
    parser.add_argument("inputs", nargs="+", type=Path,
                        help="Chart spec JSON file(s) or directory(ies)")
    parser.add_argument("--output-dir", type=Path, default=None,
                        help="Output directory (default: same as input)")
    parser.add_argument("--formats", type=str, default="png,svg,html",
                        help="Comma-separated formats: png,svg,html (default: all)")
    parser.add_argument("--glob", type=str, default="*.json",
                        help="Glob pattern when inputs are directories (default: *.json)")
    parser.add_argument("--quiet", action="store_true", help="Suppress progress output")
    args = parser.parse_args()

    formats = [f.strip() for f in args.formats.lower().split(",") if f.strip()]
    spec_files = collect_specs(args.inputs, args.glob)

    if not spec_files:
        print("No chart spec files found.", file=sys.stderr)
        sys.exit(1)

    rendered = 0
    for sf in spec_files:
        if not args.quiet:
            print(f"Rendering: {sf}")

        with open(sf, "r") as f:
            spec = json.load(f)

        spec_id = spec.get("id", sf.stem)
        output_dir = args.output_dir or sf.parent
        output_base = output_dir / spec_id

        paths = render_spec(spec, output_base, formats)

        if not args.quiet:
            for fmt, p in paths.items():
                print(f"  -> {p}")
        rendered += 1

    print(f"\nDone. Rendered {rendered} chart spec(s).")


if __name__ == "__main__":
    main()
