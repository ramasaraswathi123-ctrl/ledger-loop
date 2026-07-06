# Skill: comps-screen

**Rule:** peer selection is criteria-first, not vibes-first — a falsifiable default screen,
then documented qualitative adjustments, so a reviewer has something concrete to check.

## Procedure

1. **Programmatic screen (default set):** filter the peer universe by SIC/industry code,
   revenue/size band (e.g. within ~0.3x–3x of target revenue), and growth/margin profile
   similarity. Write this as a Python script (see `code-exec-math`); save it as
   `comps_screen.py` alongside the output.
2. **Qualitative pass (documented deviations only):** any company added to or removed from
   the default set must get a one-line written rationale in the output
   (`{ticker, action: added|removed, rationale}`).
3. Output includes both: the default screen result, and the final set with deviations
   labeled — never just the final set alone.

## Why

"Does this look cherry-picked?" is unfalsifiable. "Does the final set match the default
screen, and is every deviation justified?" is something `critic-agent` can actually check.
