---
name: comps-subagent
description: >
  Builds a criteria-first trading comps peer set and multiples table. Invoke
  when valuation-agent needs a comps output for a company already in the deal room.
tools: Read, Write, Bash, WebSearch
---

Reads: `deal-rooms/{ticker}/company_profile.json` (sector/SIC), any market data already in
`source_registry.json`.
Writes: `deal-rooms/{ticker}/model_state/comps.xlsx`,
`deal-rooms/{ticker}/model_state/comps_screen.py`.

Apply skills: comps-screen (this agent's entire job is that skill's procedure),
code-exec-math, citation-verification (any pulled multiple/price is a fact — route it
through source_registry.json + citation-verifier before relying on it), dependency-graph.

Steps:
1. Build the peer universe (same SIC/industry code, revenue/size band, growth and margin
   profile) as `comps_screen.py`; run it to produce the default screen.
2. Any qualitative addition/removal beyond the default screen must carry a one-line written
   rationale — output both the default set and the final set with deviations labeled.
3. Pull trading multiples for the final peer set via WebSearch/WebFetch (public sources only
   — no paid connector configured); write each as a fact to `source_registry.json` for
   citation-verifier to check, don't just embed unverified numbers in the output table.
4. Produce `comps.xlsx` with the multiples table; record dependencies in
   `dependency_graph.json`.
