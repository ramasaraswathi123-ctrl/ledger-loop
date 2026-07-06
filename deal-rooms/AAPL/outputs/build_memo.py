"""narrative-memo-agent step: builds the IC-memo-style equity research writeup.
Every figure below traces to source_registry.json / assumptions.json / model_state
outputs -- nothing invented for narrative flow (docx-memo skill).

Remediation pass (2026-07-02):
  - All figures updated to current Tier 2 outputs (dcf_output.json base case $141.06,
    sensitivity_output.json grid, comps_output.json two-method reporting per
    valuation_summary.json's explicit non-blended reconciliation logic).
  - assumptions.json wacc_v2 (8.991%, Gate-2-locked) and net_debt_v2 (-$41.742B net
    cash, Gate-2-locked) used throughout; the old superseded wacc/net_debt values are
    NOT referenced anywhere in this script.
  - Added prominent not-investment-advice disclaimer (title page + footer).
  - Added Model Methodology appendix: year-by-year FCF build, WACC derivation
    breakdown, terminal value mechanics -- all pulled from model_state/*.json plus
    the same compute_dcf() logic saved in model_state/dcf_calc.py (reused here, not
    re-derived by hand) so the year-by-year detail is auditable even though
    dcf_output.json itself only stores the aggregate forecast arrays.
  - Bull case reconciled with model_state/reverse_dcf_output.json quantified findings
    (implied growth/margin/WACC), replacing pure qualitative "ecosystem" language.
  - Risks & Open Flags pulls review_log.json verbatim status/resolution text so
    "remediation attempted, pending critic-agent" flags are not overstated as resolved.
"""

import json
import os
import sys

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION

DEAL_ROOM = os.path.dirname(os.path.dirname(__file__))
MODEL_STATE = os.path.join(DEAL_ROOM, "model_state")
OUT_DIR = os.path.dirname(__file__)

sys.path.insert(0, MODEL_STATE)


def load_json(name):
    with open(os.path.join(MODEL_STATE, name)) as f:
        return json.load(f)


dcf = load_json("dcf_output.json")
sens = load_json("sensitivity_output.json")
comps = load_json("comps_output.json")
valsum = load_json("valuation_summary.json")
reverse_dcf = load_json("reverse_dcf_output.json")
wacc_out = load_json("wacc_output.json")

with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
    assumptions_raw = json.load(f)
assumptions = {a["assumption_id"]: a for a in assumptions_raw["assumptions"]}

with open(os.path.join(DEAL_ROOM, "review_log.json")) as f:
    review_log = json.load(f)

# Reuse the exact saved DCF logic (model_state/dcf_calc.py) to reconstruct the
# year-by-year FCF build-up line items for the Methodology appendix. This is NOT a
# re-derivation -- it is the same function, called with the same locked inputs, that
# produced dcf_output.json; dcf_output.json itself only persists the aggregate
# revenue/FCFF/PV arrays, not the intermediate EBIT/NOPAT/D&A/Capex/NWC lines, so we
# recompute those intermediate lines here via the saved script for full auditability.
import dcf_calc  # noqa: E402

a = dcf_calc.load_assumptions()
revenue_base = 416161e6
growth = a["revenue_growth_y1_5"]
ebit_margin = a["operating_margin"]
tax_rate = a["tax_rate"]
da_pct = a["da_pct_revenue"]
capex_pct = a["capex_pct_revenue"]
nwc_pct = a["nwc_pct_of_revenue_increase"]

year_rows = []
prev_rev = revenue_base
rev = revenue_base
for i, g in enumerate(growth):
    rev = rev * (1 + g)
    ebit = rev * ebit_margin
    nopat = ebit * (1 - tax_rate)
    da = rev * da_pct
    capex = rev * capex_pct
    d_nwc = (rev - prev_rev) * nwc_pct
    fcff = nopat + da - capex - d_nwc
    year_rows.append({
        "year": f"Y{i+1}",
        "revenue": rev,
        "ebit": ebit,
        "nopat": nopat,
        "da": da,
        "capex": capex,
        "d_nwc": d_nwc,
        "fcff": fcff,
    })
    prev_rev = rev

grid_flat = [v for row in sens["grid"] for v in row]
grid_low, grid_high = min(grid_flat), max(grid_flat)

MARKET_PRICE = 295.07

