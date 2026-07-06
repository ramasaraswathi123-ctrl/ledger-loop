"""
build_comps_xlsx.py -- writes comps.xlsx from comps_output.json using live formulas
(xlsx-build skill: raw inputs are literals, everything derived is a formula).

Run: python build_comps_xlsx.py
"""

import json
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    with open(os.path.join(HERE, "comps_screen.json")) as f:
        screen = json.load(f)
    with open(os.path.join(HERE, "comps_output.json")) as f:
        calc = json.load(f)

    wb = openpyxl.Workbook()

    bold = Font(bold=True)
    header_fill = PatternFill("solid", fgColor="D9E1F2")
    input_font = Font(color="0000FF")  # blue = raw input, per labeling convention
    fail_fill = PatternFill("solid", fgColor="F8CBAD")
    pass_fill = PatternFill("solid", fgColor="C6E0B4")

    # ---------------- Sheet 1: Screen ----------------
    ws = wb.active
    ws.title = "Screen"
    ws["A1"] = "AAPL Comps -- Default Screen (comps-screen skill)"
    ws["A1"].font = Font(bold=True, size=13)

    ws["A3"] = "Criteria (documented up front)"
    ws["A3"].font = bold
    row = 4
    for key, val in screen["criteria"].items():
        ws.cell(row=row, column=1, value=key)
        ws.cell(row=row, column=2, value=val)
        ws.cell(row=row, column=1).font = bold
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Candidate Universe -- Default Screen Result").font = bold
    row += 1
    headers = ["Ticker", "Name", "SIC", "Market Cap ($)", "Rev Growth YoY",
               "Operating Margin", "Default Screen Pass?", "Fail Reasons"]
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = bold
        cell.fill = header_fill
    header_row = row
    row += 1
    for item in screen["default_screen"]:
        ws.cell(row=row, column=1, value=item["ticker"])
        ws.cell(row=row, column=2, value=item["name"])
        ws.cell(row=row, column=3, value=item["sic_code"])
        ws.cell(row=row, column=4, value=item["market_cap"])
        ws.cell(row=row, column=5, value=item["revenue_growth_ttm_yoy"])
        ws.cell(row=row, column=6, value=item["operating_margin"])
        pass_cell = ws.cell(row=row, column=7, value="PASS" if item["default_screen_pass"] else "FAIL")
        pass_cell.fill = pass_fill if item["default_screen_pass"] else fail_fill
        ws.cell(row=row, column=8, value="; ".join(item["default_screen_reasons_if_fail"]) or "-")
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Documented Deviations (qualitative pass)").font = bold
    row += 1
    dev_headers = ["Ticker", "Action", "Rationale"]
    for c, h in enumerate(dev_headers, start=1):
        cell = ws.cell(row=row, column=c, value=h)
        cell.font = bold
        cell.fill = header_fill
    row += 1
    for dev in screen["deviations"]:
        ws.cell(row=row, column=1, value=dev["ticker"])
        ws.cell(row=row, column=2, value=dev["action"])
        cell = ws.cell(row=row, column=3, value=dev["rationale"])
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        row += 1

    row += 1
    ws.cell(row=row, column=1, value="Final Peer Set:").font = bold
    ws.cell(row=row, column=2, value=", ".join(screen["final_peer_set"]))
    row += 1
    ws.cell(row=row, column=1, value="Note:").font = bold
    note_cell = ws.cell(row=row, column=2, value=screen["note"])
    note_cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 40
    ws.column_dimensions["D"].width = 18
    for col in ("E", "F", "G", "H"):
        ws.column_dimensions[col].width = 20

    # ---------------- Sheet 2: Multiples (live formulas) ----------------
    ws2 = wb.create_sheet("Multiples")
    ws2["A1"] = "AAPL Comps -- Trading Multiples & Implied Value"
    ws2["A1"].font = Font(bold=True, size=13)

    peer_tickers = calc["final_peer_set"]

    ws2["A3"] = "Peer Trading Multiples (raw inputs, source_registry.json facts)"
    ws2["A3"].font = bold
    ws2["A4"] = "Ticker"
    ws2["B4"] = "P/E"
    ws2["C4"] = "EV/EBITDA"
    for c in ("A4", "B4", "C4"):
        ws2[c].font = bold
        ws2[c].fill = header_fill

    peer_row_start = 5
    for i, t in enumerate(peer_tickers):
        r = peer_row_start + i
        ws2.cell(row=r, column=1, value=t)
        pe_cell = ws2.cell(row=r, column=2, value=calc["peer_multiples"][t]["pe"])
        pe_cell.font = input_font
        ev_cell = ws2.cell(row=r, column=3, value=calc["peer_multiples"][t]["ev_ebitda"])
        ev_cell.font = input_font
    peer_row_end = peer_row_start + len(peer_tickers) - 1

    mean_row = peer_row_end + 1
    median_row = peer_row_end + 2
    ws2.cell(row=mean_row, column=1, value="Mean").font = bold
    ws2.cell(row=mean_row, column=2, value=f"=AVERAGE(B{peer_row_start}:B{peer_row_end})")
    ws2.cell(row=mean_row, column=3, value=f"=AVERAGE(C{peer_row_start}:C{peer_row_end})")
    ws2.cell(row=median_row, column=1, value="Median").font = bold
    ws2.cell(row=median_row, column=2, value=f"=MEDIAN(B{peer_row_start}:B{peer_row_end})")
    ws2.cell(row=median_row, column=3, value=f"=MEDIAN(C{peer_row_start}:C{peer_row_end})")

    # AAPL raw inputs block
    inputs_row = median_row + 2
    ws2.cell(row=inputs_row, column=1, value="AAPL Inputs (source_registry.json facts)").font = bold
    labels = [
        ("Diluted EPS (FY2025)", calc["aapl_inputs"]["diluted_eps_fy25"]),
        ("EBITDA (FY2025, Op Income + D&A)", calc["aapl_inputs"]["ebitda_fy25"]),
        ("Diluted Shares (FY2025)", calc["aapl_inputs"]["diluted_shares_fy25"]),
        ("Net Debt (incl. marketable securities)", calc["aapl_inputs"]["net_debt_full_incl_marketable_securities"]),
        ("Current Share Price (2026-07-01)", calc["aapl_inputs"]["current_share_price_20260701"]),
    ]
    input_cells = {}
    r = inputs_row + 1
    for label, val in labels:
        ws2.cell(row=r, column=1, value=label)
        cell = ws2.cell(row=r, column=2, value=val)
        cell.font = input_font
        input_cells[label] = f"B{r}"
        r += 1

    eps_cell = input_cells["Diluted EPS (FY2025)"]
    ebitda_cell = input_cells["EBITDA (FY2025, Op Income + D&A)"]
    shares_cell = input_cells["Diluted Shares (FY2025)"]
    netdebt_cell = input_cells["Net Debt (incl. marketable securities)"]
    price_cell = input_cells["Current Share Price (2026-07-01)"]

    # Implied value block -- live formulas referencing peer P/E, EV/EBITDA cells and AAPL inputs
    implied_row = r + 1
    ws2.cell(row=implied_row, column=1, value="Implied AAPL Share Price").font = bold
    header_r = implied_row + 1
    ws2.cell(row=header_r, column=1, value="Method").font = bold
    ws2.cell(row=header_r, column=2, value="MSFT-based").font = bold
    ws2.cell(row=header_r, column=3, value="GOOGL-based").font = bold
    ws2.cell(row=header_r, column=4, value="Mean multiple").font = bold
    ws2.cell(row=header_r, column=5, value="Median multiple").font = bold
    for c in range(1, 6):
        ws2.cell(row=header_r, column=c).fill = header_fill

    pe_row = header_r + 1
    ws2.cell(row=pe_row, column=1, value="P/E method")
    ws2.cell(row=pe_row, column=2, value=f"=B{peer_row_start}*{eps_cell}")
    ws2.cell(row=pe_row, column=3, value=f"=B{peer_row_start+1}*{eps_cell}")
    ws2.cell(row=pe_row, column=4, value=f"=B{mean_row}*{eps_cell}")
    ws2.cell(row=pe_row, column=5, value=f"=B{median_row}*{eps_cell}")

    ev_row = pe_row + 1
    ws2.cell(row=ev_row, column=1, value="EV/EBITDA method")
    # implied EV = multiple * EBITDA; implied equity = EV - net debt; per share = equity / shares
    ws2.cell(row=ev_row, column=2, value=f"=(C{peer_row_start}*{ebitda_cell}-{netdebt_cell})/{shares_cell}")
    ws2.cell(row=ev_row, column=3, value=f"=(C{peer_row_start+1}*{ebitda_cell}-{netdebt_cell})/{shares_cell}")
    ws2.cell(row=ev_row, column=4, value=f"=(C{mean_row}*{ebitda_cell}-{netdebt_cell})/{shares_cell}")
    ws2.cell(row=ev_row, column=5, value=f"=(C{median_row}*{ebitda_cell}-{netdebt_cell})/{shares_cell}")

    for rr in (pe_row, ev_row):
        for c in range(2, 6):
            ws2.cell(row=rr, column=c).number_format = "$#,##0.00"

    # Reference: current market price and old shortcut, for context
    ctx_row = ev_row + 2
    ws2.cell(row=ctx_row, column=1, value="Current AAPL share price (market)").font = bold
    ws2.cell(row=ctx_row, column=2, value=f"={price_cell}")
    ws2.cell(row=ctx_row, column=2).number_format = "$#,##0.00"

    ws2.cell(row=ctx_row + 1, column=1, value="Prior shortcut implied value (MSFT/GOOGL trailing P/E, undocumented screen)").font = bold
    ws2.cell(row=ctx_row + 1, column=2, value=calc["comparison_to_prior_shortcut"]["prior_shortcut_implied_share_price"])
    ws2.cell(row=ctx_row + 1, column=2).number_format = "$#,##0.00"
    ws2.cell(row=ctx_row + 1, column=2).font = input_font

    ws2.column_dimensions["A"].width = 42
    for col in ("B", "C", "D", "E"):
        ws2.column_dimensions[col].width = 16

    out_path = os.path.join(HERE, "comps.xlsx")
    wb.save(out_path)
    print(f"Wrote: {out_path}")


if __name__ == "__main__":
    main()
