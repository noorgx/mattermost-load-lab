# 1. System under test: Mattermost Team Edition 12.2 on Postgres 17, fixed resources

Date: 2026-12-14. Status: accepted.

## Context
A load-testing showcase needs a real product with REST and websockets and a relational database, self-hosted.

## Decision
- `mattermost/mattermost-team-edition:12.2.0` and `postgres:17.12-alpine` in Docker Compose.
- Fixed limits so runs compare: Mattermost 2 CPUs / 2 GB, Postgres 2 CPUs / 1 GB.
- Seed: 1 team, 20 channels, 240 users (5 channels each), 4,000 history posts (`seed/seed.py`, idempotent, fixed random seed).
- Team Edition without a license refuses users past 250 (`ERROR_SAFETY_LIMITS_EXCEEDED`), so 240 test users.
  Load comes from request rate and connections, not user count: one user holds several sessions.

## Consequences
- Results are for this hardware budget; the README states it next to every number.
- Plugins, email and rate limiting are off, so the test measures the core server.