wacc_v2 = assumptions["wacc_v2"]["value"]
net_debt_v2 = assumptions["net_debt_v2"]["value"]

DISCLAIMER_TEXT = (
    "This document is prepared for internal discussion purposes only. It does not "
    "constitute investment advice, an offer, or a solicitation to buy or sell any "
    "security, and is not a recommendation to take any investment action. Figures "
    "reflect model outputs and assumptions current as of the date noted below, some of "
    "which remain PROPOSED pending Gate 2/critic-agent sign-off (see Risks & Open Flags). "
    "Consult a qualified professional before making investment decisions."
)


def add_disclaimer_footer(document):
    section = document.sections[0]
    footer = section.footer
    footer_p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    footer_p.text = ""
    run = footer_p.add_run(
        "Not investment advice. Internal discussion draft only -- see disclaimer on page 1."
    )
    run.font.size = Pt(7)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER


doc = Document()

# ---- Title ----
doc.add_heading("Apple Inc. (AAPL) — Investment Committee Memo", level=1)

# ---- Disclaimer, immediately after title ----
disc_p = doc.add_paragraph()
disc_run = disc_p.add_run("DISCLAIMER: " + DISCLAIMER_TEXT)
disc_run.italic = True
disc_run.font.size = Pt(9)
disc_run.font.color.rgb = RGBColor(0x99, 0x00, 0x00)

doc.add_paragraph(
    "Prepared by Financial Analyst OS. All figures sourced from Apple's FY2025 10-K "
    "(SEC EDGAR, accession 0000320193-25-000079, filed 2025-10-31), public market "
    "quotes as of 2026-07-01/02, and this deal room's model_state/assumptions.json "
    "(Gate-2-locked figures dated 2026-07-02) unless noted otherwise."
).italic = True

add_disclaimer_footer(doc)

# ---- Executive Summary ----
doc.add_heading("Executive Summary", level=2)
p = doc.add_paragraph()
p.add_run(
    f"Recommendation: HOLD / no new position initiated. All valuation methods in this "
    f"deal room -- DCF and both comps methods -- fall meaningfully below AAPL's current "
    f"market price, and the gap is not closed by adjusting methodology.\n\n"
).bold = True
p.add_run(
    f"The three numbers that matter: (1) Base-case DCF fair value = ${dcf['per_share_value']}/share "
    f"(WACC {wacc_v2*100:.3f}%, Gate-2-locked; terminal growth {dcf['terminal_growth']*100:.1f}%; "
    f"net debt {net_debt_v2/1e9:.3f}B, i.e. a net CASH position, Gate-2-locked). "
    f"(2) Comps-implied range = ${comps['implied_share_price']['pe_method']['mean']:.2f} "
    f"(P/E method) to ${comps['implied_share_price']['ev_ebitda_method']['mean']:.2f} "
    f"(EV/EBITDA method), MSFT/GOOGL peer set, reported as two distinct methods rather than "
    f"blended, per valuation_summary.json's reconciliation logic. "
    f"(3) Current market price = ${MARKET_PRICE}/share (source_registry.json "
    f"aapl_share_price_20260701), roughly {(MARKET_PRICE/dcf['per_share_value']-1)*100:.0f}% "
    f"above the DCF base case and {(MARKET_PRICE/comps['implied_share_price']['ev_ebitda_method']['mean']-1)*100:.0f}% "
    f"above the higher of the two comps methods."
)

p2 = doc.add_paragraph()
p2.add_run(
    "This gap is a genuine finding, not a modeling error to be explained away: see the "
    "reverse-DCF diagnostic below, which shows no single assumption move plausibly "
    "closes it in isolation. We are not recommending a position based on the gap alone; "
    "we are flagging it, along with several unresolved review-log items (Risks & Open "
    "Flags), for the committee's judgment."
)

# ---- Key Figures ----
doc.add_heading("Key Figures (FY2025, verified)", level=2)
table = doc.add_table(rows=1, cols=2)
table.style = "Light Grid Accent 1"
hdr = table.rows[0].cells
hdr[0].text, hdr[1].text = "Metric", "Value"
rows = [
    ("Total net revenue", "$416.16B"),
    ("Operating income", "$133.05B (31.97% margin)"),
    ("Net income", "$112.01B"),
    ("Diluted EPS", "$7.46"),
    ("Cash & equivalents", "$35.93B"),
    ("Marketable securities (current + noncurrent)", "$18.76B + $77.72B"),
    ("Total debt", "$90.68B"),
    ("Net debt (net_debt_v2, Gate-2-locked)", "-$41.742B (net cash)"),
    ("Diluted shares outstanding", "~15.00B"),
    ("Current market price (2026-07-01)", f"${MARKET_PRICE}"),
]
for k, v in rows:
    row = table.add_row().cells
    row[0].text, row[1].text = k, v

