"""Reference implementation of the criteria-first default screen from the comps-screen
skill. comps-subagent's comps_screen.py should follow this same shape: same SIC code,
revenue within 0.3x-3x of target, growth and margin within a fixed absolute band of the
target — pure function of the peer universe + target profile, no qualitative judgment."""

import json


def default_screen(target: dict, universe: list, band: float = 0.05,
                    size_lo: float = 0.3, size_hi: float = 3.0) -> dict:
    lo_rev, hi_rev = target["revenue"] * size_lo, target["revenue"] * size_hi
    growth_lo, growth_hi = target["revenue_growth"] - band, target["revenue_growth"] + band
    margin_lo, margin_hi = target["ebit_margin"] - band, target["ebit_margin"] + band

    passed, excluded = [], {}
    for peer in universe:
        reasons = []
        if peer["sic_code"] != target["sic_code"]:
            reasons.append("sic_code mismatch")
        if not (lo_rev <= peer["revenue"] <= hi_rev):
            reasons.append(f"revenue {peer['revenue']} outside [{lo_rev},{hi_rev}] band")
        if not (growth_lo <= peer["revenue_growth"] <= growth_hi):
            reasons.append(f"growth {peer['revenue_growth']} outside +/-{band} band")
        if not (margin_lo <= peer["ebit_margin"] <= margin_hi):
            reasons.append(f"margin {peer['ebit_margin']} outside +/-{band} band")

        if reasons:
            excluded[peer["ticker"]] = "; ".join(reasons)
        else:
            passed.append(peer["ticker"])

    return {
        "criteria": {
            "sic_code": target["sic_code"],
            "revenue_range": [lo_rev, hi_rev],
            "growth_range": [round(growth_lo, 4), round(growth_hi, 4)],
            "margin_range": [round(margin_lo, 4), round(margin_hi, 4)],
        },
        "default_set": passed,
        "excluded": excluded,
    }


if __name__ == "__main__":
    with open("fixtures/peer_universe.json") as f:
        data = json.load(f)
    print(json.dumps(default_screen(data["target"], data["universe"]), indent=2))
