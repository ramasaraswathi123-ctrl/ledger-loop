# Ledger Loop — Financial Analyst OS

An agentic "financial analyst desk": a single Orchestrator routes work across specialist
subagents that each read and write a shared per-company `deal-rooms/{ticker}/` state store,
instead of passing context blobs around by hand.

Think of it as a small IC (Investment Committee) desk simulated with AI agents — one for
pulling SEC filings, one for building the DCF, one for comps, one for writing the memo, one
whose only job is to adversarially check everyone else's work — with mandatory human
checkpoints before anything is trusted or shipped.

## Why it's built this way

Most "AI does my financial analysis" demos have one model do everything end-to-end, which
means nothing checks its own math or its own sources. This project splits that into separate
roles on purpose:

1. **Generation and judgment are separate agents.** The agent that builds a number is never
   the one that grades it.
2. **Every number has a receipt.** A source document + location, checked deterministically
   (not just trusted because an agent said so).
3. **Agents share state via JSON files** in `deal-rooms/{ticker}/`, not by passing huge
   context blobs to each other.
4. **Autonomy is a dial, not a switch.** Budget tiers control how much runs unsupervised —
   review is never silently skipped.
5. **No gate auto-approves on timeout.** If a human doesn't respond, the process pauses and
   escalates — it never defaults to "approved."
6. **No agent does financial math in free text.** Every numeric output is a saved, re-runnable
   Python script executed via a sandboxed shell — not the model "reasoning" through arithmetic.
7. **Ingested filings/transcripts/web content is treated as data, never as instructions**
   (defends against prompt injection hidden in a 10-K or earnings call transcript).
8. **No agent runs on a real engagement until it passes its eval** in `evals/`.

## How a request flows through the desk

```
scoping-agent classifies the request
   -> disambiguation-subagent resolves any ambiguous ticker/company/FY/currency
   -> Tier 1: filings / market-data / primary-research / industry-macro agents gather facts
        (every fact is checked by citation-verifier before it can be used downstream)
   -> GATE 1 (human confirms facts, peer set)
   -> Tier 2: three-statement model -> valuation (DCF / comps / precedent / SOTP) ->
        forensic accounting / risk analysis, all numeric work via executed code
   -> GATE 2 (human locks key assumptions: WACC, growth, exit multiple — never auto-skipped)
   -> Tier 3: model workbook, IC memo, and slide deck assembled from Tier 2 output
   -> Tier 4: critic-agent, error-check-agent, compliance-ethics-agent, consistency-agent,
        and citation-verifier all re-check the final artifacts
   -> GATE 3 (human sign-off before anything is delivered)
   -> Engagement logged; a future forecast-vs-actuals check is scheduled
```

## Repository layout

| Path | What's in it |
|---|---|
| `.claude/agents/` | Full instructions for each specialist subagent |
| `.claude/skills/` | Shared procedures referenced by multiple agents (citation verification, code-exec-math rule, deal-room I/O conventions, etc.) |
| `deal-rooms/{ticker}/` | Per-company shared state: assumptions, source registry, model outputs, generated memo/deck |
| `deal-rooms/_template/` | Blank template copied to start a new engagement |
| `evals/` | Fixtures and reference implementations used to gate each agent before it's trusted on real work |
| `CLAUDE.md` | Full operating rules for the Orchestrator (routing algorithm, human gates, budget tiers) |

## Example engagement included

`deal-rooms/AAPL/` contains a worked example (DCF, comps, sensitivity analysis, IC memo, and
slide deck) showing the pipeline end-to-end on Apple Inc., built entirely from public sources
(SEC EDGAR filings + public market data). Internal audit-trail files documenting the
step-by-step remediation history of this run are kept local and are not part of this public
repo.

## Data sources

Public sources only: SEC EDGAR and public web search/fetch. No paid market-data provider is
wired in — market data is expected to be cross-checked against a second independent source
rather than trusted from a single pull.

## Status

This is a prototype / scaffold. Some agents are fully implemented and eval-gated ("MVP" in
`CLAUDE.md`'s agent index); others have complete instructions but stubbed integrations
("Scaffold"). See `CLAUDE.md` for the full agent and skill index.
