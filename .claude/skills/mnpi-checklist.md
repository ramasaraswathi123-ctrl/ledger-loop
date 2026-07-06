# Skill: mnpi-checklist [Module: IB/PE]

**Rule:** this system does not manage information barriers or trading restrictions by
itself — it asks whether the engagement needs them, at Gate 1, rather than assuming the
answer.

## Checklist (run by compliance-ethics-agent whenever `module_ibpe_active` is true)

1. Does this engagement involve non-public information (data room contents, unreleased
   management projections, an unannounced deal)? If yes, flag for the human at Gate 1.
2. If yes: does the deployment's actual access control over `deal-rooms/{ticker}/` match
   that sensitivity (i.e., is this folder actually restricted to authorized people)? This
   system does not enforce that access control itself — it only asks the human to confirm
   it's in place at the deployment layer.
3. Log the answer (and who confirmed it) to `review_log.json` before Tier 2 proceeds on a
   deal-context engagement.

## Why

MNPI handling is a deployment-layer control problem, not something a prompt can guarantee.
The honest move is to ask and log the answer, not silently assume it's handled.
