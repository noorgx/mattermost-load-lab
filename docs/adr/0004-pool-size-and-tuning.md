# 4. Size the database pool to the database's CPUs; keep Postgres defaults

Date: 2026-12-14. Status: accepted.

## Context
Stress tests showed Postgres saturating its 2-CPU quota at ~420 req/s with 100 Mattermost connections,
while Mattermost used about half its CPU (docs/bottleneck-report.md).

## Decision
- `MaxOpenConns` 100 -> 20 (about 10 per Postgres core here) in `compose.tuned.yaml`.
- Keep Postgres memory and WAL defaults: the tested "tuned" set made stress step 5 worse (17 ms -> 988 ms p95).
- Every change is measured A/B/A with the same profile; a result counts only if it reproduces.

## Consequences
- 2x capacity within SLO on the same hardware. Requests queue in Mattermost's pool instead of inside Postgres,
  which is cheaper and visible.
- With more Postgres cores the pool must grow too; the rule is in the README.
