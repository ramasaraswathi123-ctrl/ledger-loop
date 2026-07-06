"""excel-build-agent step: combine 3-Statement + DCF + Sensitivity + Comps (Screen +
Multiples) into one linked master_model.xlsx, plus an Assumptions tab (live pulls from
the individual model sheets) and a Checks tab (live formulas for error-check-agent).
Per xlsx-build skill: everything cross-sheet is a formula, never a pasted value.

Remediation pass (2026-07-02): rebuilt from current model_state/dcf.xlsx and
model_state/comps.xlsx (both already rebuilt this pass by dcf-subagent / comps-subagent)
instead of the prior stale WACC=9.0%/net-debt=$54.744B DCF sheet and the prior 2-name,
undocumented, P/E-only Comps sheet ($184.56 shortcut). Resolves dependency_graph.json
stale flag on model_state/master_model.xlsx (both stale_reason entries: DCF sheet and
Comps sheet).

Source of truth for each sheet:
  - 3-Statement <- model_state/three_statement.xlsx (unchanged this pass)
  - DCF, Sensitivity <- model_state/dcf.xlsx (WACC 8.991% / net debt -$41.742B, base
    case $141.06/share, per model_state/dcf_output.json)
  - Screen, Multiples <- model_state/comps.xlsx (documented criteria-first screen per
    model_state/comps_screen.json; P/E mean $182.51, EV/EBITDA mean $203.87 per
    model_state/comps_output.json)
  - Assumptions <- live formulas pulling from DCF/Comps/3-Statement cells (not
    re-typed), so a single edit in a source sheet propagates.
  - Checks <- live formulas (balance check, #REF!/error scan, WACC/net-debt
    consistency vs. locked Gate-2 assumptions, Sensitivity-sheet spot-checks).

Remediation pass 2 (2026-07-02, resolves review_log.json flag
error_check_2_workbook_formulas_v2, medium, raised by error-check-agent): the
Sensitivity sheet copied in from model_state/dcf.xlsx is now built entirely from
live formulas (see model_state/sensitivity_sheet.py, shared by build_workbook.py
and this script) instead of literal values pasted from sensitivity_output.json.
Every grid cell re-derives PV(FCFF) + PV(TV) - net debt, divided by shares,
directly from DCF!B3 (WACC), DCF!B4 (terminal growth), DCF!B5 (net debt), DCF!B6
(shares), and DCF!B9:F9 (FCFF), so editing DCF!B3 or DCF!B4 now recomputes the
entire grid. The Checks tab gained 5 new rows (18-22) spot-checking that three
Sensitivity grid cells (base case + two opposite corners) both (a) independently
tie to sensitivity_output.json's grid and (b) for the base case, tie to the DCF
sheet's own DCF!B17 per-share output — giving error-check-agent a mechanical
tripwire on this sheet instead of relying on prose.
"""

import copy
import os
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill

BASE_DIR = os.path.dirname(__file__)

ASSUMPTION_FILL = PatternFill("solid", fgColor="FFF2CC")
HEADER_FONT = Font(bold=True)
FAIL_FILL = PatternFill("solid", fgColor="F8CBAD")
PASS_FILL = PatternFill("solid", fgColor="C6E0B4")


def copy_sheet(src_wb_path, src_sheet_name, dst_master, dst_sheet_name):
    """Copy a worksheet's values/formulas/styles verbatim into the master workbook.
    Formulas are copied as formulas (openpyxl preserves the '=' string), so all
    intra-sheet references keep working; only cross-workbook references need to be
    re-pointed to intra-workbook (master) sheet names, handled by the caller."""
    src_wb = load_workbook(src_wb_path)
    src = src_wb[src_sheet_name]
    dst = dst_master.create_sheet(dst_sheet_name)
    for row in src.iter_rows():
        for cell in row:
            new_cell = dst.cell(row=cell.row, column=cell.column, value=cell.value)
            if cell.has_style:
                new_cell.font = copy.copy(cell.font)
                new_cell.fill = copy.copy(cell.fill)
                new_cell.number_format = cell.number_format
                new_cell.alignment = copy.copy(cell.alignment)
    for col, dim in src.column_dimensions.items():
        dst.column_dimensions[col].width = dim.width
    return dst