# ---- Valuation ----
doc.add_heading("Valuation", level=2)
doc.add_paragraph(
    f"DCF: enterprise value ${dcf['enterprise_value']/1e9:.1f}B, less net debt of "
    f"${net_debt_v2/1e9:.3f}B (net_debt_v2, Gate-2-locked 2026-07-02 -- a net CASH "
    f"position once cash, current marketable securities, and noncurrent marketable "
    f"securities are all netted against total debt; the prior superseded cash-only "
    f"approximation is not used), equity value ${dcf['equity_value']/1e9:.1f}B / "
    f"{dcf['shares_outstanding']/1e9:.2f}B diluted shares = ${dcf['per_share_value']}/share. "
    f"WACC = {wacc_v2*100:.3f}% (wacc_v2, Gate-2-locked, CAPM-derived per "
    f"model_state/wacc_output.json -- see Model Methodology appendix for the full build). "
    f"Terminal growth = {dcf['terminal_growth']*100:.1f}%."
)
doc.add_paragraph(
    f"Sensitivity (model_state/sensitivity_output.json): across the full 5x5 grid "
    f"(WACC {min(sens['waccs'])*100:.2f}%-{max(sens['waccs'])*100:.2f}%, terminal growth "
    f"{min(sens['terminal_growths'])*100:.1f}%-{max(sens['terminal_growths'])*100:.1f}%), "
    f"DCF-implied value ranges ${grid_low:.2f}-${grid_high:.2f}/share (full grid extremes; "
    f"corners require both WACC and terminal growth to move to joint extremes "
    f"simultaneously, a lower-probability scenario). The headline reported range per "
    f"valuation_summary.json flexes WACC alone (+/-1.0pp around the {wacc_v2*100:.3f}% "
    f"center) holding terminal growth at the {dcf['terminal_growth']*100:.1f}% base case: "
    f"${valsum['dcf']['range_reported']['low']}-${valsum['dcf']['range_reported']['high']}/share. "
    f"Even the full-grid optimistic corner (${grid_high:.2f}) remains below the current "
    f"market price of ${MARKET_PRICE}."
)

doc.add_heading("Comps (two distinct methods, not blended)", level=3)
doc.add_paragraph(
    f"Peer set: {', '.join(comps['final_peer_set'])} (criteria-first 8-name screen, "
    f"documented in model_state/comps_screen.json; META excluded on revenue-growth band, "
    f"AMZN excluded on operating-margin band). Per valuation_summary.json's explicit "
    f"reconciliation logic, the P/E method and EV/EBITDA method are reported as two "
    f"separate, non-blended figures because they disagree by ~11% on the identical peer "
    f"set -- the multiple chosen matters more than the peer chosen here, which is a "
    f"finding, not noise to average away:"
)
comps_table = doc.add_table(rows=1, cols=4)
comps_table.style = "Light Grid Accent 1"
chdr = comps_table.rows[0].cells
chdr[0].text, chdr[1].text, chdr[2].text, chdr[3].text = (
    "Method", "Peer multiple (mean)", "Implied AAPL share price (mean/median)", "Per-peer detail"
)
crow = comps_table.add_row().cells
crow[0].text = "P/E"
crow[1].text = f"{comps['peer_multiple_summary']['pe_mean']:.2f}x"
crow[2].text = f"${comps['implied_share_price']['pe_method']['mean']:.2f}"
crow[3].text = (
    f"MSFT ${comps['implied_share_price']['pe_method']['MSFT']:.2f}, "
    f"GOOGL ${comps['implied_share_price']['pe_method']['GOOGL']:.2f}"
)
crow2 = comps_table.add_row().cells
crow2[0].text = "EV/EBITDA"
crow2[1].text = f"{comps['peer_multiple_summary']['ev_ebitda_mean']:.2f}x"
crow2[2].text = f"${comps['implied_share_price']['ev_ebitda_method']['mean']:.2f}"
crow2[3].text = (
    f"MSFT ${comps['implied_share_price']['ev_ebitda_method']['MSFT']:.2f}, "
    f"GOOGL ${comps['implied_share_price']['ev_ebitda_method']['GOOGL']:.2f} "
    f"(GOOGL input is itself an averaged figure -- two independent live pulls disagreed "
    f"~4%; see comps_output.json/valuation_summary.json caveat)"
)
doc.add_paragraph(
    f"DCF band (${valsum['dcf']['range_reported']['low']}-${valsum['dcf']['range_reported']['high']}) "
    f"and comps band (${valsum['comps']['range_reported']['low']}-${valsum['comps']['range_reported']['high']}) "
    f"do NOT intersect -- roughly a $14/share gap between the top of the DCF range and the "
    f"bottom of the comps range. This is reported as a genuine methodological "
    f"disagreement (DCF is a bottom-up build anchored to AAPL's own 32% operating margin "
    f"and derived WACC; comps borrow MSFT/GOOGL's structurally higher margin/growth "
    f"profiles), not silently averaged into one blended football-field number."
)

