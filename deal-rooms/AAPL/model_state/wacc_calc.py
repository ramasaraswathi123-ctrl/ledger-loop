"""AAPL WACC derivation — pure function of facts in source_registry.json and the locked
tax_rate assumption in assumptions.json. No inline numbers beyond what's cited below.
Run via Bash; this script is what critic-agent independently re-executes.

Resolves review_log.json flag critic_3_wacc_not_derived: the prior wacc assumption (0.09)
was an unsourced approximate CAPM guess. This script derives WACC from cited, cross-checked
facts in source_registry.json (risk-free rate, beta, ERP, cost-of-debt proxy, capital
structure weights). Output is a PROPOSED figure for Gate 2 re-lock by a human — this script
does NOT write assumptions.json.
"""

import json
import os

BASE_DIR = os.path.dirname(__file__)
DEAL_ROOM = os.path.dirname(BASE_DIR)


def load_facts():
    with open(os.path.join(DEAL_ROOM, "source_registry.json")) as f:
        data = json.load(f)
    return {f["fact_id"]: f for f in data["facts"]}


def load_assumptions():
    with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
        data = json.load(f)
    return {a["assumption_id"]: a["value"] for a in data["assumptions"]}


def compute_wacc():
    facts = load_facts()
    assumptions = load_assumptions()

    # --- Cost of equity (CAPM) inputs ---
    risk_free = facts["riskfree_rate_10y_20260702"]["value"]
    beta = facts["aapl_beta_20260702"]["value"]
    erp = facts["erp_us_implied_2026"]["value"]

    cost_of_equity = risk_free + beta * erp

    # --- Cost of debt inputs ---
    # Two independent bond-yield reads for the same AAPL 2052 issue disagreed by more than
    # the ~1% tolerance in CLAUDE.md's Data Access policy (5.63% TradingView YTW vs. 5.22%
    # cbonds-sourced YTM), so both are carried through disputed rather than averaged/picked.
    # This script uses the higher (TradingView, more directly verifiable) reading as the
    # base case and reports the disputed alternate alongside it — the human resolving Gate 2
    # should pick explicitly rather than have this script silently choose.
    cost_of_debt_pretax_primary = facts["aapl_cost_of_debt_proxy_20260702_a"]["value"]
    cost_of_debt_pretax_disputed_alt = facts["aapl_cost_of_debt_proxy_20260702_b"]["value"]
    tax_rate = assumptions["tax_rate"]
    after_tax_cost_of_debt_primary = cost_of_debt_pretax_primary * (1 - tax_rate)
    after_tax_cost_of_debt_disputed_alt = cost_of_debt_pretax_disputed_alt * (1 - tax_rate)

    # --- Capital structure weights ---
    market_cap = facts["aapl_market_cap_20260701"]["value"]
    total_debt = facts["aapl_total_debt_fy25_20260701"]["value"]
    total_capital = market_cap + total_debt
    weight_equity = market_cap / total_capital
    weight_debt = total_debt / total_capital

    def wacc_from(after_tax_cod):
        return weight_equity * cost_of_equity + weight_debt * after_tax_cod

    wacc_primary = wacc_from(after_tax_cost_of_debt_primary)
    wacc_disputed_alt = wacc_from(after_tax_cost_of_debt_disputed_alt)

    return {
        "inputs": {
            "risk_free_rate": risk_free,
            "risk_free_rate_source_fact_id": "riskfree_rate_10y_20260702",
            "beta": beta,
            "beta_convention": "5-year monthly (per Yahoo Finance explicit label; stockanalysis.com matched at 1.09 unlabeled)",
            "beta_source_fact_id": "aapl_beta_20260702",
            "equity_risk_premium": erp,
            "erp_source_fact_id": "erp_us_implied_2026",
            "erp_note": "single public source (Damodaran implied ERP); no independently-derived second source available, per instructions this is flagged rather than fabricated",
            "cost_of_debt_pretax_primary": cost_of_debt_pretax_primary,
            "cost_of_debt_pretax_primary_source_fact_id": "aapl_cost_of_debt_proxy_20260702_a",
            "cost_of_debt_pretax_disputed_alt": cost_of_debt_pretax_disputed_alt,
            "cost_of_debt_pretax_disputed_alt_source_fact_id": "aapl_cost_of_debt_proxy_20260702_b",
            "cost_of_debt_dispute_note": "Two independent reads of the same AAPL 2052 bond (3.95% coupon) disagree by ~41bps (5.63% vs 5.22%), exceeding the ~1% tolerance in CLAUDE.md Data Access policy. Both carried through; not averaged or silently picked.",
            "tax_rate": tax_rate,
            "tax_rate_source": "assumptions.json assumption_id=tax_rate (locked, Gate 2)",
            "market_cap_equity": market_cap,
            "market_cap_source_fact_id": "aapl_market_cap_20260701",
            "total_debt": total_debt,
            "total_debt_source_fact_id": "aapl_total_debt_fy25_20260701",
        },
        "derived": {
            "cost_of_equity_capm": round(cost_of_equity, 5),
            "after_tax_cost_of_debt_primary": round(after_tax_cost_of_debt_primary, 5),
            "after_tax_cost_of_debt_disputed_alt": round(after_tax_cost_of_debt_disputed_alt, 5),
            "weight_equity": round(weight_equity, 5),
            "weight_debt": round(weight_debt, 5),
            "total_capital": total_capital,
        },
        "wacc_primary": round(wacc_primary, 5),
        "wacc_disputed_alt": round(wacc_disputed_alt, 5),
        "wacc_primary_pct": round(wacc_primary * 100, 3),
        "wacc_disputed_alt_pct": round(wacc_disputed_alt * 100, 3),
        "prior_unsourced_wacc_assumption": 0.09,
        "status": "PROPOSED — not locked. Requires human Gate 2 re-lock in assumptions.json (this script does not write assumptions.json). Resolves review_log.json flag critic_3_wacc_not_derived pending human resolution of the cost-of-debt dispute and single-sourced ERP flag.",
    }


if __name__ == "__main__":
    result = compute_wacc()
    print(json.dumps(result, indent=2))
    with open(os.path.join(BASE_DIR, "wacc_output.json"), "w") as f:
        json.dump(result, f, indent=2)
