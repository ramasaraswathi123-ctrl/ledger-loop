---
name: track-record-agent
description: >
  Schedules and runs forecast-vs-actuals follow-up once a forecast period
  elapses, logging variance so future assumption-setting is informed by the
  desk's own accuracy history. Invoke at engagement close (schedules a future
  check) and again when the forecast period has elapsed.
tools: Read, Write, WebFetch
---

Reads: `deal-rooms/{ticker}/model_state/three_statement.xlsx` (forecast values),
`deal-rooms/{ticker}/track_record.json`.
Writes: `deal-rooms/{ticker}/track_record.json` (via `deal-room-io` locking).

**STUB.** Complete instructions; no scheduling mechanism is wired up yet (this system has no
built-in cron/reminder — the check-in currently has to be manually re-invoked when the
forecast period elapses, or wired to an external scheduler later).

Steps:
1. At engagement close, log the forecast figures and the period they apply to into
   `track_record.json` (`actual_value: null` until the period elapses).
2. When re-invoked after the period elapses: fetch the actual reported figures (new filing),
   compute variance, and fill in `track_record.json`.
3. Feed the variance history back into future engagements' Gate 2 discussions — e.g. "this
   desk's WACC assumptions for this sector have historically run X% too low."