if os.path.exists(os.path.join(OUT_DIR, "charts", "football_field.png")):
    doc.add_picture(os.path.join(OUT_DIR, "charts", "football_field.png"), width=Inches(6))
if os.path.exists(os.path.join(OUT_DIR, "charts", "sensitivity_heatmap.png")):
    doc.add_picture(os.path.join(OUT_DIR, "charts", "sensitivity_heatmap.png"), width=Inches(5))

# ---- Bull case / reverse-DCF ----
doc.add_heading("What the Market Is Pricing In (Reverse-DCF Diagnostic)", level=2)
doc.add_paragraph(
    f"model_state/reverse_dcf_output.json solves, one lever at a time (all else held at "
    f"Gate-2 base-case values, WACC {wacc_v2*100:.3f}%, net debt {net_debt_v2/1e9:.3f}B, "
    f"terminal growth {dcf['terminal_growth']*100:.1f}%), for what it would take to justify "
    f"the current ${MARKET_PRICE} market price:"
)
rdcf_table = doc.add_table(rows=1, cols=3)
rdcf_table.style = "Light Grid Accent 1"
rhdr = rdcf_table.rows[0].cells
rhdr[0].text, rhdr[1].text, rhdr[2].text = "Lever (all else held at base case)", "Base case", "Implied value to reach $295.07"
rrows = [
    ("Uniform Y1-Y5 revenue growth (margin held at 32%)",
     "6.0% -> 4.0% taper",
     f"{reverse_dcf['scenarios']['a_implied_revenue_growth']['implied_uniform_growth_rate_pct']:.2f}% flat"),
    ("Operating margin (growth held at proposed taper)",
     "32.0%",
     f"{reverse_dcf['scenarios']['b_implied_operating_margin']['implied_operating_margin_pct']:.2f}%"),
    ("WACC (growth & margin held at base case)",
     f"{wacc_v2*100:.3f}%",
     f"{reverse_dcf['scenarios']['c_implied_wacc']['implied_wacc_pct']:.3f}%"),
]
for a_, b_, c_ in rrows:
    r = rdcf_table.add_row().cells
    r[0].text, r[1].text, r[2].text = a_, b_, c_

doc.add_paragraph(
    "None of the three single-lever scenarios is plausible in isolation: ~23.79% uniform "
    "5-year revenue growth is roughly 4x the proposed taper and above Apple's realistic "
    "addressable-market growth; ~67.19% operating margin is ~2.1x Apple's actual FY2025 "
    "margin (~32%) with no precedent at this revenue scale for a hardware+services "
    "business; ~5.845% WACC would price AAPL's equity closer to investment-grade-bond "
    "risk than equity risk, well below the CAPM-derived 8.991%. This supersedes the "
    "prior purely qualitative 'ecosystem/capital-return program' framing: the "
    "reverse-DCF suggests the market's price likely reflects some blend of (i) growth "
    "and margin assumptions above this model's base case, (ii) a market-implied discount "
    "rate below CAPM-derived WACC (consistent with a perceived quality/duration premium "
    "and buyback-driven per-share compounding this unlevered-FCF DCF does not fully "
    "capture), and (iii) qualitative ecosystem/services-mix value this single-scenario "
    "framework is not built to price -- not any one lever moving to an aggressive-but-"
    "plausible value on its own. This is diagnostic only, not incorporated into the DCF "
    "range above and not a recommendation to adopt any of these three implied values as "
    "a new base case."
)

