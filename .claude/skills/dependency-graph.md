# Skill: dependency-graph

**Rule:** every artifact you produce records exactly which upstream facts/assumptions it was
built from, so a later change can invalidate precisely what depends on it — not everything,
and not nothing.

## Procedure

1. When you write an artifact (a model file, a valuation, a memo section), append an entry
   to `dependency_graph.json`:
   `{artifact_path, depends_on: [assumption_ids and/or fact_ids you used], built_by_agent,
   built_at, status: "current"}`.
2. When the Orchestrator (or Gate 2) changes an assumption, it walks `dependency_graph.json`
   for every entry whose `depends_on` includes that assumption_id, marks `status: "stale"`,
   and re-runs only those agents/artifacts — not the whole pipeline.
3. If you are about to build something from an artifact marked `stale`, stop and re-run the
   upstream artifact first; do not build on top of known-stale input.

## Why

This is the fix for the most common real-world failure: "we changed WACC but the memo still
shows the old number." Precise invalidation is cheaper than re-running everything and safer
than re-running nothing.
