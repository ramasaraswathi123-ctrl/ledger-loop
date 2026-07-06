"""AAPL DCF — pure function of assumptions.json (Gate 2 operating assumptions) +
model_state/wacc_output.json (Gate 1-confirmed, derived WACC — consumed, not
recomputed here) + FY2025 verified actuals from source_registry.json.

Remediation pass (2026-07-02) closing two critic-agent flags from review_log.json:
  - critic_3_wacc_not_derived: WACC now sourced from wacc_output.json's derived
    CAPM/WACC build (0.08991), not the prior unsourced 0.09 placeholder in
    assumptions.json. assumptions.json is NOT overwritten here (WACC is Gate 2,
    human-locked only) — this script's WACC input is a PROPOSED override applied
    at compute time, clearly separated from the locked assumption file.
  - critic_4_net_debt_approximation: net debt corrected to net total debt against
    cash AND BOTH marketable-securities lines (current + noncurrent), per
    source_registry.json verified facts. This produces a negative net debt (net
    cash position) for AAPL, which is correct and is not clamped/floored to zero.

All other Gate-2 assumptions (revenue growth taper, 32% operating margin, 16% tax,
D&A/capex/NWC %s, 3% terminal growth) are read unchanged from assumptions.json.

No inline numeric math beyond what's cited below. Run via Bash; this script is
what critic-agent independently re-executes.
"""

import json
import os

BASE_DIR = os.path.dirname(__file__)
DEAL_ROOM = os.path.dirname(BASE_DIR)


def load_assumptions():
    with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
        data = json.load(f)
    return {a["assumption_id"]: a["value"] for a in data["assumptions"]}


def load_wacc():
    """Consume the already-derived WACC build; do not recompute CAPM/WACC here."""
    with open(os.path.join(BASE_DIR, "wacc_output.json")) as f:
        return json.load(f)


def compute_net_debt():
    """Net debt = total debt - cash - marketable securities (current + noncurrent).
    source_registry.json fact_ids: aapl_total_debt_fy25_20260701 ($90.678B),
    aapl_cash_fy25 ($35.934B), aapl_marketable_sec_current_fy25 ($18.763B),
    aapl_marketable_sec_noncurrent_fy25 ($77.723B). Resolves critic_4: Apple is in
    a net cash position once marketable securities are counted; this is a genuine
    negative net debt and is not floored to zero."""
    total_debt = 90678e6
    cash = 35934e6
    marketable_sec_current = 18763e6
    marketable_sec_noncurrent = 77723e6
    net_debt = total_debt - cash - marketable_sec_current - marketable_sec_noncurrent
    return net_debt


def compute_dcf(wacc_override=None, net_debt_override=None, terminal_growth_override=None):
    """Core DCF math. Optional overrides let sensitivity_calc.py and
    reverse_dcf_calc.py reuse this exact function rather than re-deriving the math."""
    a = load_assumptions()
    wacc_data = load_wacc()

    # FY2025 verified actuals (source_registry.json fact_ids: aapl_revenue_fy25,
    # aapl_diluted_shares_fy25)
    revenue_base = 416161e6
    shares = 15004697000

    growth = a["revenue_growth_y1_5"]
    ebit_margin = a["operating_margin"]
    tax_rate = a["tax_rate"]
    da_pct = a["da_pct_revenue"]
    capex_pct = a["capex_pct_revenue"]
    nwc_pct = a["nwc_pct_of_revenue_increase"]

    wacc = wacc_override if wacc_override is not None else wacc_data["wacc_primary"]
    terminal_growth = (
        terminal_growth_override if terminal_growth_override is not None else a["terminal_growth"]
    )
    net_debt = net_debt_override if net_debt_override is not None else compute_net_debt()

    revenues = []
    rev = revenue_base
    for g in growth:
        rev = rev * (1 + g)
        revenues.append(rev)

    fcffs = []
    prev_rev = revenue_base
    for rev in revenues:
        ebit = rev * ebit_margin
        nopat = ebit * (1 - tax_rate)
        da = rev * da_pct
        capex = rev * capex_pct
        d_nwc = (rev - prev_rev) * nwc_pct
        fcffs.append(nopat + da - capex - d_nwc)
        prev_rev = rev

    pv_fcffs = [f / ((1 + wacc) ** (i + 1)) for i, f in enumerate(fcffs)]
    tv = fcffs[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_tv = tv / ((1 + wacc) ** len(fcffs))
    enterprise_value = sum(pv_fcffs) + pv_tv
    equity_value = enterprise_value - net_debt
    per_share_value = equity_value / shares

    return {
        "revenue_base": revenue_base,
        "revenues_forecast": [round(r, 0) for r in revenues],
        "fcffs_forecast": [round(f, 0) for f in fcffs],
        "pv_fcffs": [round(p, 0) for p in pv_fcffs],
        "terminal_value": round(tv, 0),
        "pv_terminal_value": round(pv_tv, 0),
        "enterprise_value": round(enterprise_value, 0),
        "net_debt": round(net_debt, 0),
        "equity_value": round(equity_value, 0),
        "shares_outstanding": shares,
        "per_share_value": round(per_share_value, 2),
        "wacc": wacc,
        "terminal_growth": terminal_growth,
    }


if __name__ == "__main__":
    result = compute_dcf()
    result["wacc_source"] = "model_state/wacc_output.json (wacc_primary, Gate-1-confirmed CAPM derivation)"
    result["net_debt_source"] = (
        "computed in this script from source_registry.json verified facts: "
        "aapl_total_debt_fy25_20260701 - aapl_cash_fy25 - aapl_marketable_sec_current_fy25 "
        "- aapl_marketable_sec_noncurrent_fy25"
    )
    result["net_debt_note"] = (
        "Negative net debt = net cash position. Not clamped to zero; Apple genuinely holds "
        "more liquid assets (cash + marketable securities) than total debt."
    )
    result["assumptions_json_status"] = (
        "assumptions.json NOT modified by this script. wacc and net_debt remain "
        "0.09 / $54.744B as previously PROPOSED there pending Gate 2 re-lock by a human. "
        "This dcf_output.json reflects a PROPOSED new base case using the corrected inputs; "
        "it does not itself constitute a lock."
    )
    result["prior_per_share_value"] = 134.42
    result["review_log_flags_addressed"] = [
        "critic_3_wacc_not_derived",
        "critic_4_net_debt_approximation",
    ]
    print(json.dumps(result, indent=2))
    with open(os.path.join(BASE_DIR, "dcf_output.json"), "w") as f:
        json.dump(result, f, indent=2)
