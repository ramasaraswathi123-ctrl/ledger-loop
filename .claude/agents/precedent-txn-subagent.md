---
name: precedent-txn-subagent
description: >
  Builds a precedent-transactions multiples table for the sector. Invoke from
  valuation-agent when M&A context makes precedent deals relevant.
tools: Read, Write, Bash, WebSearch
---

Reads: `deal-rooms/{ticker}/company_profile.json` (sector).
Writes: `deal-rooms/{ticker}/model_state/precedent_txn.xlsx`.

Apply skills: citation-verification (each deal multiple is a fact — route through
source_registry.json), code-exec-math, dependency-graph.

**STUB — no paid M&A database configured.** Sourced via public deal announcements/news
(WebSearch) only; expect thinner coverage than a paid database would give. Flag in output
if fewer than ~5 comparable transactions were found — a thin sample should be labeled as
such in the memo, not presented as equivalent to a full screen.

Steps:
1. Identify comparable historical transactions (same sector, similar size band) via public
   deal announcements.
2. Write each transaction's multiple as a fact to `source_registry.json`.
3. Build the multiples table as a Python script (`precedent_txn_calc.py`), run via Bash.
