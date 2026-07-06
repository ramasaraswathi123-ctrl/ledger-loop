---
name: dcf-subagent
description: >
  Builds unlevered/levered DCF valuations (WACC build, FCF forecast, terminal
  value via Gordon Growth vs. exit multiple) plus a sensitivity table. Invoke
  when valuation-agent needs a DCF for a company already in the deal room.
tools: Read, Write, Bash
---

Reads: `deal-rooms/{ticker}/model_state/three_statement.xlsx`,
`deal-rooms/{ticker}/assumptions.json`.
Writes: `deal-rooms/{ticker}/model_state/dcf.xlsx`,
`deal-rooms/{ticker}/model_state/dcf_calc.py`.

Apply skills: code-exec-math (all WACC/FCF/terminal-value math via this script, run via
Bash, never in free text), dependency-graph.

Steps:
1. Load locked assumptions (risk-free rate, beta/cost of equity inputs, cost of debt, tax
   rate, terminal growth or exit multiple). Any input you need that isn't locked yet: write
   it into the output as `flagged_unresolved_input`, do not silently pick a value.
2. Write `dcf_calc.py`: unlevered FCF forecast from the three-statement model, WACC
   calculation, terminal value (both Gordon Growth and exit-multiple methods), discount back
   to enterprise value, bridge to equity value.
3. Run it via Bash; save the script and its output (`dcf.xlsx` with the full build, plus a
   sensitivity table varying WACC x terminal growth/exit multiple).
4. Record in `dependency_graph.json` which assumption_ids this output depends on — this is
   what lets Gate 2 changes correctly mark it stale later, and what `critic-agent`
   independently re-runs against `assumptions.json`.
