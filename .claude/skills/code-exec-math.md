# Skill: code-exec-math

**Rule:** never compute, estimate, or reason out a financial figure in free-text tokens.
Ratios, WACC, DCF math, multiples, IRR/MOIC, statistical work — all of it runs as a Python
script, executed via Bash, with the script saved next to its output.

## Procedure

1. Write the calculation as a standalone `.py` file into the artifact's directory (e.g.
   `deal-rooms/{ticker}/model_state/dcf_calc.py`). Inputs come only from `assumptions.json`
   / upstream model files you `Read` first — never inline a number you haven't sourced.
2. Run it: `python path/to/script.py`. Capture stdout/the written output file.
3. Save the script permanently alongside the result. This is what lets `critic-agent` and
   `error-check-agent` independently re-execute your work rather than re-reading it.
4. If a required input isn't in `assumptions.json` yet, do not invent one — write it into
   your output as `flagged_unresolved_input` and stop short of finalizing that figure.
5. Never hand-edit a generated output file after the fact; if something's wrong, fix the
   script and re-run it, so script and output always match.

## Why

An LLM doing arithmetic in free text is the single most common silent-error class in
LLM-driven financial work. A saved script turns "trust me" into "run it yourself."
