"""Phase 0 eval: filings-extraction-eval.

Scores extracted fields against hand-verified expected.json for each fixture.
Pass threshold: >= 95% field accuracy across all fixtures combined.

For each fixture `{name}.txt`, this checks (in priority order):
  1. `{name}.actual.json` if present (filings-agent's real output) — the real signal.
  2. Otherwise, the regex reference_extractor.py baseline — only proves harness mechanics.
"""

import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from reference_extractor import extract

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
TOLERANCE = 0.005  # 0.5% numeric tolerance for rounding


def fields_match(expected_fields: dict, actual_fields: dict) -> tuple[int, int, list]:
    total = len(expected_fields)
    correct = 0
    mismatches = []
    for field, expected_val in expected_fields.items():
        actual_val = actual_fields.get(field)
        if actual_val is None:
            mismatches.append(f"{field}: missing")
            continue
        if isinstance(expected_val, (int, float)):
            if expected_val == 0:
                ok = actual_val == 0
            else:
                ok = abs(actual_val - expected_val) / abs(expected_val) <= TOLERANCE
        else:
            ok = actual_val == expected_val
        if ok:
            correct += 1
        else:
            mismatches.append(f"{field}: expected {expected_val}, got {actual_val}")
    return correct, total, mismatches


def main() -> int:
    txt_fixtures = sorted(glob.glob(os.path.join(FIXTURES, "*.txt")))
    if not txt_fixtures:
        print("No fixtures found.")
        return 1

    total_correct = 0
    total_fields = 0
    any_real_agent_output = False

    for txt_path in txt_fixtures:
        base = os.path.splitext(txt_path)[0]
        name = os.path.basename(base)
        expected_path = base + ".expected.json"
        actual_path = base + ".actual.json"

        with open(expected_path) as f:
            expected = json.load(f)

        if os.path.exists(actual_path):
            with open(actual_path) as f:
                actual = json.load(f)
            source_label = "filings-agent output"
            any_real_agent_output = True
        else:
            with open(txt_path) as f:
                text = f.read()
            actual = extract(text)
            source_label = "reference baseline (NOT filings-agent — see fixtures/README.md)"

        correct, total, mismatches = fields_match(expected["fields"], actual.get("fields", {}))
        total_correct += correct
        total_fields += total
        pct = 100 * correct / total if total else 0
        print(f"[{name}] {source_label}: {correct}/{total} fields correct ({pct:.1f}%)")
        for m in mismatches:
            print(f"    - {m}")

    overall_pct = 100 * total_correct / total_fields if total_fields else 0
    passed = overall_pct >= 95.0
    if not any_real_agent_output:
        print("\n[INFO] No *.actual.json files found for any fixture — this run only "
              "validated the reference baseline extractor, not filings-agent itself. "
              "Run filings-agent against each fixture and save its output as "
              "{fixture}.actual.json before treating this as a real pass.")

    print(f"\nOverall field accuracy: {overall_pct:.1f}% (threshold 95%)")
    print("RESULT:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
