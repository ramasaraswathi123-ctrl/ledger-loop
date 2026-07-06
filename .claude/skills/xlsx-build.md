# Skill: xlsx-build

**Rule:** Excel outputs must contain live formulas, not hardcoded values, so a reviewer can
change one input cell and watch dependents recompute — exactly like a real analyst's model.

## Procedure (openpyxl)

1. Write formulas as actual cell formulas (e.g. `ws["C10"] = "=C8-C9"`), not the
   pre-computed number. Only true raw inputs (pulled facts, locked assumptions) are literal
   values; everything derived is a formula.
2. Label assumption cells distinctly (e.g. a named range or a consistent color/tab convention)
   so a human glancing at the sheet can find what's editable vs. computed.
3. Include an explicit checks section (e.g. balance sheet balance check: Assets - (Liabilities
   + Equity) = 0) as a live formula cell, not a one-time assertion in prose.
4. Save the workbook path into `dependency_graph.json` per the `dependency-graph` skill.

## Why

A hardcoded number in a deliverable model is a silent trap — it looks live but isn't. Live
formulas are what let `error-check-agent` catch a broken link mechanically.
