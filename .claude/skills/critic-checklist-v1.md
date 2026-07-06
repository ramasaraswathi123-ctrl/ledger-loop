# Critic Checklist v1

Versioned so the Critic's mandate stays fixed while the checklist itself can improve over
time. `critic-agent` runs this in full — not open-ended "review this" — for every engagement.

1. For every locked assumption in `assumptions.json`: what would have to be true for this to
   be wrong, and how far is "aggressive but plausible" management guidance from what was
   actually used? Flag any assumption that leans on the aggressive end without justification.
2. Independently recompute DCF terminal value and enterprise value by re-running
   `dcf_calc.py` against `assumptions.json` yourself (per `code-exec-math`) — do not just
   re-read the Author's output. Flag if your recompute diverges from the Author's stated
   output by more than 1% (or the tolerance set for this engagement). This is a hard flag,
   not a judgment call.
3. Confirm the final comps peer set matches the criteria-based default screen
   (`comps_screen.py` output) from the `comps-screen` skill, with a written rationale for
   every deviation. Flag any deviation without one.
4. Check whether any single data source (one management comment, one sell-side estimate) is
   doing more work in the conclusion than the Deal Room's actual source diversity in
   `source_registry.json` would justify.
5. Confirm the downside case in the memo is a real downside case per `docx-memo` — not a
   mildly-less-optimistic base case. Flag if it reads as cosmetic.

## Output

Write every flag to `review_log.json` as `{flag_id, raised_by_agent: "critic-agent",
target_artifact, severity, description, status: "open"}`. A flag from item 2 (recompute
divergence) is always `severity: high` and blocks Gate 3 until resolved.
