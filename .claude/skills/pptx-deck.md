# Skill: pptx-deck

**Rule:** a non-technical stakeholder should get the conclusion in ~90 seconds. Translate,
don't transcribe, the model.

## Structure (python-pptx)

1. **Title + one-line thesis slide.**
2. **Football field / valuation range chart** (from `chart-viz-agent` output) — one visual,
   minimal text.
3. **Key assumptions slide** — the handful locked at Gate 2, each with its rationale, not the
   full assumption list.
4. **Base/upside/downside summary** — mirrors the memo's cases exactly (checked by
   `consistency-agent`); never invent a deck-only number.
5. **Risks slide** — top flags from `review_log.json`.
6. Every number on every slide must trace to the same Deal Room source as the memo and
   model — this is what `consistency-agent` checks before Gate 3.

## Why

The most common real-world failure at this stage isn't bad analysis, it's the memo, deck,
and model quietly disagreeing after a late assumption change.