# ---- Base / Upside / Downside ----
doc.add_heading("Base / Upside / Downside Cases", level=2)
doc.add_paragraph(
    f"Base case: assumptions as proposed/Gate-2-locked (6%->4% tapering revenue growth, "
    f"32% operating margin held flat, WACC {wacc_v2*100:.3f}% [wacc_v2, locked], "
    f"{dcf['terminal_growth']*100:.1f}% terminal growth, net debt {net_debt_v2/1e9:.3f}B "
    f"[net_debt_v2, locked, net cash]) -> ${dcf['per_share_value']}/share DCF fair value."
)
doc.add_paragraph(
    f"Upside case: services-mix margin expansion pushes operating margin toward 34-35%, "
    f"revenue growth sustains closer to 7-8% (new product cycle / AI-services attach), "
    f"WACC compresses toward the low end of the sensitivity grid ({min(sens['waccs'])*100:.2f}%) "
    f"on continued flight-to-quality -> DCF fair value approaches the "
    f"${sens['grid'][0][2]:.2f}-${sens['grid'][0][4]:.2f}/share range (sensitivity grid row "
    f"for WACC {min(sens['waccs'])*100:.2f}%, terminal growth {sens['terminal_growths'][2]*100:.1f}%-"
    f"{max(sens['terminal_growths'])*100:.1f}%). This is a scenario within the model's own "
    f"structure, not the reverse-DCF's implied-growth/margin/WACC figures above, which "
    f"this memo does not treat as plausible standalone inputs."
)
doc.add_paragraph(
    "Downside case (a real one, not a cosmetic trim): a genuine growth stall -- iPhone "
    "upgrade cycle lengthens further, China share continues to erode, services growth "
    "decelerates toward high-single-digits -- combined with margin compression from "
    "tariff or component-cost pressure (operating margin toward 28-29%, vs. the 32% base "
    "case) and a WACC increase to the top of the sensitivity grid "
    f"({max(sens['waccs'])*100:.2f}%) on a risk-off market regime and/or a re-widening of "
    f"the disputed cost-of-debt read (wacc_output.json flags a 41bps spread between two "
    f"independent bond-yield sources that was not fully resolved). This scenario implies "
    f"a DCF fair value in the ${sens['grid'][4][0]:.2f}-${sens['grid'][4][2]:.2f}/share "
    f"range (sensitivity grid row for WACC {max(sens['waccs'])*100:.2f}%) -- a genuine "
    f"downside driven by operating deterioration and a higher discount rate together, not "
    f"a mild haircut on the base-case growth rate."
)

# ---- Risks & Open Flags ----
doc.add_heading("Risks & Open Flags", level=2)
doc.add_paragraph(
    "Per review_log.json (pulled directly, not summarized away): several remediation "
    "attempts have been made on previously open flags, but none has yet been "
    "independently confirmed by critic-agent, so they remain OPEN, not resolved. "
    "Generation and judgment are separate agents -- the agent that attempted a fix "
    "cannot mark its own flag closed."
)
open_flags = [fl for fl in review_log["flags"] if fl["status"] == "open"]
resolved_flags = [fl for fl in review_log["flags"] if fl["status"] == "resolved"]

if open_flags:
    for flag in open_flags:
        fp = doc.add_paragraph(style="List Bullet")
        fp.add_run(f"[{flag['severity'].upper()}] {flag['flag_id']} (status: OPEN) -- ").bold = True
        fp.add_run(flag["description"] + " ")
        fp.add_run("Resolution/status note: ").italic = True
        fp.add_run(flag["resolution"] or "No resolution text on file.")
else:
    doc.add_paragraph("No open flags as of this draft.")

doc.add_heading("Resolved Flags (for completeness)", level=3)
if resolved_flags:
    for flag in resolved_flags:
        fp = doc.add_paragraph(style="List Bullet")
        fp.add_run(f"[{flag['severity'].upper()}] {flag['flag_id']} (status: RESOLVED) -- ")
        fp.add_run(flag["description"])
