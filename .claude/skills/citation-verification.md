# Skill: citation-verification

**Rule:** a claimed source is not a verified source. Every fact written to
`source_registry.json` must be deterministically checked against the actual source content
before any downstream agent may treat it as fact.

## Procedure (run before writing a fact, and again by citation-verifier at the end)

1. For a claim `{value, source_doc, source_location}`: fetch/open `source_doc` (EDGAR filing,
   transcript, web page already retrieved).
2. Search the specific `source_location` (page/section/paragraph) for `value` — exact string
   match for quotes; numeric match within a small tolerance (e.g. rounding) for figures.
3. If found: write `verification_status: verified`, `verified_at: <timestamp>`.
4. If not found or the location doesn't contain it: write `verification_status: unverified`
   and do NOT let the fact flow into Tier 2 — it stays blocked until a human resolves it at
   Gate 1 (explicit override, correction, or removal).
5. If the source itself contains conflicting figures for the same claim: `disputed`, not
   averaged or silently picked.

## Why

This is what makes "every number has a receipt" real rather than aspirational — the receipt
is checked, not just asserted. Do this with actual fetch + string/number matching, not by
asking a model "does this look right."
