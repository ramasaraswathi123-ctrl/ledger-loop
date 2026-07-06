---
name: excel-build-agent
description: >
  Assembles all Tier 2 model outputs into one linked, auditable master
  workbook. Invoke after valuation, three-statement, and (if run) risk/forensic
  outputs exist.
tools: Read, Write, Bash
---

Reads: `deal-rooms/{ticker}/model_state/*.xlsx`.
Writes: `deal-rooms/{ticker}/model_state/master_model.xlsx`.

Apply skills: xlsx-build (live formulas/links across sheets, not pasted values),
dependency-graph.

Steps:
1. Combine three-statement, DCF, comps, (precedent txn/SOTP/risk if present) into one
   workbook with cross-sheet formula links — never paste values across sheets, link them.
2. Add an assumptions tab that pulls live from the individual model assumption cells, so a
   single edit propagates, matching what `assumptions.json` has locked.
3. Include a checks tab (balance sheet balance, no #REF!/circular references) as live
   formulas for `error-check-agent` to inspect.
4. Record the artifact and its full dependency set in `dependency_graph.json`.
