"""Phase 0 eval: dcf-recompute-eval.

Validates the reference DCF against the hand-checked expected.json (confirms the fixture
itself is correct), and, if an agent has produced fixtures/agent_output.json (dcf-subagent's
actual output for this same assumptions.json), scores that against expected.json too.
Pass threshold: enterprise value within `tolerance_pct` of expected.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from reference_dcf import compute_dcf

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def check(label: str, result: dict, expected: dict) -> bool:
    tol = expected["tolerance_pct"] / 100.0
    ev_expected = expected["enterprise_value"]
    ev_actual = result["enterprise_value"]
    diff_pct = abs(ev_actual - ev_expected) / ev_expected
    passed = diff_pct <= tol
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: EV={ev_actual} vs expected={ev_expected} "
          f"(diff {diff_pct*100:.3f}%, tolerance {expected['tolerance_pct']}%)")
    return passed


def main() -> int:
    with open(os.path.join(FIXTURES, "assumptions.json")) as f:
        assumptions = json.load(f)
    with open(os.path.join(FIXTURES, "expected.json")) as f:
        expected = json.load(f)

    reference_result = compute_dcf(assumptions)
    all_passed = check("reference implementation", reference_result, expected)

    agent_output_path = os.path.join(FIXTURES, "agent_output.json")
    if os.path.exists(agent_output_path):
        with open(agent_output_path) as f:
            agent_result = json.load(f)
        all_passed = check("dcf-subagent output", agent_result, expected) and all_passed
    else:
        print("[INFO] No fixtures/agent_output.json found — only the reference "
              "implementation was checked. To eval the real dcf-subagent, run it against "
              "fixtures/assumptions.json and save its result there.")

    print("RESULT:", "PASS" if all_passed else "FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
