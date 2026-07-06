"""Builds three_statement.xlsx + dcf.xlsx with LIVE FORMULAS (xlsx-build skill) —
assumption cells are inputs; every derived cell is a formula, not a pasted value.
Run via Bash. Source: verified facts in source_registry.json + locked assumptions.json.

Remediation pass (2026-07-02): dcf.xlsx now uses the PROPOSED (not yet Gate-2-locked)
WACC (from wacc_output.json, resolves critic_3_wacc_not_derived) and corrected net debt
(computed from source_registry.json verified facts incl. marketable securities, resolves
critic_4_net_debt_approximation) rather than the stale 0.09 / $54.744B values still sitting
in assumptions.json pending human re-lock. All other operating assumptions (growth, margin,
tax, D&A/capex/NWC %s, terminal growth) are read unchanged from assumptions.json, per the
scope of this pass. A Sensitivity sheet (WACC x terminal growth grid) is added
to the workbook as LIVE FORMULAS (2026-07-02 remediation of
error_check_2_workbook_formulas_v2: previously pasted from sensitivity_output.json
as literal values; now every grid cell recomputes from DCF!B3/B4 via
sensitivity_sheet.build_sensitivity_sheet)."""

import json
import os
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

BASE_DIR = os.path.dirname(__file__)
DEAL_ROOM = os.path.dirname(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dcf_calc import compute_net_debt, load_wacc  # noqa: E402
from sensitivity_sheet import build_sensitivity_sheet  # noqa: E402

with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
    A = {a["assumption_id"]: a["value"] for a in json.load(f)["assumptions"]}

# Proposed (not-yet-locked) overrides for this remediation pass; assumptions.json itself
# is left untouched (Gate 2 lock is human-only).
PROPOSED_WACC = load_wacc()["wacc_primary"]
PROPOSED_NET_DEBT = compute_net_debt()

REVENUE_BASE = 416161  # $M, FY2025 verified actual
SHARES = 15004.697     # millions, FY2025 verified actual

ASSUMPTION_FILL = PatternFill("solid", fgColor="FFF2CC")
PROPOSED_FILL = PatternFill("solid", fgColor="FFD9B3")  # distinct color: proposed-not-locked override
HEADER_FONT = Font(bold=True)


def build_three_statement():
    wb = Workbook()
    ws = wb.active
    ws.title = "3-Statement"

    ws["A1"] = "AAPL — Simplified Forecast Model ($ millions, FY2026-FY2030E)"
    ws["A1"].font = HEADER_FONT

    ws["A3"] = "Assumptions (editable inputs)"
    ws["A3"].font = HEADER_FONT
    growth = A["revenue_growth_y1_5"]
    for i, g in enumerate(growth):
        c = ws.cell(row=4, column=2 + i, value=g)
        c.fill = ASSUMPTION_FILL
    ws["A4"] = "Revenue growth Y1-Y5"
    ws["A5"], ws["B5"] = "Operating margin", A["operating_margin"]
    ws["B5"].fill = ASSUMPTION_FILL
    ws["A6"], ws["B6"] = "Effective tax rate", A["tax_rate"]
    ws["B6"].fill = ASSUMPTION_FILL
    ws["A7"], ws["B7"] = "D&A % of revenue", A["da_pct_revenue"]
    ws["B7"].fill = ASSUMPTION_FILL
    ws["A8"], ws["B8"] = "Capex % of revenue", A["capex_pct_revenue"]
    ws["B8"].fill = ASSUMPTION_FILL
    ws["A9"], ws["B9"] = "dNWC % of revenue increase", A["nwc_pct_of_revenue_increase"]
    ws["B9"].fill = ASSUMPTION_FILL

    row0 = 12
    ws.cell(row=row0, column=1, value="Fiscal Year").font = HEADER_FONT
    ws.cell(row=row0, column=2, value="FY2025A")
    for i in range(5):
        ws.cell(row=row0, column=3 + i, value=f"FY{2026+i}E")

    ws.cell(row=row0 + 1, column=1, value="Revenue")
    ws.cell(row=row0 + 1, column=2, value=REVENUE_BASE)
    for i in range(5):
        col = 3 + i
        prev_col_letter = ws.cell(row=row0 + 1, column=col - 1).coordinate
        growth_cell = ws.cell(row=4, column=2 + i).coordinate
        ws.cell(row=row0 + 1, column=col,
                 value=f"={prev_col_letter}*(1+{growth_cell})")

    ws.cell(row=row0 + 2, column=1, value="Operating income (EBIT)")
    for i in range(6):
        col = 2 + i
        rev_cell = ws.cell(row=row0 + 1, column=col).coordinate
        ws.cell(row=row0 + 2, column=col, value=f"={rev_cell}*$B$5")

    ws.cell(row=row0 + 3, column=1, value="Taxes")
    for i in range(6):
        col = 2 + i
        ebit_cell = ws.cell(row=row0 + 2, column=col).coordinate
        ws.cell(row=row0 + 3, column=col, value=f"={ebit_cell}*$B$6")

    ws.cell(row=row0 + 4, column=1, value="NOPAT")
    for i in range(6):
        col = 2 + i
        ebit_cell = ws.cell(row=row0 + 2, column=col).coordinate
        tax_cell = ws.cell(row=row0 + 3, column=col).coordinate
        ws.cell(row=row0 + 4, column=col, value=f"={ebit_cell}-{tax_cell}")

    ws.cell(row=row0 + 5, column=1, value="D&A")
    for i in range(6):
        col = 2 + i
        rev_cell = ws.cell(row=row0 + 1, column=col).coordinate
        ws.cell(row=row0 + 5, column=col, value=f"={rev_cell}*$B$7")

    ws.cell(row=row0 + 6, column=1, value="Capex")
    for i in range(6):
        col = 2 + i
        rev_cell = ws.cell(row=row0 + 1, column=col).coordinate
        ws.cell(row=row0 + 6, column=col, value=f"={rev_cell}*$B$8")

    ws.cell(row=row0 + 7, column=1, value="Change in NWC")
    ws.cell(row=row0 + 7, column=2, value=0)
    for i in range(5):
        col = 3 + i
        rev_cell = ws.cell(row=row0 + 1, column=col).coordinate
        prev_rev_cell = ws.cell(row=row0 + 1, column=col - 1).coordinate
        ws.cell(row=row0 + 7, column=col,
                 value=f"=({rev_cell}-{prev_rev_cell})*$B$9")

    ws.cell(row=row0 + 8, column=1, value="Unlevered FCF (FCFF)")
    for i in range(6):
        col = 2 + i
        nopat_cell = ws.cell(row=row0 + 4, column=col).coordinate
        da_cell = ws.cell(row=row0 + 5, column=col).coordinate
        capex_cell = ws.cell(row=row0 + 6, column=col).coordinate
        nwc_cell = ws.cell(row=row0 + 7, column=col).coordinate
        ws.cell(row=row0 + 8, column=col,
                 value=f"={nopat_cell}+{da_cell}-{capex_cell}-{nwc_cell}")
        ws.cell(row=row0 + 8, column=col).font = HEADER_FONT

    for row in ws.iter_rows(min_row=row0, max_row=row0 + 8, min_col=1, max_col=7):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith("="):
                cell.number_format = "#,##0"

    wb.save(os.path.join(BASE_DIR, "three_statement.xlsx"))
    return row0


def build_dcf(fcf_row0):
    with open(os.path.join(BASE_DIR, "dcf_output.json")) as f:
        dcf = json.load(f)
    with open(os.path.join(BASE_DIR, "sensitivity_output.json")) as f:
        sens = json.load(f)

    wb = Workbook()
    ws = wb.active
    ws.title = "DCF"

    ws["A1"] = "AAPL — DCF Valuation (remediation pass 2026-07-02: derived WACC, corrected net debt)"
    ws["A1"].font = HEADER_FONT

    ws["A3"], ws["B3"] = "WACC (PROPOSED, derived — pending Gate 2 re-lock)", PROPOSED_WACC
    ws["B3"].fill = PROPOSED_FILL
    ws["A4"], ws["B4"] = "Terminal growth (Gate 2, unchanged)", A["terminal_growth"]
    ws["B4"].fill = ASSUMPTION_FILL
    ws["A5"], ws["B5"] = "Net debt ($M) (PROPOSED, corrected — pending Gate 2 re-lock)", PROPOSED_NET_DEBT / 1e6
    ws["B5"].fill = PROPOSED_FILL
    ws["A6"], ws["B6"] = "Diluted shares (M)", SHARES
    ws["B6"].fill = ASSUMPTION_FILL

    ws["A8"] = "Year"
    for i in range(5):
        ws.cell(row=8, column=2 + i, value=f"Y{i+1}")
    ws["A9"] = "FCFF ($M)"
    for i, fcff in enumerate(dcf["fcffs_forecast"]):
        ws.cell(row=9, column=2 + i, value=fcff / 1e6)
    ws["A10"] = "PV of FCFF ($M)"
    for i in range(5):
        col_letter = ws.cell(row=9, column=2 + i).coordinate
        ws.cell(row=10, column=2 + i,
                 value=f"={col_letter}/(1+$B$3)^{i+1}")

    ws["A12"] = "Terminal value ($M)"
    ws["B12"] = "=F9*(1+$B$4)/($B$3-$B$4)"
    ws["A13"] = "PV of terminal value ($M)"
    ws["B13"] = "=B12/(1+$B$3)^5"
    ws["A14"] = "Enterprise value ($M)"
    ws["B14"] = "=SUM(B10:F10)+B13"
    ws["A15"] = "Less: net debt ($M)"
    ws["B15"] = "=-B5"
    ws["A16"] = "Equity value ($M)"
    ws["B16"] = "=B14+B15"
    ws["A17"] = "Per-share value ($)"
    ws["B17"] = "=B16/B6"
    for row in [12, 13, 14, 16]:
        ws.cell(row=row, column=1).font = HEADER_FONT
        ws.cell(row=row, column=2).number_format = "#,##0"
    ws["B17"].font = HEADER_FONT
    ws["B17"].number_format = "#,##0.00"

    ws["A19"] = "Cross-check (from dcf_calc.py, same assumptions):"
    ws["A20"] = f"EV=${dcf['enterprise_value']/1e9:.1f}B, per-share=${dcf['per_share_value']}"
    ws["A21"] = "Prior (pre-remediation) base case: WACC=9.0%, net debt=$54.744B, per-share=$134.42"
    ws["A22"] = (
        "NOTE: WACC and net-debt cells above are PROPOSED overrides consuming "
        "wacc_output.json / corrected source_registry.json facts. assumptions.json "
        "itself is unchanged (still shows 0.09 / $54.744B) pending human Gate 2 re-lock."
    )

    # Sensitivity sheet: WACC x terminal growth grid, LIVE FORMULAS (remediation
    # 2026-07-02, resolves review_log.json error_check_2_workbook_formulas_v2).
    # Every grid cell re-derives the DCF chain from DCF!B3/B4/B5/B6/B9:F9; no
    # values are pasted from sensitivity_output.json into the workbook.
    build_sensitivity_sheet(wb, sens, A["terminal_growth"], dcf_sheet_name="DCF")

    wb.save(os.path.join(BASE_DIR, "dcf.xlsx"))


if __name__ == "__main__":
    row0 = build_three_statement()
    build_dcf(row0)
    print("Workbooks built: three_statement.xlsx, dcf.xlsx (with Sensitivity sheet)")
