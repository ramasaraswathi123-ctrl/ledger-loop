# Phase 0 Eval Harness

Per CLAUDE.md principle 8: no agent is trusted on a real engagement before it passes its
eval here. Each eval folder is self-contained: `fixtures/` holds inputs + hand-verified
`expected.json`, and `run_eval.py` does the deterministic pass/fail comparison.

## How to run an eval against a real agent (not just the reference check)

1. Invoke the relevant agent (e.g. `filings-agent`) against the fixture input.
2. Save its raw output as `fixtures/{fixture_name}.actual.json`.
3. Run `python run_eval.py` — it compares `.actual.json` against `.expected.json` when
   present, and falls back to validating the eval's own reference implementation otherwise
   (useful for confirming the fixture/expected values themselves are correct).

## Pass thresholds

- filings-extraction-eval: >= 95% field accuracy across all fixtures.
- dcf-recompute-eval: enterprise value within 1% of the hand-calculated expected value.
- comps-screen-eval: default screen output set must exactly match `expected_screen.json`.

Run all three: `python evals/filings-extraction-eval/run_eval.py && python
evals/dcf-recompute-eval/run_eval.py && python evals/comps-screen-eval/run_eval.py`
