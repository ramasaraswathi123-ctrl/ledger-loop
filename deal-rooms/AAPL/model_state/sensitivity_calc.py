"""Sensitivity table: per-share value across a WACC x terminal-growth grid.
Reuses dcf_calc.compute_dcf's math directly (imported, not re-derived) so this
grid can never silently drift from the core DCF logic.

Remediation pass (2026-07-02): grid re-centered on the now-derived WACC
(8.991%, from wacc_output.json, resolves critic_3_wacc_not_derived) and uses the
corrected net-debt figure (net cash position, resolves critic_4_net_debt_approximation)
via dcf_calc.compute_net_debt(). WACC axis widened slightly to keep the derived
8.991% centered rather than off-grid.
"""

import json
import os
import sys

BASE_DIR = os.path.dirname(__file__)
DEAL_ROOM = os.path.dirname(BASE_DIR)
sys.path.insert(0, BASE_DIR)

from dcf_calc import compute_dcf, load_wacc  # noqa: E402


def dcf_per_share(wacc, terminal_growth):
    result = compute_dcf(wacc_override=wacc, terminal_growth_override=terminal_growth)
    return result["per_share_value"]


if __name__ == "__main__":
    wacc_center = load_wacc()["wacc_primary"]  # 0.08991
    # Grid steps of 100bps around the derived WACC center, plus terminal growth 2.0%-4.0%.
    waccs = [round(wacc_center + d, 5) for d in (-0.02, -0.01, 0.0, 0.01, 0.02)]
    tgs = [0.02, 0.025, 0.03, 0.035, 0.04]
    table = {
        "wacc_center": wacc_center,
        "wacc_center_source": "model_state/wacc_output.json wacc_primary (Gate-1-confirmed CAPM derivation)",
        "waccs": waccs,
        "terminal_growths": tgs,
        "grid": [],
    }
    for w in waccs:
        row = []
        for tg in tgs:
            row.append(dcf_per_share(w, tg))
        table["grid"].append(row)
    with open(os.path.join(BASE_DIR, "sensitivity_output.json"), "w") as f:
        json.dump(table, f, indent=2)
    print(json.dumps(table, indent=2))
