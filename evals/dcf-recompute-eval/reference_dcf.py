"""Reference DCF implementation used by run_eval.py to validate the fixture's
expected.json, and available for dcf-subagent to structure its own dcf_calc.py after.
This is the same shape dcf-subagent's saved script should take: pure function of
assumptions.json, no hidden inputs."""

import json


def compute_dcf(assumptions: dict) -> dict:
    revenue_base = assumptions["revenue_base"]
    growth = assumptions["revenue_growth"]
    ebit_margin = assumptions["ebit_margin"]
    tax_rate = assumptions["tax_rate"]
    da_pct = assumptions["da_pct_revenue"]
    capex_pct = assumptions["capex_pct_revenue"]
    nwc_pct = assumptions["nwc_pct_of_revenue_increase"]
    wacc = assumptions["wacc"]
    terminal_growth = assumptions["terminal_growth"]
    net_debt = assumptions["net_debt"]
    shares = assumptions["shares_outstanding"]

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
        "enterprise_value": round(enterprise_value, 4),
        "equity_value": round(equity_value, 4),
        "per_share_value": round(per_share_value, 4),
    }


if __name__ == "__main__":
    with open("fixtures/assumptions.json") as f:
        assumptions = json.load(f)
    print(json.dumps(compute_dcf(assumptions), indent=2))
