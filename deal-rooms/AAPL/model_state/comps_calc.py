"""
comps_calc.py -- AAPL implied value under the remediated peer set's trading multiples.

Inputs are read from source_registry.json (facts, not free-text literals) and from
comps_screen.py's output (comps_screen.json), per the code-exec-math and comps-screen
skills. Final peer set (post-screen): MSFT, GOOGL. META and AMZN were screened out with
documented rationale in comps_screen.py/comps_screen.json and are NOT included here.

Run: python comps_calc.py
Output: comps_output.json (adjacent) + comps.xlsx (via companion xlsx build step).
"""

import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DEAL_ROOM = os.path.dirname(HERE)


def load_registry():
    with open(os.path.join(DEAL_ROOM, "source_registry.json")) as f:
        return {fact["fact_id"]: fact for fact in json.load(f)["facts"]}


def load_screen():
    with open(os.path.join(HERE, "comps_screen.json")) as f:
        return json.load(f)


def main():
    registry = load_registry()
    screen = load_screen()

    final_peer_set = screen["final_peer_set"]
    assert final_peer_set == ["MSFT", "GOOGL"], (
        f"Expected final peer set [MSFT, GOOGL] from comps_screen.py; got {final_peer_set}. "
        "Re-run comps_screen.py if the screen changed, do not hand-edit this list."
    )

    # AAPL valuation-grade inputs (registry facts, not screening-only proxies)
    aapl_diluted_eps = registry["aapl_diluted_eps_fy25"]["value"]  # 7.46
    aapl_share_price = registry["aapl_share_price_20260701"]["value"]  # 295.07
    aapl_operating_income = registry["aapl_operating_income_fy25"]["value"]
    aapl_da = registry["aapl_da_fy25"]["value"]
    aapl_ebitda = aapl_operating_income + aapl_da
    aapl_diluted_shares = registry["aapl_diluted_shares_fy25"]["value"]
    aapl_cash = registry["aapl_cash_fy25"]["value"]
    aapl_marketable_sec_current = registry["aapl_marketable_sec_current_fy25"]["value"]
    aapl_marketable_sec_noncurrent = registry["aapl_marketable_sec_noncurrent_fy25"]["value"]
    aapl_total_debt = registry["aapl_total_debt_fy25_20260701"]["value"]

    # Net debt using cash + both marketable-securities buckets (addresses critic flag
    # critic_4_net_debt_approximation from review_log.json for this comps net-debt
    # bridge specifically; DCF's own net-debt treatment is out of scope for this task).
    aapl_net_debt_full = aapl_total_debt - (
        aapl_cash + aapl_marketable_sec_current + aapl_marketable_sec_noncurrent
    )

    peers = {}
    for ticker in final_peer_set:
        pe = registry[f"comps_{ticker}_pe_20260702"]["value"]
        ev_ebitda = registry[f"comps_{ticker}_ev_ebitda_20260702"]["value"]
        peers[ticker] = {"pe": pe, "ev_ebitda": ev_ebitda}

    pe_values = [peers[t]["pe"] for t in final_peer_set]
    ev_ebitda_values = [peers[t]["ev_ebitda"] for t in final_peer_set]

    pe_mean = statistics.mean(pe_values)
    pe_median = statistics.median(pe_values)
    ev_ebitda_mean = statistics.mean(ev_ebitda_values)
    ev_ebitda_median = statistics.median(ev_ebitda_values)

    # --- P/E method: implied share price = peer P/E * AAPL diluted EPS ---
    pe_implied = {}
    for t in final_peer_set:
        pe_implied[t] = round(peers[t]["pe"] * aapl_diluted_eps, 2)
    pe_implied["mean"] = round(pe_mean * aapl_diluted_eps, 2)
    pe_implied["median"] = round(pe_median * aapl_diluted_eps, 2)

    # --- EV/EBITDA method: implied EV = peer EV/EBITDA * AAPL EBITDA;
    #     implied equity value = EV - net debt; implied share price = equity / diluted shares ---
    ev_ebitda_implied_share = {}
    for t in final_peer_set:
        implied_ev = peers[t]["ev_ebitda"] * aapl_ebitda
        implied_equity = implied_ev - aapl_net_debt_full
        ev_ebitda_implied_share[t] = round(implied_equity / aapl_diluted_shares, 2)
    implied_ev_mean = ev_ebitda_mean * aapl_ebitda
    implied_equity_mean = implied_ev_mean - aapl_net_debt_full
    ev_ebitda_implied_share["mean"] = round(implied_equity_mean / aapl_diluted_shares, 2)

    implied_ev_median = ev_ebitda_median * aapl_ebitda
    implied_equity_median = implied_ev_median - aapl_net_debt_full
    ev_ebitda_implied_share["median"] = round(implied_equity_median / aapl_diluted_shares, 2)

    result = {
        "final_peer_set": final_peer_set,
        "excluded_from_default_pass_but_considered": ["META", "AMZN"],
        "aapl_inputs": {
            "diluted_eps_fy25": aapl_diluted_eps,
            "ebitda_fy25": aapl_ebitda,
            "diluted_shares_fy25": aapl_diluted_shares,
            "net_debt_full_incl_marketable_securities": aapl_net_debt_full,
            "current_share_price_20260701": aapl_share_price,
        },
        "peer_multiples": peers,
        "peer_multiple_summary": {
            "pe_mean": round(pe_mean, 2),
            "pe_median": round(pe_median, 2),
            "ev_ebitda_mean": round(ev_ebitda_mean, 2),
            "ev_ebitda_median": round(ev_ebitda_median, 2),
        },
        "implied_share_price": {
            "pe_method": pe_implied,
            "ev_ebitda_method": ev_ebitda_implied_share,
        },
        "comparison_to_prior_shortcut": {
            "prior_shortcut_peer_set": ["MSFT", "GOOGL"],
            "prior_shortcut_implied_share_price": 184.56,
            "prior_shortcut_method": "trailing P/E only, same 2 peers, no documented screen",
            "note": (
                "Final peer set (MSFT, GOOGL) is unchanged in composition from the prior "
                "shortcut -- both names independently clear the documented default screen on "
                "SIC/sector, size, growth, and margin bands. What changes here is that the "
                "selection is now criteria-first and falsifiable (a candidate universe of 8 "
                "names was screened, not just these 2 assumed), a second multiple (EV/EBITDA) "
                "is added, and every multiple is now a registry fact with a citation route, "
                "rather than an unsourced number embedded directly in the workbook."
            ),
        },
    }

    out_path = os.path.join(HERE, "comps_output.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))
    print(f"\nWrote: {out_path}")


if __name__ == "__main__":
    main()
