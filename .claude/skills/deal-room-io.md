# Skill: deal-room-io

**Rule:** all cross-agent state lives in `deal-rooms/{ticker}/*.json` and `model_state/`.
Agents read/write this instead of passing large context blobs to each other.

## Starting an engagement

Copy `deal-rooms/_template/` to `deal-rooms/{ticker}/` (create the ticker folder only once,
at the start of an engagement — never overwrite an existing one without the human's
knowledge). Field definitions for each JSON file: see `deal-rooms/_template/*.json` comments
and CLAUDE.md's Deal Room section.

## Locking convention (required for: assumptions.json, source_registry.json, dependency_graph.json, review_log.json, audit_log.json)

1. Check for `deal-rooms/{ticker}/.locks/{filename}.lock`. If present, another agent is
   writing — wait briefly and retry; do not force through.
2. Create the lock file (touch it) before reading the current JSON.
3. Read → modify in memory → write the full result to `{filename}.tmp`.
4. Rename `{filename}.tmp` over `{filename}` (atomic on the same filesystem).
5. Delete the lock file.

This prevents a crashed or slow agent from leaving a half-written file for the next agent to
read, and prevents two parallel Tier 2 agents from corrupting the same file.

## Read-only files

`model_state/*` and `outputs/*` are typically owned by a single agent (e.g. only
`dcf-subagent` writes `dcf.xlsx`) — no lock needed unless multiple agents legitimately write
the same file.