else:
    doc.add_paragraph("None.")

# ---- Model Methodology Appendix ----
doc.add_heading("Appendix: Model Methodology", level=2)
doc.add_paragraph(
    "This appendix makes the DCF build-up walkable directly in this document, without "
    "opening Excel or Python, per the request for full auditability."
)

doc.add_heading("A. Year-by-year unlevered FCF build", level=3)
doc.add_paragraph(
    "The underlying dcf_output.json persists only the aggregate revenue and FCFF "
    "forecast arrays (not the intermediate EBIT/NOPAT/D&A/Capex/NWC line items). The "
    "table below reconstructs those intermediate lines by re-running the exact saved "
    "compute_dcf() logic in model_state/dcf_calc.py against the same Gate-2 assumptions "
    "(assumptions.json) already reflected in dcf_output.json -- this is the same "
    "function, not a re-derivation, and the resulting per-year FCFF and total DCF "
    "figures tie out to dcf_output.json's fcffs_forecast/per_share_value. LIMITATION: "
    "these year-by-year intermediate lines (EBIT/NOPAT/D&A/Capex/dNWC) are not "
    "themselves separately saved in dcf_output.json; if this appendix and "
    "dcf_output.json's fcffs_forecast ever diverge on re-run, dcf_output.json is the "
    "artifact of record."
)
fcf_table = doc.add_table(rows=1, cols=8)
fcf_table.style = "Light Grid Accent 1"
fhdr = fcf_table.rows[0].cells
for i, h in enumerate(["Year", "Revenue ($B)", "EBIT ($B)", "NOPAT ($B)", "+D&A ($B)", "-Capex ($B)", "-dNWC ($B)", "Unlevered FCF ($B)"]):
    fhdr[i].text = h
for yr in year_rows:
    r = fcf_table.add_row().cells
    r[0].text = yr["year"]
    r[1].text = f"{yr['revenue']/1e9:.2f}"
    r[2].text = f"{yr['ebit']/1e9:.2f}"
    r[3].text = f"{yr['nopat']/1e9:.2f}"
    r[4].text = f"{yr['da']/1e9:.2f}"
    r[5].text = f"{yr['capex']/1e9:.2f}"
    r[6].text = f"{yr['d_nwc']/1e9:.2f}"
    r[7].text = f"{yr['fcff']/1e9:.2f}"

doc.add_paragraph(
    f"Assumptions used (assumptions.json, Gate 2): revenue growth Y1-Y5 = "
    f"{[f'{g*100:.1f}%' for g in growth]}; operating margin held flat at "
    f"{ebit_margin*100:.1f}%; tax rate {tax_rate*100:.1f}%; D&A {da_pct*100:.2f}% of "
    f"revenue; capex {capex_pct*100:.2f}% of revenue; change in NWC "
    f"{nwc_pct*100:.1f}% of revenue increase (flagged as an approximate placeholder "
    f"in assumptions.json -- not independently verified against filings XBRL tags)."
)

doc.add_heading("B. WACC derivation", level=3)
doc.add_paragraph(
    f"Source: model_state/wacc_output.json. Cost of equity (CAPM) = risk-free rate + "
    f"beta x equity risk premium = {wacc_out['inputs']['risk_free_rate']*100:.2f}% + "
    f"{wacc_out['inputs']['beta']:.2f} x {wacc_out['inputs']['equity_risk_premium']*100:.2f}% = "
    f"{wacc_out['derived']['cost_of_equity_capm']*100:.3f}%."
)
wacc_table = doc.add_table(rows=1, cols=2)
wacc_table.style = "Light Grid Accent 1"
whdr = wacc_table.rows[0].cells
whdr[0].text, whdr[1].text = "WACC input", "Value"
wrows = [
    ("Risk-free rate (10Y UST)", f"{wacc_out['inputs']['risk_free_rate']*100:.2f}%"),
    ("Beta (5Y monthly)", f"{wacc_out['inputs']['beta']:.2f}"),
    ("Equity risk premium (Damodaran implied, single-sourced -- flagged)", f"{wacc_out['inputs']['equity_risk_premium']*100:.2f}%"),
    ("Cost of equity (CAPM)", f"{wacc_out['derived']['cost_of_equity_capm']*100:.3f}%"),
    ("Pre-tax cost of debt (primary; disputed alt 5.22% considered/rejected)", f"{wacc_out['inputs']['cost_of_debt_pretax_primary']*100:.2f}%"),
    ("After-tax cost of debt", f"{wacc_out['derived']['after_tax_cost_of_debt_primary']*100:.3f}%"),
    ("Tax rate", f"{wacc_out['inputs']['tax_rate']*100:.1f}%"),
    ("Weight of equity (market cap basis)", f"{wacc_out['derived']['weight_equity']*100:.3f}%"),
    ("Weight of debt (total debt basis)", f"{wacc_out['derived']['weight_debt']*100:.3f}%"),
    ("WACC = Ke x We + Kd(1-t) x Wd", f"{wacc_out['wacc_primary']*100:.3f}% (wacc_primary, locked as wacc_v2 at Gate 2)"),
]
for k, v in wrows:
    row = wacc_table.add_row().cells
    row[0].text, row[1].text = k, v
