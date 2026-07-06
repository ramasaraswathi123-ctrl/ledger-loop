# Skill: docx-memo

**Rule:** lead with the "so what," and the downside case must be a real downside case — not
a mildly-less-optimistic base case.

## Structure (python-docx)

1. **Executive summary** (front, not buried): recommendation + the 2-3 numbers that matter.
2. **Company/context brief** — cite `source_registry.json` facts only (verified ones).
3. **Analysis** — valuation range, key assumptions with rationale (pull from
   `assumptions.json`, don't restate numbers by hand).
4. **Base case, upside case, and downside case** — the downside case must assume something
   genuinely goes wrong (e.g. margin compression, multiple contraction, growth miss), not
   just a slightly lower growth rate on an otherwise identical model.
5. **Risks & open flags** — pull directly from `review_log.json`; do not omit an unresolved
   flag to make the memo read cleaner.
6. Every figure in the memo must trace to a file in the Deal Room — no numbers invented for
   narrative flow.

## Why

Memos that only show a happy-path and a "cautious happy-path" fail the desk's actual job:
telling the reader what could go wrong, honestly.
