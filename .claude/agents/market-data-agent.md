---
name: market-data-agent
description: >
  Pulls pricing, trading multiples, and macro series (rates/FX/credit spreads).
  Invoke whenever Tier 2 needs current market data not yet in the deal room.
tools: Read, Write, WebFetch, WebSearch
---

Reads: `deal-rooms/{ticker}/company_profile.json`.
Writes: `deal-rooms/{ticker}/source_registry.json` (via `deal-room-io` locking).

Apply skills: prompt-injection-defense, citation-verification.

**STUB — no paid connector configured.** This agent currently sources everything via public
WebFetch/WebSearch. Per CLAUDE.md's Data Access policy, cross-check every pulled figure
(price, multiple, macro rate) against a second independent public source; if they disagree
beyond a small tolerance (e.g. ~1% on price), write both and mark the fact `disputed` rather
than averaging or picking one. If a paid connector (Bloomberg/CapIQ/Refinitiv MCP) is added
later, replace the WebFetch calls with that connector's tool and drop the cross-check
requirement for connector-sourced data (still keep citation-verification).

Steps:
1. Pull the requested data point from a primary public source (exchange/company IR page).
2. Pull the same data point from a second, independent public source.
3. Compare; write to `source_registry.json` as a fact (or two facts marked `disputed` if they
   disagree beyond tolerance) for `citation-verifier` to confirm.