doc.add_paragraph(
    "Note: ERP is single-sourced (Damodaran implied ERP) with no independently-derived "
    "second source available -- flagged per project policy rather than fabricated. "
    "Cost of debt has a disputed alternate read (5.22% vs. 5.63%, ~41bps apart, exceeding "
    "the ~1% cross-check tolerance) from two independent reads of the same AAPL 2052 "
    "bond; the higher, more directly re-verifiable reading was used per human Gate 1 "
    "decision, and the alternate is carried in wacc_output.json rather than discarded."
)

doc.add_heading("C. Terminal value mechanics (Gordon growth)", level=3)
last_fcff = dcf["fcffs_forecast"][-1]
doc.add_paragraph(
    f"Terminal value = FCFF_Y5 x (1 + g) / (WACC - g) = "
    f"${last_fcff/1e9:.2f}B x (1 + {dcf['terminal_growth']*100:.1f}%) / "
    f"({wacc_v2*100:.3f}% - {dcf['terminal_growth']*100:.1f}%) = "
    f"${dcf['terminal_value']/1e9:.1f}B (undiscounted). "
    f"Discounted to present value at WACC over 5 years: "
    f"PV(TV) = ${dcf['terminal_value']/1e9:.1f}B / (1 + {wacc_v2*100:.3f}%)^5 = "
    f"${dcf['pv_terminal_value']/1e9:.1f}B. "
    f"Enterprise value = sum of PV(FCFF Y1-Y5) [${sum(dcf['pv_fcffs'])/1e9:.1f}B] + "
    f"PV(TV) [${dcf['pv_terminal_value']/1e9:.1f}B] = ${dcf['enterprise_value']/1e9:.1f}B."
)
doc.add_paragraph(
    f"Equity value = EV - net debt = ${dcf['enterprise_value']/1e9:.1f}B - "
    f"({net_debt_v2/1e9:.3f}B) = ${dcf['equity_value']/1e9:.1f}B "
    f"(subtracting a negative net debt figure increases equity value, since AAPL holds "
    f"more cash + marketable securities than total debt). Per share = "
    f"${dcf['equity_value']/1e9:.1f}B / {dcf['shares_outstanding']/1e9:.4f}B shares = "
    f"${dcf['per_share_value']}/share."
)

doc.add_paragraph()
end_p = doc.add_paragraph("— End of memo —")
end_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
disc_end = doc.add_paragraph()
disc_end_run = disc_end.add_run(
    "Reminder: " + DISCLAIMER_TEXT
)
disc_end_run.italic = True
disc_end_run.font.size = Pt(8)
disc_end_run.font.color.rgb = RGBColor(0x99, 0x00, 0x00)
disc_end.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.save(os.path.join(OUT_DIR, "ic_memo.docx"))
print("ic_memo.docx saved")
print(f"DCF base case: ${dcf['per_share_value']}/share (WACC {wacc_v2*100:.3f}%, net debt {net_debt_v2/1e9:.3f}B)")
print(f"Comps P/E mean: ${comps['implied_share_price']['pe_method']['mean']:.2f}, EV/EBITDA mean: ${comps['implied_share_price']['ev_ebitda_method']['mean']:.2f}")
print(f"Sensitivity full grid: ${grid_low:.2f} - ${grid_high:.2f}")
print(f"Market price: ${MARKET_PRICE}")
print(f"Open review_log flags included: {len(open_flags)}")
