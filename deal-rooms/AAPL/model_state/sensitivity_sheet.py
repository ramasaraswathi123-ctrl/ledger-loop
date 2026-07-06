"""Shared builder for the DCF workbook's Sensitivity sheet, used by both
build_workbook.py (dcf.xlsx) and build_master_workbook.py (master_model.xlsx),
so the two workbooks can never drift on how the grid is constructed.

Remediation pass (2026-07-02, resolving review_log.json flag
error_check_2_workbook_formulas_v2): the WACC x terminal-growth per-share grid
is now 100% live Excel formulas, not literal values pasted from
sensitivity_output.json. Editing DCF!B3 (WACC) or DCF!B4 (terminal growth) now
recomputes the entire grid, including which cell is highlighted as the base
case.

Formula design:
  - Row axis (WACC, column A, rows 5-9): each cell = DCF!$B$3 + a fixed delta
    (-0.02, -0.01, 0, +0.01, +0.02), i.e. a live formula centered on the DCF
    sheet's own WACC input cell, not a re-typed number.
  - Column axis (terminal growth, row 4, columns B-F): each cell = DCF!$B$4 +
    a fixed delta (-0.01, -0.005, 0, +0.005, +0.01), same live-centering
    approach off DCF!$B$4.
  - Grid cell (row r, col c): re-derives the full DCF chain (PV of 5 years of
    FCFF, terminal value, PV of TV, enterprise value, equity value,
    per-share) using that row's WACC cell and that column's terminal-growth
    cell, referencing the SAME FCFF row (DCF!B9:F9) and the SAME net-debt /
    shares cells (DCF!B5, DCF!B6) already used by the DCF sheet itself — no
    duplicated/re-typed FCFF, net debt, or share count. Only WACC and
    terminal growth vary per cell, matching dcf_calc.compute_dcf's
    wacc_override / terminal_growth_override semantics exactly.
  - One SUMPRODUCT-based formula per cell (no helper columns needed) since
    FCFF!B9:F9 is a fixed 5-cell array independent of WACC/terminal growth.
"""

from openpyxl.styles import Font, PatternFill

HEADER_FONT = Font(bold=True)
PROPOSED_FILL = PatternFill("solid", fgColor="FFD9B3")

WACC_DELTAS = [-0.02, -0.01, 0.0, 0.01, 0.02]
TG_DELTAS = [-0.01, -0.005, 0.0, 0.005, 0.01]


def build_sensitivity_sheet(wb, sens, terminal_growth_locked, dcf_sheet_name="DCF"):
    """Create a live-formula Sensitivity sheet on workbook `wb`.

    `sens` = parsed sensitivity_output.json (used only for the header/label
    text and for picking the base-case cell to highlight; every numeric grid
    cell itself is a formula, not a value from this dict).
    `terminal_growth_locked` = assumptions.json terminal_growth value, used
    only to decide which cell gets the base-case highlight fill.
    `dcf_sheet_name` = name of the DCF sheet in this workbook (both dcf.xlsx
    and master_model.xlsx use "DCF").
    """
    ws2 = wb.create_sheet("Sensitivity")
    ws2["A1"] = "Per-share value sensitivity: WACC (rows) x Terminal growth (cols) — LIVE FORMULAS"
    ws2["A1"].font = HEADER_FONT
    ws2["A2"] = (
        f"WACC center = '{dcf_sheet_name}'!$B$3 (live); Terminal growth center = "
        f"'{dcf_sheet_name}'!$B$4 (live). Grid recomputes automatically if either changes."
    )
    ws2["A3"] = (
        f"Source logic: mirrors '{dcf_sheet_name}' sheet's own FCFF (B9:F9) / net debt (B5) / "
        f"shares (B6); only WACC and terminal growth vary per cell."
    )

    # --- Column axis: terminal growth, row 4, columns B-F, live off DCF!$B$4 ---
    ws2["A4"] = "WACC \\ Term. growth"
    ws2["A4"].font = HEADER_FONT
    for j, delta in enumerate(TG_DELTAS):
        col = 2 + j
        c = ws2.cell(row=4, column=col, value=f"={dcf_sheet_name}!$B$4+({delta})")
        c.font = HEADER_FONT
        c.number_format = "0.0%"

    # --- Row axis: WACC, column A, rows 5-9, live off DCF!$B$3 ---
    for i, delta in enumerate(WACC_DELTAS):
        r = 5 + i
        c = ws2.cell(row=r, column=1, value=f"={dcf_sheet_name}!$B$3+({delta})")
        c.font = HEADER_FONT
        c.number_format = "0.000%"

    # --- Grid cells: full DCF chain re-derived per (WACC, terminal growth) pair ---
    fcff_range = f"'{dcf_sheet_name}'!$B$9:$F$9"
    net_debt_cell = f"'{dcf_sheet_name}'!$B$5"
    shares_cell = f"'{dcf_sheet_name}'!$B$6"
    last_fcff_cell = f"'{dcf_sheet_name}'!$F$9"

    for i in range(len(WACC_DELTAS)):
        r = 5 + i
        wacc_cell = f"$A${r}"
        for j in range(len(TG_DELTAS)):
            col = 2 + j
            tg_cell = ws2.cell(row=4, column=col).coordinate
            tg_ref = f"${tg_cell[0]}$4"
            # PV of 5 years of FCFF: SUMPRODUCT(FCFF_i / (1+wacc)^i) for i=1..5
            pv_fcff = (
                f"SUMPRODUCT({fcff_range},1/(1+{wacc_cell})^{{1,2,3,4,5}})"
            )
            # Terminal value on year-5 FCFF, discounted back 5 years
            tv = f"({last_fcff_cell}*(1+{tg_ref})/({wacc_cell}-{tg_ref}))"
            pv_tv = f"({tv}/(1+{wacc_cell})^5)"
            ev = f"({pv_fcff}+{pv_tv})"
            equity = f"({ev}-{net_debt_cell})"
            per_share = f"={equity}/{shares_cell}"
            cell = ws2.cell(row=r, column=col, value=per_share)
            cell.number_format = "#,##0.00"

    # Highlight the base-case cell: WACC delta 0 (row 7) x terminal growth delta
    # matching the locked assumption (col determined by which TG_DELTAS entry is
    # 0, i.e. column D, since terminal_growth_locked equals the sensitivity center
    # by construction of sensitivity_calc.py).
    base_row = 5 + WACC_DELTAS.index(0.0)
    base_col = 2 + TG_DELTAS.index(0.0)
    ws2.cell(row=base_row, column=base_col).fill = PROPOSED_FILL

    ws2.column_dimensions["A"].width = 20
    for col_letter in ["B", "C", "D", "E", "F"]:
        ws2.column_dimensions[col_letter].width = 12

    return ws2
