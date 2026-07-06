"""Reverse (implied-assumption) DCF — quantifies the AAPL bull case instead of
leaving "ecosystem / capital-return program" as a qualitative hand-wave.

AAPL trades at $295.07/share (source_registry.json fact_id aapl_share_price_20260701,
39.6x trailing P/E) versus the base-case DCF of $141.06/share (model_state/dcf_output.json,
using the now-derived WACC and corrected net-debt figures from this remediation pass).

Holding WACC / net debt / terminal growth at the same Gate-1/Gate-2-consistent values used
in dcf_calc.py, this script numerically solves (via scipy.optimize.brentq root-finding — no
free-text/hand math) for the single lever, in isolation, that would justify $295.07/share:

  (a) revenue growth rate (uniform Y1-Y5, flat operating margin held at 32%)
  (b) operating margin (flat across Y1-Y5, revenue growth held at the proposed 6%->4% taper)
  (c) WACC (growth and margin held at proposed Gate-2 values)

This is diagnostic/what-if output only. It does NOT propose a new locked assumption and does
NOT modify assumptions.json — it exists to make explicit, and falsifiable, what the market's
premium multiple implicitly assumes, so the bull case can be argued (or rejected) on numbers
rather than narrative.
"""

import json
import os
import sys

from scipy.optimize import brentq

