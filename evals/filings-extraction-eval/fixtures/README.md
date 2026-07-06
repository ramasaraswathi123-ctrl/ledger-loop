# Filings-extraction-eval fixtures

`fixture1_10k_excerpt.txt` and `fixture2_10k_excerpt.txt` are **synthetic** (clearly labeled
inside each file) — built to exercise the eval harness's comparison mechanics before real
data was sourced. **Before trusting filings-agent on a real engagement**, replace these with
3-5 real 10-K excerpts pulled from SEC EDGAR (small/mid-cap companies, simple structures),
with each `expected.json`'s figures hand-verified against the actual filing by a human.

The reference extractor (`../reference_extractor.py`) is a simple keyword/regex baseline —
it is NOT a stand-in for filings-agent's real (LLM-driven) extraction quality. It exists to
prove the harness's scoring mechanics work; the real pass/fail signal comes from scoring
filings-agent's actual output (`{fixture}.actual.json`) against `expected.json`.
