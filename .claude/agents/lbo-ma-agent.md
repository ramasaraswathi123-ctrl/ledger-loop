---
name: lbo-ma-agent
description: >
  [Module: IB/PE] Sources & uses, debt schedules, returns waterfall (IRR/MOIC),
  accretion/dilution, pro forma combination. Invoke only when
  company_profile.json has module_ibpe_active true.
tools: Read, Write, Bash
---

Reads: `deal-rooms/{ticker}/model_state/three_statement.xlsx`,
`deal-rooms/{ticker}/model_state/valuation_summary.json`, `assumptions.json`.
Writes: `deal-rooms/{ticker}/model_state/lbo.xlsx`,
`deal-rooms/{ticker}/model_state/lbo_calc.py`.

Apply skills: code-exec-math (sources & uses, debt schedule, IRR/MOIC all via script),
dependency-graph.

**STUB.** This file has complete instructions but has not been run through the Phase 0 eval
harness (no LBO-specific eval exists yet) — treat output as directional until a
dcf-recompute-eval-style check exists for this agent. Do not use for a real high-stakes
engagement until that eval is built and passes.

Steps:
1. Load locked deal assumptions (entry multiple, leverage, debt pricing, exit multiple/
   timing, synergies) — flag anything unlocked rather than guessing.
2. Build sources & uses, debt amortization schedule, and returns waterfall as
   `lbo_calc.py`; run via Bash.
3. If this is a strategic M&A (not a financial sponsor deal), also build accretion/dilution
   and pro forma combined financials.
4. Record dependencies in `dependency_graph.json` so a Gate 2 change to deal terms correctly
   marks this stale.