BASE_DIR = os.path.dirname(__file__)
DEAL_ROOM = os.path.dirname(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dcf_calc import load_assumptions, load_wacc, compute_net_debt  # noqa: E402

TARGET_PRICE = 295.07  # source_registry.json fact_id aapl_share_price_20260701
REVENUE_BASE = 416161e6  # source_registry.json fact_id aapl_revenue_fy25
SHARES = 15004697000  # source_registry.json fact_id aapl_diluted_shares_fy25


def dcf_per_share(revenue_growth_path, ebit_margin, wacc, terminal_growth, net_debt,
                   tax_rate, da_pct, capex_pct, nwc_pct):
    """Same DCF mechanics as dcf_calc.compute_dcf, parameterized for root-finding."""
    revenues = []
    rev = REVENUE_BASE
    for g in revenue_growth_path:
        rev = rev * (1 + g)
        revenues.append(rev)

    fcffs = []
    prev_rev = REVENUE_BASE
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
    ev = sum(pv_fcffs) + pv_tv
    equity = ev - net_debt
    return equity / SHARES


def solve_implied_growth(base_kwargs, target=TARGET_PRICE, lo=-0.05, hi=0.60):
    """(a) Solve for a single uniform Y1-Y5 revenue growth rate, margin held at 32%."""
    def f(g):
        return dcf_per_share([g] * 5, **base_kwargs) - target
    return brentq(f, lo, hi, xtol=1e-8)


def solve_implied_margin(base_kwargs, growth_path, target=TARGET_PRICE, lo=0.01, hi=0.95):
    """(b) Solve for a flat operating margin, revenue growth held at proposed taper."""
    def f(m):
        kwargs = dict(base_kwargs)
        kwargs["ebit_margin"] = m
        return dcf_per_share(growth_path, **kwargs) - target
    return brentq(f, lo, hi, xtol=1e-8)


def solve_implied_wacc(base_kwargs, growth_path, target=TARGET_PRICE, lo=0.0301, hi=0.0895):
    """(c) Solve for WACC, growth/margin held at proposed Gate-2 values.
    Upper bound kept just below terminal_growth+wacc validity isn't the constraint here;
    lo is kept strictly above terminal_growth (0.03) so (wacc - terminal_growth) > 0."""
    def f(w):
        kwargs = dict(base_kwargs)
        kwargs["wacc"] = w
        return dcf_per_share(growth_path, **kwargs) - target
    return brentq(f, lo, hi, xtol=1e-10)


def main():
    a = load_assumptions()
    wacc_data = load_wacc()

    wacc = wacc_data["wacc_primary"]  # 0.08991, Gate-1-confirmed derived WACC
    terminal_growth = a["terminal_growth"]  # 0.03, proposed Gate-2
    net_debt = compute_net_debt()  # corrected, negative (net cash)
    tax_rate = a["tax_rate"]
    da_pct = a["da_pct_revenue"]
    capex_pct = a["capex_pct_revenue"]
    nwc_pct = a["nwc_pct_of_revenue_increase"]
    proposed_growth_path = a["revenue_growth_y1_5"]
    proposed_margin = a["operating_margin"]

    common = dict(
        wacc=wacc,
        terminal_growth=terminal_growth,
        net_debt=net_debt,
        tax_rate=tax_rate,
        da_pct=da_pct,
        capex_pct=capex_pct,
        nwc_pct=nwc_pct,
    )

    # (a) implied uniform revenue growth, margin fixed at proposed 32%
    kwargs_a = dict(common)
    kwargs_a["ebit_margin"] = proposed_margin
    implied_growth = solve_implied_growth(kwargs_a)
    check_a = dcf_per_share([implied_growth] * 5, **kwargs_a)

    # (b) implied flat operating margin, growth fixed at proposed 6%->4% taper
    kwargs_b = dict(common)
    implied_margin = solve_implied_margin(kwargs_b, proposed_growth_path)
    check_b = dcf_per_share(proposed_growth_path, ebit_margin=implied_margin, **{
        k: v for k, v in kwargs_b.items()
    })

    # (c) implied WACC, growth/margin fixed at proposed values
    kwargs_c = dict(common)
    kwargs_c["ebit_margin"] = proposed_margin
    del kwargs_c["wacc"]
    implied_wacc = solve_implied_wacc(kwargs_c, proposed_growth_path)
    check_c = dcf_per_share(proposed_growth_path, wacc=implied_wacc, **kwargs_c)

    result = {
        "purpose": (
            "Diagnostic reverse-DCF quantifying what the market's $295.07/share price "
            "implies, given the same Gate-1/Gate-2-consistent WACC, net debt, and terminal "
            "growth used in the locked-pending-approval base case. This is what-if output, "
            "NOT a new locked assumption; assumptions.json is not modified."
        ),
        "target_price": TARGET_PRICE,
        "target_price_source_fact_id": "aapl_share_price_20260701",
        "held_constant": {
            "wacc": wacc,
            "wacc_source": "model_state/wacc_output.json wacc_primary",
            "terminal_growth": terminal_growth,
            "net_debt": round(net_debt, 0),
            "net_debt_note": "net cash position (corrected per critic_4_net_debt_approximation remediation)",
            "tax_rate": tax_rate,
            "da_pct_revenue": da_pct,
            "capex_pct_revenue": capex_pct,
            "nwc_pct_of_revenue_increase": nwc_pct,
        },
        "base_case_per_share_reference": 141.06,
        "scenarios": {
            "a_implied_revenue_growth": {
                "description": "Uniform Y1-Y5 revenue growth rate (flat 32% operating margin held fixed) solving DCF per-share == $295.07.",
                "held_fixed": {"operating_margin": proposed_margin},
                "proposed_base_case_growth_y1_5": proposed_growth_path,
                "implied_uniform_growth_rate": round(implied_growth, 5),
                "implied_uniform_growth_rate_pct": round(implied_growth * 100, 2),
                "check_per_share_value": round(check_a, 2),
                "method": "scipy.optimize.brentq root-find on dcf_per_share(g) - target = 0",
            },
            "b_implied_operating_margin": {
                "description": "Flat operating margin (revenue growth held at proposed 6%->4% taper) solving DCF per-share == $295.07.",
                "held_fixed": {"revenue_growth_y1_5": proposed_growth_path},
                "proposed_base_case_margin": proposed_margin,
                "implied_operating_margin": round(implied_margin, 5),
                "implied_operating_margin_pct": round(implied_margin * 100, 2),
                "check_per_share_value": round(check_b, 2),
                "method": "scipy.optimize.brentq root-find on dcf_per_share(m) - target = 0",
                "note": "Apple's FY2025 actual operating margin is ~31.97%; a 67.19% margin has no precedent for a hardware+services business at Apple's scale -- see interpretation.",
            },
            "c_implied_wacc": {
                "description": "WACC (revenue growth + operating margin held at proposed Gate-2 values) solving DCF per-share == $295.07.",
                "held_fixed": {
                    "revenue_growth_y1_5": proposed_growth_path,
                    "operating_margin": proposed_margin,
                },
                "wacc_source_reference": wacc,
                "implied_wacc": round(implied_wacc, 5),
                "implied_wacc_pct": round(implied_wacc * 100, 3),
                "check_per_share_value": round(check_c, 2),
                "method": "scipy.optimize.brentq root-find on dcf_per_share(w) - target = 0",
            },
        },
        "interpretation": (
            "None of the three single-lever scenarios is individually plausible in isolation: "
            "(a) ~{a}% uniform 5-yr revenue growth is roughly {a_mult}x the proposed 6%->4% taper and "
            "well above Apple's realistic addressable-market growth; (b) the margin solve converges "
            "but to ~67% operating margin, roughly 2.1x Apple's actual FY2025 margin (~32%) with no "
            "precedent at this revenue scale; (c) ~{c}% WACC "
            "would require a cost of capital far below the risk-free-rate-consistent derived 8.991%, "
            "i.e. the market is pricing AAPL closer to investment-grade-bond risk than equity risk. "
            "Read together, this suggests the market's $295.07 is not explained by any single lever "
            "moving to an aggressive-but-plausible value — it likely reflects some blend of (i) growth "
            "and margin assumptions above this model's base case, (ii) a market-implied discount rate "
            "below CAPM-derived WACC (consistent with AAPL's perceived quality/duration premium and "
            "buyback-driven per-share compounding not fully captured by a pure unlevered-FCF DCF), and "
            "(iii) qualitative ecosystem/services-mix and capital-return value that this single-scenario "
            "DCF framework is not built to price. This is presented as a diagnostic, not a recommendation "
            "to adopt any of these three implied values as a new base case."
        ),
    }

    # fill interpretation template safely after computing readable numbers
    result["interpretation"] = result["interpretation"].format(
        a=round(implied_growth * 100, 1),
        a_mult=round(implied_growth / 0.06, 1) if implied_growth else "n/a",
        c=round(implied_wacc * 100, 2),
    )

    print(json.dumps(result, indent=2))
    with open(os.path.join(BASE_DIR, "reverse_dcf_output.json"), "w") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
