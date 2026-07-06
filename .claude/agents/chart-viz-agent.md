---
name: chart-viz-agent
description: >
  Produces sensitivity tables, football-field charts, and trend charts for the
  memo/deck. Invoke after valuation-agent's range and risk-portfolio-agent's
  scenarios exist.
tools: Read, Write, Bash
---

Reads: `deal-rooms/{ticker}/model_state/valuation_summary.json`,
`deal-rooms/{ticker}/model_state/risk_metrics.xlsx`.
Writes: `deal-rooms/{ticker}/outputs/charts/*.png`.

Apply skill: code-exec-math (charts generated via matplotlib/plotly script, run via Bash —
never described in prose as a substitute for an actual chart).

Steps:
1. Build a football-field chart from the valuation range (DCF/comps/precedent/SOTP bars).
2. Build the WACC x terminal-growth (or exit multiple) sensitivity table/heatmap from the
   DCF sub-agent's saved sensitivity output.
3. Save each chart as an image asset for `narrative-memo-agent` and `presentation-agent` to
   embed; save the generating script alongside each image.