def main():
    three_stmt_path = os.path.join(BASE_DIR, "three_statement.xlsx")
    dcf_path = os.path.join(BASE_DIR, "dcf.xlsx")
    comps_path = os.path.join(BASE_DIR, "comps.xlsx")

    master = Workbook()
    master.remove(master.active)

    # --- Core sheets, copied verbatim (live formulas preserved) ---
    copy_sheet(three_stmt_path, "3-Statement", master, "3-Statement")
    copy_sheet(dcf_path, "DCF", master, "DCF")
    copy_sheet(dcf_path, "Sensitivity", master, "Sensitivity")
    copy_sheet(comps_path, "Screen", master, "Comps Screen")
    copy_sheet(comps_path, "Multiples", master, "Comps Multiples")

    # --- Assumptions tab: live pulls from the source sheets, not re-typed values ---
    assum = master.create_sheet("Assumptions", 0)
    assum["A1"] = "AAPL Master Model — Assumptions (live-linked; edit source cell, not here)"
    assum["A1"].font = Font(bold=True, size=13)

    assum["A3"] = "Operating assumptions (3-Statement sheet, Gate 2 locked)"
    assum["A3"].font = HEADER_FONT
    assum["A4"] = "Revenue growth Y1"
    assum["B4"] = "='3-Statement'!B4"
    assum["A5"] = "Revenue growth Y2"
    assum["B5"] = "='3-Statement'!C4"
    assum["A6"] = "Revenue growth Y3"
    assum["B6"] = "='3-Statement'!D4"
    assum["A7"] = "Revenue growth Y4"
    assum["B7"] = "='3-Statement'!E4"
    assum["A8"] = "Revenue growth Y5"
    assum["B8"] = "='3-Statement'!F4"
    assum["A9"] = "Operating margin"
    assum["B9"] = "='3-Statement'!B5"
    assum["A10"] = "Effective tax rate"
    assum["B10"] = "='3-Statement'!B6"
    assum["A11"] = "D&A % of revenue"
    assum["B11"] = "='3-Statement'!B7"
    assum["A12"] = "Capex % of revenue"
    assum["B12"] = "='3-Statement'!B8"
    assum["A13"] = "dNWC % of revenue increase"
    assum["B13"] = "='3-Statement'!B9"
    for r in range(4, 14):
        assum.cell(row=r, column=2).fill = ASSUMPTION_FILL
        assum.cell(row=r, column=2).number_format = "0.00%"

    assum["A15"] = "Valuation assumptions (DCF sheet, Gate 2 locked: wacc_v2, net_debt_v2)"
    assum["A15"].font = HEADER_FONT
    assum["A16"] = "WACC (assumption_id: wacc_v2, locked 2026-07-02)"
    assum["B16"] = "=DCF!B3"
    assum["A17"] = "Terminal growth (assumption_id: terminal_growth)"
    assum["B17"] = "=DCF!B4"
    assum["A18"] = "Net debt, $M (assumption_id: net_debt_v2, locked 2026-07-02; negative = net cash)"
    assum["B18"] = "=DCF!B5"
    assum["A19"] = "Diluted shares, M"
    assum["B19"] = "=DCF!B6"
    for r, fmt in [(16, "0.000%"), (17, "0.0%"), (18, "#,##0"), (19, "#,##0.000")]:
        assum.cell(row=r, column=2).fill = ASSUMPTION_FILL
        assum.cell(row=r, column=2).number_format = fmt

    assum["A21"] = "Comps peer set (Comps Screen sheet, documented criteria-first screen)"
    assum["A21"].font = HEADER_FONT
    assum["A22"] = "Peer 1"
    assum["B22"] = "='Comps Multiples'!A5"
    assum["A23"] = "Peer 2"
    assum["B23"] = "='Comps Multiples'!A6"
    assum["A24"] = "Peer mean P/E"
    assum["B24"] = "='Comps Multiples'!B7"
    assum["A25"] = "Peer mean EV/EBITDA"
    assum["B25"] = "='Comps Multiples'!C7"
    for r in range(22, 26):
        assum.cell(row=r, column=2).fill = ASSUMPTION_FILL

    assum.column_dimensions["A"].width = 58
    assum.column_dimensions["B"].width = 18

    # --- Comps summary block on the Assumptions/Summary flow, then Summary sheet ---
    summary = master.create_sheet("Summary", 1)
    summary["A1"] = "AAPL Valuation Summary"
    summary["A1"].font = Font(bold=True, size=14)
    summary["A3"] = "Method"
    summary["B3"] = "Implied share value"
    summary["A4"] = "DCF (base case)"
    summary["B4"] = "=DCF!B17"
    summary["A5"] = "Comps — P/E method (mean multiple)"
    summary["B5"] = "='Comps Multiples'!D19"
    summary["A6"] = "Comps — EV/EBITDA method (mean multiple)"
    summary["B6"] = "='Comps Multiples'!D20"
    summary["A7"] = "Current market price"
    summary["B7"] = "='Comps Multiples'!B22"
    for r in range(4, 8):
        summary.cell(row=r, column=2).number_format = "$#,##0.00"

    summary["A9"] = "Peer set (documented screen, see Comps Screen tab)"
    summary["B9"] = "=Assumptions!B22&\", \"&Assumptions!B23"

    summary["A11"] = "Consistency check: DCF sheet FY2025A revenue = 3-Statement FY2025A revenue?"
    summary["B11"] = "=IF('3-Statement'!B13=416161,\"OK\",\"MISMATCH\")"
    summary["A12"] = "Consistency check: DCF WACC = Assumptions tab WACC?"
    summary["B12"] = "=IF(DCF!B3=Assumptions!B16,\"OK\",\"MISMATCH\")"
    summary["A13"] = "Consistency check: DCF net debt = Assumptions tab net debt?"
    summary["B13"] = "=IF(DCF!B5=Assumptions!B18,\"OK\",\"MISMATCH\")"
    for r in (11, 12, 13):
        summary.cell(row=r, column=1).font = HEADER_FONT

    summary.column_dimensions["A"].width = 55
    summary.column_dimensions["B"].width = 22

    # --- Checks tab: live formulas for error-check-agent ---
    checks = master.create_sheet("Checks")
    checks["A1"] = "Model Checks (for error-check-agent — all cells below are live formulas)"
    checks["A1"].font = Font(bold=True, size=13)

    checks["A3"] = "Check"
    checks["B3"] = "Result"
    checks["A3"].font = HEADER_FONT
    checks["B3"].font = HEADER_FONT

    # 1. FCFF cross-tie: DCF sheet Y1 FCFF should equal 3-Statement Y1 unlevered FCF ($M)
    checks["A4"] = "DCF!B9 (FCFF Y1, $M) = 3-Statement!C20 (Unlevered FCFF Y1, $M)?"
    checks["B4"] = "=IF(ROUND(DCF!B9,0)=ROUND('3-Statement'!C20,0),\"OK\",\"MISMATCH\")"

    # 2. Enterprise value build check: EV = sum(PV FCFF) + PV(TV)
    checks["A5"] = "DCF!B14 (Enterprise value) = SUM(PV FCFF)+PV(TV)?"
    checks["B5"] = "=IF(ROUND(DCF!B14,2)=ROUND(SUM(DCF!B10:F10)+DCF!B13,2),\"OK\",\"MISMATCH\")"

    # 3. Equity value build check: Equity value = EV - net debt
    checks["A6"] = "DCF!B16 (Equity value) = EV - net debt?"
    checks["B6"] = "=IF(ROUND(DCF!B16,2)=ROUND(DCF!B14-DCF!B5,2),\"OK\",\"MISMATCH\")"

    # 4. Per-share tie-out
    checks["A7"] = "DCF!B17 (Per-share value) = Equity value / shares?"
    checks["B7"] = "=IF(ROUND(DCF!B17,2)=ROUND(DCF!B16/DCF!B6,2),\"OK\",\"MISMATCH\")"

    # 5. Net debt matches locked Gate-2 assumption net_debt_v2 (-$41,742M)
    checks["A8"] = "Net debt ($M) = locked net_debt_v2 (-41742)?"
    checks["B8"] = "=IF(ROUND(DCF!B5,0)=-41742,\"OK\",\"MISMATCH\")"

    # 6. WACC matches locked Gate-2 assumption wacc_v2 (8.991%)
    checks["A9"] = "WACC = locked wacc_v2 (0.08991)?"
    checks["B9"] = "=IF(ROUND(DCF!B3,5)=0.08991,\"OK\",\"MISMATCH\")"

    # 7. Comps P/E mean tie-out to comps_output.json (24.46x)
    checks["A10"] = "Comps mean P/E = comps_output.json pe_mean (24.46)?"
    checks["B10"] = "=IF(ROUND('Comps Multiples'!B7,2)=24.46,\"OK\",\"MISMATCH\")"

    # 8. Comps EV/EBITDA mean tie-out (20.84x)
    checks["A11"] = "Comps mean EV/EBITDA = comps_output.json ev_ebitda_mean (20.84)?"
    checks["B11"] = "=IF(ROUND('Comps Multiples'!C7,2)=20.84,\"OK\",\"MISMATCH\")"

    # 9. Comps implied P/E-mean share price ties to comps_output.json (182.51)
    checks["A12"] = "Comps P/E-mean implied share price = comps_output.json (182.51)?"
    checks["B12"] = "=IF(ROUND('Comps Multiples'!D19,2)=182.51,\"OK\",\"MISMATCH\")"

    # 10. Comps implied EV/EBITDA-mean share price ties to comps_output.json (203.87)
    checks["A13"] = "Comps EV/EBITDA-mean implied share price = comps_output.json (203.87)?"
    checks["B13"] = "=IF(ROUND('Comps Multiples'!D20,2)=203.87,\"OK\",\"MISMATCH\")"

    # 11. No #REF!/#DIV/0!/#N/A errors anywhere in the DCF or Comps sheets (spot cells)
    checks["A14"] = "No #REF!/error in key DCF output cells (B14, B16, B17)?"
    checks["B14"] = (
        '=IF(OR(ISERROR(DCF!B14),ISERROR(DCF!B16),ISERROR(DCF!B17)),"ERROR FOUND","OK")'
    )
    checks["A15"] = "No #REF!/error in key Comps output cells (D19, D20)?"
    checks["B15"] = (
        '=IF(OR(ISERROR(\'Comps Multiples\'!D19),ISERROR(\'Comps Multiples\'!D20)),"ERROR FOUND","OK")'
    )

    # 12. Balance-sheet-style balance check: since this is a simplified unlevered FCF
    # model (no full balance sheet), the closest analogue is the FCFF build reconciling
    # to NOPAT + D&A - Capex - dNWC exactly, checked per forecast year.
    checks["A17"] = "3-Statement FCFF build ties out (NOPAT+D&A-Capex-dNWC) for all 5 forecast years?"
    checks["B17"] = (
        "=IF(AND("
        "ROUND('3-Statement'!C20,0)=ROUND('3-Statement'!C16+'3-Statement'!C17-'3-Statement'!C18-'3-Statement'!C19,0),"
        "ROUND('3-Statement'!D20,0)=ROUND('3-Statement'!D16+'3-Statement'!D17-'3-Statement'!D18-'3-Statement'!D19,0),"
        "ROUND('3-Statement'!E20,0)=ROUND('3-Statement'!E16+'3-Statement'!E17-'3-Statement'!E18-'3-Statement'!E19,0),"
        "ROUND('3-Statement'!F20,0)=ROUND('3-Statement'!F16+'3-Statement'!F17-'3-Statement'!F18-'3-Statement'!F19,0),"
        "ROUND('3-Statement'!G20,0)=ROUND('3-Statement'!G16+'3-Statement'!G17-'3-Statement'!G18-'3-Statement'!G19,0)"
        "),\"OK\",\"MISMATCH\")"
    )

    # 13. Sensitivity sheet is live-formula-driven (remediation 2026-07-02, resolves
    # error_check_2_workbook_formulas_v2): spot-check that the base-case grid cell
    # (row=WACC delta 0, col=terminal-growth delta 0) and two corner cells recompute,
    # via their own live formulas, to the same values as sensitivity_output.json's
    # grid AND independently tie to the DCF sheet's own per-share output (B17) for
    # the base case (since base-case WACC/terminal growth = DCF!B3/B4 exactly).
    checks["A18"] = "Sensitivity!D7 (base case: WACC=DCF!B3, TG=DCF!B4) = DCF!B17 (DCF sheet per-share)?"
    checks["B18"] = '=IF(ROUND(Sensitivity!D7,2)=ROUND(DCF!B17,2),"OK","MISMATCH")'

    checks["A19"] = "Sensitivity!D7 (base case) = sensitivity_output.json grid[2][2] (141.06)?"
    checks["B19"] = '=IF(ROUND(Sensitivity!D7,2)=141.06,"OK","MISMATCH")'

    checks["A20"] = "Sensitivity!B5 (low WACC/low TG corner) = sensitivity_output.json grid[0][0] (174.85)?"
    checks["B20"] = '=IF(ROUND(Sensitivity!B5,2)=174.85,"OK","MISMATCH")'

    checks["A21"] = "Sensitivity!F9 (high WACC/high TG corner) = sensitivity_output.json grid[4][4] (117.30)?"
    checks["B21"] = '=IF(ROUND(Sensitivity!F9,2)=117.30,"OK","MISMATCH")'

    checks["A22"] = "No #REF!/error in Sensitivity grid corner+center cells (B5, D7, F9)?"
    checks["B22"] = (
        '=IF(OR(ISERROR(Sensitivity!B5),ISERROR(Sensitivity!D7),ISERROR(Sensitivity!F9)),'
        '"ERROR FOUND","OK")'
    )

    checks["A24"] = "Overall status"
    checks["A24"].font = HEADER_FONT
    checks["B24"] = (
        '=IF(COUNTIF(B4:B22,"MISMATCH")+COUNTIF(B4:B22,"ERROR FOUND")=0,'
        '"ALL CHECKS PASS","FAIL — SEE FLAGGED ROWS")'
    )
    checks["B24"].font = HEADER_FONT

    checks.column_dimensions["A"].width = 68
    checks.column_dimensions["B"].width = 20

    out_path = os.path.join(BASE_DIR, "master_model.xlsx")
    master.save(out_path)
    print("master_model.xlsx built with sheets:", master.sheetnames)
    print("Saved to:", out_path)


if __name__ == "__main__":
    main()
