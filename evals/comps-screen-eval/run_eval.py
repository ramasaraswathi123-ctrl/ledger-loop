"""Phase 0 eval: comps-screen-eval.

Confirms the criteria-first default screen reproduces expected_screen.json's default_set
exactly (a deterministic set, not a judgment call). If fixtures/agent_output.json exists
(comps-subagent's actual screen for this same peer_universe.json), scores that too.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from reference_screen import default_screen

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


def check(label: str, result: dict, expected: dict) -> bool:
    actual_set = set(result["default_set"])
    expected_set = set(expected["default_set"])
    passed = actual_set == expected_set
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {label}: default_set={sorted(actual_set)} vs "
          f"expected={sorted(expected_set)}")
    if not passed:
        print(f"       missing={sorted(expected_set - actual_set)} "
              f"extra={sorted(actual_set - expected_set)}")
    return passed


def main() -> int:
    with open(os.path.join(FIXTURES, "peer_universe.json")) as f:
        universe_data = json.load(f)
    with open(os.path.join(FIXTURES, "expected_screen.json")) as f:
        expected = json.load(f)

    reference_result = default_screen(universe_data["target"], universe_data["universe"])
    all_passed = check("reference implementation", reference_result, expected)

    agent_output_path = os.path.join(FIXTURES, "agent_output.json")
    if os.path.exists(agent_output_path):
        with open(agent_output_path) as f:
            agent_result = json.load(f)
        all_passed = check("comps-subagent output", agent_result, expected) and all_passed
    else:
        print("[INFO] No fixtures/agent_output.json found — only the reference "
              "implementation was checked. To eval the real comps-subagent, run it "
              "against fixtures/peer_universe.json and save its result there.")

    print("RESULT:", "PASS" if all_passed else "FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
