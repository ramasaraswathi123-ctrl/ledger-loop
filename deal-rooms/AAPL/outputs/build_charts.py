"""chart-viz-agent step: football-field chart + WACC x terminal-growth sensitivity
heatmap, built from model_state outputs. Saved as PNGs for memo/deck embedding.

2026-07-02 remediation pass: football_field.png now reads model_state/valuation_summary.json
(the reconciled coordinator output) directly instead of re-deriving ad hoc from raw
dcf_output.json/sensitivity_output.json/hardcoded comps values. DCF and comps are plotted as
two distinct, non-overlapping bands per valuation_summary.json's explicit choice not to blend
them. sensitivity_heatmap.png reads model_state/sensitivity_output.json directly (WACC
re-centered on 8.991%, grid range $97.61-$270.90).

2026-07-02 follow-up correction: valuation_summary.json's own "status" field (PROPOSED,
written by valuation-agent before the Gate 2 lock event) is NOT used to describe the lock
status of WACC/net debt in these chart footnotes. Lock status is instead read directly from
assumptions.json (the single source of truth for Gate 2 locks): wacc_v2 and net_debt_v2 are
both confirmed Gate-2-locked (superseded_by: null, locked_at 2026-07-02), so both chart
footnotes now say "Gate-2 locked," not "proposed."
"""

import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DEAL_ROOM = os.path.dirname(os.path.dirname(__file__))
MODEL_STATE = os.path.join(DEAL_ROOM, "model_state")
OUT_DIR = os.path.dirname(__file__)
CHARTS_DIR = os.path.join(OUT_DIR, "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

with open(os.path.join(MODEL_STATE, "valuation_summary.json")) as f:
    val = json.load(f)
with open(os.path.join(MODEL_STATE, "sensitivity_output.json")) as f:
    sens = json.load(f)
with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
    assumptions = json.load(f)


def _active(assumption_id):
    """Return the assumptions.json entry for assumption_id, only if it is the
    current active (non-superseded) record. Raises if superseded or missing --
    lock status must never be inferred from a downstream file's stale status field."""
    for a in assumptions["assumptions"]:
        if a["assumption_id"] == assumption_id:
            if a["superseded_by"] is not None:
                raise ValueError(f"{assumption_id} is superseded by {a['superseded_by']}; not the active lock")
            return a
    raise ValueError(f"No assumption found for {assumption_id}")


wacc_lock = _active("wacc_v2")
net_debt_lock = _active("net_debt_v2")
assert wacc_lock["gate"] == 2 and net_debt_lock["gate"] == 2

gate2_lock_note = (
    f"WACC ({wacc_lock['value']*100:.3f}%, {wacc_lock['assumption_id']}) and net debt "
    f"({net_debt_lock['assumption_id']}) are Gate-2 LOCKED as of {wacc_lock['locked_at'][:10]} "
    f"(assumptions.json, superseded_by: null) — not proposed."
)

# ---------------------------------------------------------------------------
# Football field — built entirely from valuation_summary.json (reconciled
# coordinator output). DCF and comps are two distinct, non-overlapping bands,
# not blended into a single point estimate, per valuation_summary.json's
# reconciliation.method_weighting note.
# ---------------------------------------------------------------------------
dcf_low = val["dcf"]["range_reported"]["low"]
dcf_high = val["dcf"]["range_reported"]["high"]
dcf_base = val["dcf"]["base_case_per_share"]

comps_pe = val["comps"]["pe_method"]["implied_share_price_mean"]
comps_ev_ebitda = val["comps"]["ev_ebitda_method"]["implied_share_price_mean"]

market_price = val["current_market_price"]
market_price_fact_id = val["current_market_price_source_fact_id"]

fig, ax = plt.subplots(figsize=(11, 4))

rows = [
    {
        "label": f"DCF range\n(WACC {val['dcf']['base_case_inputs']['wacc']*100:.1f}% ±1pp,\ng={val['dcf']['base_case_inputs']['terminal_growth']*100:.1f}% held)",
        "lo": dcf_low, "hi": dcf_high, "marker": dcf_base,
        "color": "#4472C4", "marker_label": f"base ${dcf_base:.2f}",
    },
    {
        "label": "Comps — P/E\n(MSFT, GOOGL)",
        "lo": comps_pe, "hi": comps_pe, "marker": None,
        "color": "#70AD47", "marker_label": None,
    },
    {
        "label": "Comps — EV/EBITDA\n(MSFT, GOOGL)",
        "lo": comps_ev_ebitda, "hi": comps_ev_ebitda, "marker": None,
        "color": "#548235", "marker_label": None,
    },
    {
        "label": f"Current market price\n({market_price_fact_id})",
        "lo": market_price, "hi": market_price, "marker": None,
        "color": "#ED7D31", "marker_label": None,
    },
]

for i, row in enumerate(rows):
    lo, hi = row["lo"], row["hi"]
    if lo == hi:
        ax.plot(lo, i, marker="D", markersize=10, color=row["color"])
        ax.text(hi + 4, i, f"${lo:,.2f}", va="center", fontsize=9)
    else:
        ax.plot([lo, hi], [i, i], linewidth=10, solid_capstyle="butt", color=row["color"])
        ax.text(hi + 4, i, f"${lo:,.2f} - ${hi:,.2f}", va="center", fontsize=9)
        if row["marker"] is not None:
            ax.plot(row["marker"], i, marker="|", markersize=22, markeredgewidth=2, color="black")
            ax.text(row["marker"], i + 0.28, row["marker_label"], ha="center", fontsize=8)

ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r["label"] for r in rows])
ax.set_ylim(-0.7, len(rows) - 0.3)
ax.set_xlabel("Implied share value ($)")
ax.set_title(f"AAPL — Valuation Football Field (as of {val['as_of']})")
ax.set_xlim(0, max(market_price, dcf_high, comps_ev_ebitda) * 1.3)
ax.axvline(market_price, color="#ED7D31", linestyle="--", linewidth=0.8, alpha=0.5, zorder=0)
ax.text(
    0.01, 0.06,
    "DCF and comps reported as separate, non-blended bands — methods disagree by "
    "~$14/share and are not averaged (see valuation_summary.json reconciliation).",
    transform=ax.transAxes, fontsize=7, style="italic", color="#555555",
)
ax.text(
    0.01, 0.01,
    gate2_lock_note,
    transform=ax.transAxes, fontsize=7, style="italic", color="#1a6b1a",
)
plt.tight_layout()
plt.savefig(os.path.join(CHARTS_DIR, "football_field.png"), dpi=120)
plt.close()

