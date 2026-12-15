# Mattermost Load & Performance Lab

Showcase project (not client work). Load, stress and soak tests for a self-hosted Mattermost, including websocket
delivery, with SLO pass/fail in CI and a measured bottleneck fix.

![Containers](docs/diagrams/02-containers.png)

## Results

Mattermost Team Edition 12.2.0 + Postgres 17.12. Limits: Mattermost 2 CPU / 2 GB, Postgres 2 CPU / 1 GB.
240 users, 20 channels, 240 connected websocket clients.

| What | Number |
|---|---|
| Bottleneck | Postgres CPU quota: 2.0 cores, throttled 99-100% from ~440 req/s; Mattermost under 1.2 cores |
| Cause | 100 pooled DB connections on 2 CPUs: contention on 20 hot channel rows, CPU-quota throttling |
| Fix | `MaxOpenConns` 100 -> 20, same hardware (`compose.tuned.yaml`) |
| Capacity within SLO | **~420 -> ~840 req/s** (60 -> 120 posts/s, plus 2 reads per post) |
| At ~630 req/s | send p95 **417 ms -> 14 ms**, channel read p95 320 ms -> 4 ms |
| Probe at ~420 req/s (A/B/A) | send p95 599 / 578 ms (pool 100) vs 12.9 ms (pool 20); delivery p95 457 ms vs 9 ms |
| Rejected tuning | larger shared_buffers + WAL compression: step 5 p95 17 ms -> 988 ms (CPU-bound DB) |
| Soak, 30 min | 252,240 requests, 0 errors, send p95 13.4 ms, delivery p95 9 ms flat; app memory flat at 386 MB |
| Errors | 0 in every run, including 162,210 requests at 1,120 req/s: the system slows down, it does not fail |

Full analysis: [docs/bottleneck-report.md](docs/bottleneck-report.md).

### Stress steps, stock vs tuned (send p95)

| Step | Requests/s | Stock (pool 100) | Tuned (pool 20) |
|---|---|---|---|
| s3 | ~420 | 15 ms | 13 ms |
| s4 | ~630 | 417 ms | 14 ms |
| s5 | ~840 | 463 ms | 17 ms |
| s6 | ~1,120 | 2.5 s | 1.2 s |

## Screenshots
Grafana panels are the real runs behind the Results table, picked with the "Test run" variable.

| | |
|---|---|
| ![Channel](docs/screenshots/01-channel-under-load.png) **Mattermost under load:** k6 users posting into a seeded channel, seen live by a websocket client | ![Pool 100](docs/screenshots/02-stress-pool100.png) **Stress, pool 100:** Postgres (yellow) pinned at 2 cores, 100% throttled, send p95 2.5 s |
| ![Pool 20](docs/screenshots/03-stress-pool20.png) **Stress, pool 20:** same hardware, latency flat until the last stage | ![Soak](docs/screenshots/04-soak-30min.png) **Soak, 30 min:** send p95 13 ms flat, delivery p95 9 ms, app memory flat |

## SLOs (k6 thresholds, [docs/slo.md](docs/slo.md))

| SLO | Target |
|---|---|
| Send a message | p95 < 300 ms, p99 < 800 ms |
| Open a channel, unread counts | p95 < 300 ms |
| Message reaches other clients (websocket) | p95 < 500 ms |
| Errors, websocket connect failures | < 1% |

Delivery latency is end to end: each message carries its send time; websocket listeners record arrival minus send.

## Tools

| Tool | Role | Same mix, 60 users, 2 min (tuned) |
|---|---|---|
| k6 1.8 | open-model load, websockets, SLO thresholds, stage tags | send p95 13 ms, read p95 4 ms |
| Locust 2.48 | Python comparison, SLO check on exit | send p95 14 ms, read p95 5 ms, 0 errors |
| JMeter 5.6.3 | JMX plan, HTML report | send p95 7 ms, read p95 5 ms, 0 errors |
| Prometheus + Grafana | k6 remote write, cAdvisor, postgres-exporter, `pg_stat_statements` | one dashboard |

Mattermost's own metrics endpoint is Enterprise-only (404 on Team Edition), so server-side data comes from the
containers and the database ([ADR 2](docs/adr/0002-measurement.md)). Login p95 differs between Locust (660 ms) and
JMeter (74 ms) because Locust starts 20 users/s and bcrypt is CPU-bound by design.

## CI

![CI](docs/diagrams/03-ci-deployment.png)

Every push: tuned stack on the runner, seed, k6 `ci` profile (50 listeners, 10 posts/s, 20 reads/s, 2 min).
A broken SLO makes k6 exit 99 and the build red. Locust and JMeter run 1 minute each (error rate < 1%).
`workflow_dispatch` runs `load` or `stress` on demand.

## Run it

```
docker compose up -d --wait                                     # stock; add -f compose.tuned.yaml for the fix
docker compose exec mattermost mmctl --local user create --email sysadmin@example.test --username sysadmin --password 'Sysadmin-local-only1!' --system-admin
(cd seed && MM_URL=http://localhost:8065 uv run python seed.py)
scripts/k6.sh smoke                                             # also: load, probe, stress, soak (SOAK_DURATION=2h)
```

Grafana: http://localhost:3001 (dashboard "Mattermost load test"). Passwords are local test defaults; override with env vars.
Team Edition without a license stops at 250 users, so the seed creates 240 ([ADR 1](docs/adr/0001-system-under-test.md)).

## Cost

Local: free. CI: one GitHub-hosted runner, about 8 minutes per push. The same compose files run on any 4-vCPU VM
(about $30/month); results above are for the stated CPU limits, not the host.

## Design docs

- ADRs: [docs/adr](docs/adr): system under test, measurement, load model and SLOs, pool sizing.
- Diagrams: [docs/diagrams/architecture.drawio](docs/diagrams/architecture.drawio), 9 pages: context, containers, CI,
  data flow, sequence with the overload path, use cases, modules, ERD, state machines.

## Stack

Mattermost 12.2, Postgres 17, k6 1.8, Locust 2.48, JMeter 5.6.3, Prometheus 3.17, Grafana 13.2, cAdvisor 0.61,
postgres-exporter 0.21, Python 3.13 + uv, Docker Compose, GitHub Actions.
