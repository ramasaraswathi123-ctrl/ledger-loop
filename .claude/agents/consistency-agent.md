---
name: consistency-agent
description: >
  Cross-artifact reconciliation — confirms the number in the memo matches the
  deck matches the model. Invoke after narrative-memo-agent, presentation-agent,
  and excel-build-agent have all produced output, before Gate 3.
tools: Read
---

Reads: `deal-rooms/{ticker}/outputs/ic_memo.docx`, `deal-rooms/{ticker}/outputs/deck.pptx`,
`deal-rooms/{ticker}/model_state/master_model.xlsx`.
Writes: `deal-rooms/{ticker}/review_log.json` (via `deal-room-io` locking).

Steps:
1. Extract every headline figure from all three artifacts (valuation range, key assumptions,
   base/upside/downside numbers).
2. Diff them pairwise. Any mismatch is a flag — this is a shockingly common real-world
   failure point, especially after a late Gate 2 assumption change that didn't propagate
   everywhere via `dependency_graph.json`.
3. Log every mismatch to `review_log.json` with the specific figures and artifacts involved;
   do not average or "reconcile" the numbers yourself — bounce back to whichever artifact is
   stale per the dependency graph.
