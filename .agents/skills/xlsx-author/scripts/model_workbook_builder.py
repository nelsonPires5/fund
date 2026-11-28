#!/usr/bin/env python3
"""Build a canonical company model workbook from run-level JSON contracts.

Imposes the full model layout: per-segment revenue blocks (Revenue, QoQ, YoY,
Cost of Revenue, Cost QoQ, Cost YoY, Gross Profit, Gross Margin, Margin bps
Change), total revenue, opex block (dollars, % rev, QoQ, YoY), CapEx block
(CapEx, Intensity, QoQ, YoY), and FCF block (FCF, Margin, Conversion, QoQ, YoY).

Forecast values are formulas driven by assumptions from Drivers & Assumptions;
actuals are sourced values.  No redundant title rows; compact period headers.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
from openpyxl.utils import get_column_letter

# ---- semantic palette -------------------------------------------------------
BLUE_INPUT = "0066CC"
DARK_BLUE_FORMULA = "1F3864"
PURPLE_CROSS_SHEET = "7030A0"
HEADER_FILL = "1F4E79"
SUBHEADER_FILL = "D9E1F2"
BEAR_FILL = "FCE4D6"
BASE_FILL = "FFF2CC"
BULL_FILL = "E2F0D9"

# standard borders
THIN = Side(style="thin", color="D9E1F2")
MEDIUM = Side(style="medium", color="1F4E79")
BORDER_THIN = Border(
    bottom=THIN, top=THIN, left=THIN, right=THIN,
)
BORDER_BOTTOM = Border(bottom=THIN)

# ---- helpers ----------------------------------------------------------------

def load_json(path: Path, default: Any = None) -> Any:
    if path.exists():
        return json.loads(path.read_text())
    if default is not None:
        return default
    raise FileNotFoundError(path)


def period_label(p: Dict[str, Any]) -> str:
    """Compact period header: 'FY2025 Q1A' / 'FY2026 Q1E'."""
    if p.get("label"):
        return p["label"]
    suffix = "A" if p.get("status") == "actual" else "E"
    return f"FY{p.get('fiscal_year')} {p.get('period')}{suffix}"


def metric_format(metric: str, config: Dict[str, Any]) -> str:
    meta = config.get("metrics", {}).get(metric, {})
    if meta.get("format"):
        return meta["format"]
    typ = meta.get("type")
    if typ == "percentage":
        return "0.0%"
    if typ == "multiple":
        return "0.0x"
    if typ in {"currency", "number", "shares"}:
        return "#,##0"
    return "General"


def actual_lookup(actuals: Dict[str, Any]) -> Dict[Tuple[str, str, Optional[str]], Any]:
    out = {}
    for r in actuals.get("records", []):
        out[(r.get("period"), r.get("metric"), r.get("segment"))] = r.get("value")
    return out


def assumption_lookup(assumptions: Dict[str, Any]) -> Dict[Tuple[str, str, str, Optional[str]], Any]:
    out = {}
    for r in assumptions.get("assumptions", []):
        out[(r.get("scenario"), r.get("period"), r.get("metric"), r.get("segment"))] = r.get("value")
    return out


def style_header(row, fill: str = HEADER_FILL):
    for cell in row:
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.font = Font(color="FFFFFF", bold=True, size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def style_section_header(row):
    for cell in row:
        cell.fill = PatternFill("solid", fgColor=SUBHEADER_FILL)
        cell.font = Font(color="000000", bold=True, size=10)
        cell.alignment = Alignment(horizontal="left", vertical="center")


def _black_font():
    return Font(color="000000", size=10)


def _blue_input():
    return Font(color=BLUE_INPUT, size=10)


def _dark_blue_formula(bold: bool = False):
    return Font(color=DARK_BLUE_FORMULA, size=10, bold=bold)


def _purple_cross_ref(bold: bool = False):
    return Font(color=PURPLE_CROSS_SHEET, size=10, bold=bold)


# D&A sheet name constant (space-safe for cross-sheet formulas)
DA_SHEET = "'Drivers & Assumptions'"


def _col_letter(col: int) -> str:
    return get_column_letter(col)


def _qoq_formula(col: int, data_row: int) -> str:
    """= (current / prior) - 1"""
    return f"={_col_letter(col)}{data_row}/{_col_letter(col-1)}{data_row}-1"


def _yoy_formula(col: int, data_row: int, yoy_offset: int = 4) -> str:
    """= (current / same-quarter-prior-year) - 1."""
    if col - yoy_offset >= 2:
        return f"={_col_letter(col)}{data_row}/{_col_letter(col-yoy_offset)}{data_row}-1"
    return ""


def _yoy_rev_formula(col: int, rev_row: int, growth_row: int, yoy_offset: int = 4) -> str:
    """Revenue forecast: prior-year same-q rev * (1 + yoy growth assumption)."""
    prior_c = col - yoy_offset if col - yoy_offset >= 2 else col - 1
    return f"={_col_letter(prior_c)}{rev_row}*(1+{_col_letter(col)}{growth_row})"


def _qoq_rev_formula(col: int, rev_row: int, growth_row: int) -> str:
    """Revenue forecast: prior-q rev * (1 + qoq growth assumption)."""
    return f"={_col_letter(col-1)}{rev_row}*(1+{_col_letter(col)}{growth_row})"


def _bps_change_formula(col: int, margin_row: int) -> str:
    """=(current_margin - prior_margin) * 10000"""
    return f"=({_col_letter(col)}{margin_row}-{_col_letter(col-1)}{margin_row})*10000"


# ---- main builder -----------------------------------------------------------

def build_workbook(run: Path, output: Path) -> None:
    norm = run / "data" / "normalized"
    config = load_json(norm / "model_config.json")
    actuals = load_json(norm / "actuals.json", {"records": []})
    assumptions = load_json(norm / "assumptions.json", {"assumptions": []})

    periods = config.get("periods", [])
    segments = config.get("segments", [])
    scenarios = config.get("scenarios", ["bear", "base", "bull"])
    num_periods = len(periods)
    # Number of distinct quarters per fiscal year (e.g. 4 for Q1-Q4, 2 for H1-H2)
    yoy_offset = len(set(p.get("period") for p in periods)) or 4
    a = actual_lookup(actuals)
    ass = assumption_lookup(assumptions)

    wb = Workbook()
    wb.remove(wb.active)

    # -- build helpers --------------------------------------------------------

    def _is_actual(idx: int) -> bool:
        return periods[idx].get("status") == "actual"

    def _is_estimate(idx: int) -> bool:
        return periods[idx].get("status") == "estimate"

    def _cell(ws, r: int, c: int, value=None, font=None, fmt=None, fill=None):
        cell = ws.cell(r, c, value)
        if font:
            cell.font = font
        if fmt:
            cell.number_format = fmt
        if fill:
            cell.fill = PatternFill("solid", fgColor=fill)
        return cell

    def _xref(scenario: str, period_id: str, metric: str,
              segment: Optional[str]) -> Optional[str]:
        """Return a cross-sheet formula string referencing the D&A cell,
        or None when no assumption exists for this key."""
        ref = da_cell.get((scenario, period_id, metric, segment))
        if ref:
            return f"={ref}"
        return None

    # -- Summary --------------------------------------------------------------
    ws = wb.create_sheet("Summary")
    ws.append([config.get("company", {}).get("ticker", "Company"), "Investment Overview"])
    style_header(ws[1])
    ws.append(["Last Update", config.get("as_of", "")])
    ws.append([])
    ws.append(["Metric", "Value", "Source"])
    style_header(ws[4])
    for key, meta in config.get("output_keys", {}).items():
        src = meta.get("source", "")
        if isinstance(src, dict):
            src = f"{src.get('sheet','')}!{src.get('cell','')}"
        ws.append([meta.get("label", key), "", src])
    ws.freeze_panes = "A5"

    # -- Drivers & Assumptions ------------------------------------------------
    ws = wb.create_sheet("Drivers & Assumptions")
    ws.append(
        ["Driver", "Segment", "Metric", "Scenario"]
        + [period_label(p) for p in periods]
        + ["Source / Rationale"]
    )
    style_header(ws[1])
    scenario_fill = {"bear": BEAR_FILL, "base": BASE_FILL, "bull": BULL_FILL}

    # Cross-sheet reference map: (scenario, period_id, metric, segment) -> cell_ref
    da_cell: Dict[Tuple[str, str, str, Optional[str]], str] = {}

    row_idx = 2
    # per-segment driver assumptions
    for seg in segments:
        seg_id = seg.get("id")
        seg_label = seg.get("label", seg_id)
        for metric in ["revenue_yoy_growth", "revenue_qoq_growth",
                       "gross_margin", "opex_pct_revenue"]:
            if metric not in config.get("metrics", {}):
                continue
            for sc in scenarios:
                has_vals = any(
                    ass.get((sc, p["id"], metric, seg_id)) is not None
                    for p in periods
                )
                if not has_vals:
                    continue
                ws.cell(row_idx, 1, seg_label)
                ws.cell(row_idx, 2, seg_id)
                ws.cell(row_idx, 3, metric)
                ws.cell(row_idx, 4, sc)
                for c, p in enumerate(periods, start=5):
                    val = ass.get((sc, p["id"], metric, seg_id))
                    cell = ws.cell(row_idx, c, val)
                    cell.number_format = metric_format(metric, config)
                    cell.font = Font(color=BLUE_INPUT, size=10)
                    cell.fill = PatternFill("solid", fgColor=scenario_fill.get(sc, BASE_FILL))
                    if val is not None:
                        da_cell[(sc, p["id"], metric, seg_id)] = \
                            f"{DA_SHEET}!{_col_letter(c)}{row_idx}"
                row_idx += 1

    # company-level drivers
    for metric in ["capex_intensity"]:
        if metric not in config.get("metrics", {}):
            continue
        for sc in scenarios:
            has_vals = any(
                ass.get((sc, p["id"], metric, None)) is not None
                for p in periods
            )
            if not has_vals:
                continue
            ws.cell(row_idx, 1, "Total Company")
            ws.cell(row_idx, 2, None)
            ws.cell(row_idx, 3, metric)
            ws.cell(row_idx, 4, sc)
            for c, p in enumerate(periods, start=5):
                val = ass.get((sc, p["id"], metric, None))
                cell = ws.cell(row_idx, c, val)
                cell.number_format = metric_format(metric, config)
                cell.font = Font(color=BLUE_INPUT, size=10)
                cell.fill = PatternFill("solid", fgColor=scenario_fill.get(sc, BASE_FILL))
                if val is not None:
                    da_cell[(sc, p["id"], metric, None)] = \
                        f"{DA_SHEET}!{_col_letter(c)}{row_idx}"
            row_idx += 1

    ws.freeze_panes = "E2"

    # -- Scenario model sheets ------------------------------------------------
    # Row tracking dicts  (scenario → key → row number)
    seg_rev_row: Dict[str, Dict[str, int]] = {}
    seg_cor_row: Dict[str, Dict[str, int]] = {}
    seg_gp_row: Dict[str, Dict[str, int]] = {}
    seg_gm_row: Dict[str, Dict[str, int]] = {}
    total_rev_row: Dict[str, int] = {}
    total_gp_row: Dict[str, int] = {}
    opex_row: Dict[str, int] = {}
    capex_row: Dict[str, int] = {}
    capex_intensity_row: Dict[str, int] = {}
    fcf_row: Dict[str, int] = {}

    for scenario in scenarios:
        title = f"Model - {scenario.title()}"
        ws = wb.create_sheet(title)

        # Header row — compact, no title row above it
        ws.append(["Line Item"] + [period_label(p) for p in periods])
        style_header(ws[1])
        ws.freeze_panes = "B2"
        r = 2  # current row

        seg_rev_row[scenario] = {}
        seg_cor_row[scenario] = {}
        seg_gp_row[scenario] = {}
        seg_gm_row[scenario] = {}

        # ---- per-segment revenue blocks ---------------------------------
        for seg in segments:
            seg_id = seg.get("id")
            seg_label = seg.get("label", seg_id)
            fc_method = config.get("forecast_methods", {}).get("revenue", {}).get(seg_id, "yoy_growth")

            # -- Revenue row --
            seg_rev_row[scenario][seg_id] = r
            _cell(ws, r, 1, f"{seg_label} Revenue", font=_dark_blue_formula(bold=True))
            for c in range(2, 2 + num_periods):
                p_idx = c - 2
                is_act = _is_actual(p_idx)
                is_est = _is_estimate(p_idx)
                p = periods[p_idx]
                if is_act:
                    val = a.get((p["id"], "revenue", seg_id))
                    cell = _cell(ws, r, c, val, font=_black_font(),
                                 fmt=metric_format("revenue", config))
                elif is_est:
                    if fc_method == "qoq_growth" and c > 2:
                        cell = _cell(ws, r, c,
                                     _qoq_rev_formula(c, r, r + 1),
                                     font=_dark_blue_formula(),
                                     fmt=metric_format("revenue", config))
                    else:
                        cell = _cell(ws, r, c,
                                     _yoy_rev_formula(c, r, r + 2, yoy_offset),
                                     font=_dark_blue_formula(),
                                     fmt=metric_format("revenue", config))
            r += 1

            # -- QoQ Growth row --
            _cell(ws, r, 1, "  QoQ Growth", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                p_idx = c - 2
                is_est = _is_estimate(p_idx)
                p = periods[p_idx]
                if is_est and fc_method == "qoq_growth":
                    xr = _xref(scenario, p["id"], "revenue_qoq_growth", seg_id)
                    if xr:
                        _cell(ws, r, c, xr, font=_purple_cross_ref(), fmt="0.0%")
                elif c > 2:
                    _cell(ws, r, c, _qoq_formula(c, r - 1),
                          font=_dark_blue_formula(), fmt="0.0%")
                else:
                    _cell(ws, r, c, None, fmt="0.0%")
            r += 1

            # -- YoY Growth row --
            _cell(ws, r, 1, "  YoY Growth", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                p_idx = c - 2
                is_est = _is_estimate(p_idx)
                p = periods[p_idx]
                if is_est and fc_method == "yoy_growth":
                    xr = _xref(scenario, p["id"], "revenue_yoy_growth", seg_id)
                    if xr:
                        _cell(ws, r, c, xr, font=_purple_cross_ref(), fmt="0.0%")
                elif c - yoy_offset >= 2:
                    _cell(ws, r, c, _yoy_formula(c, r - 2, yoy_offset),
                          font=_dark_blue_formula(), fmt="0.0%")
                else:
                    _cell(ws, r, c, None, fmt="0.0%")
            r += 1

            # -- Cost of Revenue row --
            seg_cor_row[scenario][seg_id] = r
            _cell(ws, r, 1, "  Cost of Revenue", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                p_idx = c - 2
                is_act = _is_actual(p_idx)
                is_est = _is_estimate(p_idx)
                p = periods[p_idx]
                if is_act:
                    val = a.get((p["id"], "cost_of_revenue", seg_id))
                    if val is not None:
                        cell = _cell(ws, r, c, val, font=_black_font(),
                                     fmt=metric_format("revenue", config))
                    else:
                        # derive from revenue and gross margin if no actual
                        cell = _cell(ws, r, c,
                                     f"={_col_letter(c)}{seg_rev_row[scenario][seg_id]}*(1-{_col_letter(c)}{r+4})",
                                     font=_dark_blue_formula(),
                                     fmt=metric_format("revenue", config))
                elif is_est:
                    # CoR = Revenue * (1 - Gross Margin)
                    cell = _cell(ws, r, c,
                                 f"={_col_letter(c)}{seg_rev_row[scenario][seg_id]}*(1-{_col_letter(c)}{r+4})",
                                 font=_dark_blue_formula(),
                                 fmt=metric_format("revenue", config))
            r += 1

            # -- Cost QoQ row --
            _cell(ws, r, 1, "    Cost QoQ", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                if c == 2:
                    _cell(ws, r, c, None, fmt="0.0%")
                else:
                    _cell(ws, r, c, _qoq_formula(c, r - 1),
                          font=_dark_blue_formula(), fmt="0.0%")
            r += 1

            # -- Cost YoY row --
            _cell(ws, r, 1, "    Cost YoY", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                if c - yoy_offset < 2:
                    _cell(ws, r, c, None, fmt="0.0%")
                else:
                    _cell(ws, r, c, _yoy_formula(c, r - 2, yoy_offset),
                          font=_dark_blue_formula(), fmt="0.0%")
            r += 1

            # -- Gross Profit row --
            seg_gp_row[scenario][seg_id] = r
            _cell(ws, r, 1, "  Gross Profit", font=_dark_blue_formula(bold=True))
            for c in range(2, 2 + num_periods):
                rev_r = seg_rev_row[scenario][seg_id]
                cor_r = seg_cor_row[scenario][seg_id]
                _cell(ws, r, c,
                      f"={_col_letter(c)}{rev_r}-{_col_letter(c)}{cor_r}",
                      font=_dark_blue_formula(bold=True),
                      fmt=metric_format("revenue", config))
            r += 1

            # -- Gross Margin row --
            seg_gm_row[scenario][seg_id] = r
            _cell(ws, r, 1, "  Gross Margin", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                p_idx = c - 2
                is_est = _is_estimate(p_idx)
                p = periods[p_idx]
                if is_est:
                    xr = _xref(scenario, p["id"], "gross_margin", seg_id)
                    if xr:
                        _cell(ws, r, c, xr, font=_purple_cross_ref(), fmt="0.0%")
                else:
                    _cell(ws, r, c,
                          f"={_col_letter(c)}{r-1}/{_col_letter(c)}{seg_rev_row[scenario][seg_id]}",
                          font=_dark_blue_formula(), fmt="0.0%")
            r += 1

            # -- Margin bps Change row --
            _cell(ws, r, 1, "  Margin bps Chg", font=_dark_blue_formula())
            for c in range(2, 2 + num_periods):
                if c == 2:
                    _cell(ws, r, c, None, fmt="0")
                else:
                    _cell(ws, r, c, _bps_change_formula(c, r - 1),
                          font=_dark_blue_formula(), fmt="0")
            r += 1

            # blank separator row
            r += 1

        # ---- total revenue block ----------------------------------------
        total_rev_row[scenario] = r
        _cell(ws, r, 1, "Total Revenue", font=_dark_blue_formula(bold=True))
        for c in range(2, 2 + num_periods):
            col = _col_letter(c)
            refs = [
                f"{col}{seg_rev_row[scenario][seg.get('id')]}"
                for seg in segments
            ]
            _cell(ws, r, c, f"=SUM({','.join(refs)})",
                  font=_dark_blue_formula(bold=True),
                  fmt=metric_format("revenue", config))
        total_rev = r
        r += 1

        # total QoQ
        _cell(ws, r, 1, "  QoQ Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c == 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _qoq_formula(c, total_rev),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # total YoY
        _cell(ws, r, 1, "  YoY Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c - yoy_offset < 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _yoy_formula(c, total_rev, yoy_offset),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1
        r += 1  # blank

        # ---- total gross profit -----------------------------------------
        total_gp_row[scenario] = r
        _cell(ws, r, 1, "Total Gross Profit", font=_dark_blue_formula(bold=True))
        for c in range(2, 2 + num_periods):
            col = _col_letter(c)
            refs = [
                f"{col}{seg_gp_row[scenario][seg.get('id')]}"
                for seg in segments
            ]
            _cell(ws, r, c, f"=SUM({','.join(refs)})",
                  font=_dark_blue_formula(bold=True),
                  fmt=metric_format("revenue", config))
        total_gp = r
        r += 1

        # total gross margin
        _cell(ws, r, 1, "  Gross Margin", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            _cell(ws, r, c,
                  f"={_col_letter(c)}{total_gp}/{_col_letter(c)}{total_rev}",
                  font=_dark_blue_formula(), fmt="0.0%")
        r += 1
        r += 1  # blank

        # ---- opex block ------------------------------------------------
        opex_row[scenario] = r
        _cell(ws, r, 1, "Total Opex", font=_dark_blue_formula(bold=True))
        for c in range(2, 2 + num_periods):
            p_idx = c - 2
            is_act = _is_actual(p_idx)
            is_est = _is_estimate(p_idx)
            p = periods[p_idx]
            if is_act:
                val = a.get((p["id"], "opex", None))
                cell = _cell(ws, r, c, val, font=_black_font(),
                             fmt=metric_format("revenue", config))
            elif is_est:
                # Opex = Total Revenue * opex_pct_revenue (% Revenue row below)
                _cell(ws, r, c,
                      f"={_col_letter(c)}{total_rev}*{_col_letter(c)}{r+1}",
                      font=_dark_blue_formula(),
                      fmt=metric_format("revenue", config))
        r += 1

        # Opex % Revenue
        _cell(ws, r, 1, "  % Revenue", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            p_idx = c - 2
            is_est = _is_estimate(p_idx)
            is_act = _is_actual(p_idx)
            p = periods[p_idx]
            if is_est:
                driver_seg = segments[0].get("id") if segments else None
                xr = _xref(scenario, p["id"], "opex_pct_revenue", driver_seg)
                if xr:
                    _cell(ws, r, c, xr, font=_purple_cross_ref(), fmt="0.0%")
                else:
                    _cell(ws, r, c,
                          f"={_col_letter(c)}{opex_row[scenario]}/{_col_letter(c)}{total_rev}",
                          font=_dark_blue_formula(), fmt="0.0%")
            else:
                _cell(ws, r, c,
                      f"={_col_letter(c)}{opex_row[scenario]}/{_col_letter(c)}{total_rev}",
                      font=_dark_blue_formula(), fmt="0.0%")
        opex_pct_r = r
        r += 1

        # Opex QoQ
        _cell(ws, r, 1, "  QoQ Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c == 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _qoq_formula(c, opex_row[scenario]),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # Opex YoY
        _cell(ws, r, 1, "  YoY Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c - yoy_offset < 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _yoy_formula(c, opex_row[scenario], yoy_offset),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1
        r += 1  # blank

        # ---- capex block -----------------------------------------------
        capex_row[scenario] = r
        _cell(ws, r, 1, "CapEx", font=_dark_blue_formula(bold=True))
        for c in range(2, 2 + num_periods):
            p_idx = c - 2
            is_act = _is_actual(p_idx)
            is_est = _is_estimate(p_idx)
            p = periods[p_idx]
            if is_act:
                val = a.get((p["id"], "capex", None))
                cell = _cell(ws, r, c, val, font=_black_font(),
                             fmt=metric_format("capex", config))
            elif is_est:
                _cell(ws, r, c,
                      f"=-{_col_letter(c)}{total_rev}*{_col_letter(c)}{r+1}",
                      font=_dark_blue_formula(),
                      fmt=metric_format("capex", config))
        capex_r = r
        r += 1

        # CapEx Intensity
        capex_intensity_row[scenario] = r
        _cell(ws, r, 1, "  CapEx Intensity", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            p_idx = c - 2
            is_est = _is_estimate(p_idx)
            p = periods[p_idx]
            if is_est:
                xr = _xref(scenario, p["id"], "capex_intensity", None)
                if xr:
                    _cell(ws, r, c, xr, font=_purple_cross_ref(), fmt="0.0%")
            else:
                _cell(ws, r, c,
                      f"=-{_col_letter(c)}{capex_r}/{_col_letter(c)}{total_rev}",
                      font=_dark_blue_formula(), fmt="0.0%")
        capex_int_r = r
        r += 1

        # CapEx QoQ
        _cell(ws, r, 1, "  QoQ Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c == 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _qoq_formula(c, capex_r),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # CapEx YoY
        _cell(ws, r, 1, "  YoY Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c - yoy_offset < 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _yoy_formula(c, capex_r, yoy_offset),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1
        r += 1  # blank

        # ---- fcf block -------------------------------------------------
        fcf_row[scenario] = r
        _cell(ws, r, 1, "Free Cash Flow", font=_dark_blue_formula(bold=True))
        for c in range(2, 2 + num_periods):
            # FCF = Total GP - Total Opex + CapEx  (CapEx is negative)
            _cell(ws, r, c,
                  f"={_col_letter(c)}{total_gp}-{_col_letter(c)}{opex_row[scenario]}+{_col_letter(c)}{capex_r}",
                  font=_dark_blue_formula(bold=True),
                  fmt=metric_format("fcf", config))
        fcf_r = r
        r += 1

        # FCF Margin
        _cell(ws, r, 1, "  FCF Margin", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            _cell(ws, r, c,
                  f"={_col_letter(c)}{fcf_r}/{_col_letter(c)}{total_rev}",
                  font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # FCF Conversion  (FCF / Total Gross Profit — simplified)
        _cell(ws, r, 1, "  FCF Conversion", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            _cell(ws, r, c,
                  f"={_col_letter(c)}{fcf_r}/{_col_letter(c)}{total_gp}",
                  font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # FCF QoQ
        _cell(ws, r, 1, "  QoQ Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c == 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _qoq_formula(c, fcf_r),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1

        # FCF YoY
        _cell(ws, r, 1, "  YoY Growth", font=_dark_blue_formula())
        for c in range(2, 2 + num_periods):
            if c - yoy_offset < 2:
                _cell(ws, r, c, None, fmt="0.0%")
            else:
                _cell(ws, r, c, _yoy_formula(c, fcf_r, yoy_offset),
                      font=_dark_blue_formula(), fmt="0.0%")
        r += 1
        r += 1  # blank

    # -- DCF, Scenarios, Checks placeholders ----------------------------------
    for name in ["DCF", "Scenarios", "Checks"]:
        ws = wb.create_sheet(name)
        ws.append([name, "Status"])
        style_header(ws[1])
        ws.append(["Placeholder — extend with full builder", True])

    # -- global formatting ----------------------------------------------------
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is not None and cell.font and cell.font.color:
                    pass  # preserve semantic font colors
                if not cell.border or cell.border.bottom.style is None:
                    cell.border = BORDER_THIN
                cell.alignment = Alignment(vertical="center")
        ws.column_dimensions["A"].width = 36
        for idx in range(2, max(ws.max_column + 1, 3)):
            ws.column_dimensions[_col_letter(idx)].width = 14

    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or args.run / "model.xlsx"
    build_workbook(args.run, output)


if __name__ == "__main__":
    main()
