# 3. Load model: open arrival rates plus connected listeners; SLOs as k6 thresholds

Date: 2026-12-14. Status: accepted.

## Context
Closed-loop tools (fixed users with think time) slow down when the server slows down and hide saturation.

## Decision
- Posting and reading use arrival-rate executors (open model): requests keep coming at the planned rate.
- Websocket listeners are constant VUs holding a connection 60 s, then reconnecting, like browser tabs.
- Mix: 1 post : 2 channel reads (each read = channel posts, unread counts, mark viewed).
- SLOs (docs/slo.md) are k6 thresholds, so `k6 run` exits 99 when one breaks; CI uses that exit code.
- Profiles: smoke (CI), load (target traffic), stress (6 one-minute steps, each request tagged with its step), soak.

## Consequences
- Locust and JMeter scripts exist for comparison but run closed-loop; their numbers are not mixed with k6's.