# ---------------------------------------------------------------------------
# Sensitivity heatmap — built directly from current sensitivity_output.json
# (WACC re-centered on 8.991%, grid $97.61-$270.90).
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.5, 4.5))
grid = np.array(sens["grid"])
im = ax.imshow(grid, cmap="RdYlGn", aspect="auto")
ax.set_xticks(range(len(sens["terminal_growths"])))
ax.set_xticklabels([f"{g*100:.1f}%" for g in sens["terminal_growths"]])
ax.set_yticks(range(len(sens["waccs"])))
ax.set_yticklabels([f"{w*100:.2f}%" for w in sens["waccs"]])
ax.set_xlabel("Terminal growth rate")
ax.set_ylabel("WACC")
ax.set_title(
    f"AAPL DCF Sensitivity: per-share value ($)\nCenter: WACC {sens['wacc_center']*100:.3f}% (Gate-2 locked)"
)
for i in range(grid.shape[0]):
    for j in range(grid.shape[1]):
        is_center = (
            abs(sens["waccs"][i] - sens["wacc_center"]) < 1e-9
            and abs(sens["terminal_growths"][j] - 0.03) < 1e-9
        )
        ax.text(
            j, i, f"{grid[i, j]:.2f}",
            ha="center", va="center", fontsize=8,
            fontweight="bold" if is_center else "normal",
        )
        if is_center:
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor="black", linewidth=2))
plt.colorbar(im, ax=ax, label="$/share")
fig.text(0.02, 0.01, gate2_lock_note, fontsize=6, style="italic", color="#1a6b1a", wrap=True)
plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(os.path.join(CHARTS_DIR, "sensitivity_heatmap.png"), dpi=120)
plt.close()

print("Charts saved:", os.listdir(CHARTS_DIR))
print(f"Football field — DCF range: ${dcf_low}-${dcf_high} (base ${dcf_base}), "
      f"Comps P/E: ${comps_pe}, Comps EV/EBITDA: ${comps_ev_ebitda}, "
      f"Market price: ${market_price}")
print(f"Sensitivity grid — WACC center {sens['wacc_center']*100:.3f}%, "
      f"range ${grid.min()}-${grid.max()}")
print(f"Gate-2 lock note applied to both charts: {gate2_lock_note}")
