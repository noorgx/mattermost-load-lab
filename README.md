# Mattermost Load & Performance Lab: load, stress and soak tests with SLOs in CI

Showcase project (not client work). Load, stress and soak tests for a self-hosted Mattermost, including websocket delivery, with SLO pass/fail in CI and a measured bottleneck fix.

- **Tools:** k6 1.8, Locust 2.48, JMeter 5.6.3, Prometheus + Grafana.
- **Scale:** 240 users, 20 channels, 240 connected websocket clients.
- **Bottleneck found:** Postgres CPU quota; fix is `MaxOpenConns` 100 to 20 on the same hardware.
- **Capacity within SLO:** ~420 to ~840 req/s.
- **Soak:** 30 min, 252,240 requests, 0 errors.

![Stress, pool 20: same hardware, latency flat until the last stage](docs/screenshots/03-stress-pool20.png)

## Results

Mattermost Team Edition 12.2.0 + Postgres 17.12. Limits: Mattermost 2 CPU / 2 GB, Postgres 2 CPU / 1 GB. 240 users, 20 channels, 240 connected websocket clients.

| What | Result |
|---|---|
| Bottleneck | Postgres CPU quota: 2.0 cores, throttled 99-100% from ~440 req/s; Mattermost under 1.2 cores |
| Cause | 100 pooled DB connections on 2 CPUs: contention on 20 hot channel rows, CPU-quota throttling |
| Fix | `MaxOpenConns` 100 -> 20, same hardware (`compose.tuned.yaml`) |
| Capacity within SLO | **~420 -> ~840 req/s** (60 -> 120 posts/s, plus 2 reads per post) |
| At ~630 req/s | send p95 **417 ms -> 14 ms**, channel read p95 320 ms -> 4 ms |
| Probe at ~420 req/s (A/B/A) | send p95 599 / 578 ms (pool 100) vs **12.9 ms** (pool 20); delivery p95 457 ms vs 9 ms |
| Rejected tuning | larger shared_buffers + WAL compression: step 5 p95 17 ms -> 988 ms (CPU-bound DB) |
| Soak, 30 min | **252,240** requests, 0 errors, send p95 13.4 ms, delivery p95 9 ms flat; app memory flat at 386 MB |
| Errors | **0** in every run, including 162,210 requests at 1,120 req/s: the system slows down, it does not fail |

Full analysis: [docs/bottleneck-report.md](docs/bottleneck-report.md).

Stress steps, stock vs tuned (send p95):

| Step | Requests/s | Stock (pool 100) | Tuned (pool 20) |
|---|---|---|---|
| s3 | ~420 | 15 ms | 13 ms |
| s4 | ~630 | 417 ms | 14 ms |
| s5 | ~840 | 463 ms | 17 ms |
| s6 | ~1,120 | 2.5 s | 1.2 s |

## What testing found

1. **Postgres CPU quota was the bottleneck.** Throttled 99-100% from ~440 req/s, with 100 pooled connections contending on 20 hot channel rows. `MaxOpenConns` 100 -> 20 doubled capacity within SLO (~420 -> ~840 req/s) on the same hardware.
2. **Bigger Postgres memory settings made it worse.** Larger shared_buffers + WAL compression: step 5 p95 17 ms -> 988 ms (CPU-bound DB). Rejected.
3. **Mattermost's metrics endpoint is Enterprise-only** (404 on Team Edition), so server-side data comes from the containers and the database ([ADR 2](docs/adr/0002-measurement.md)).
4. **Login p95 differs between Locust (660 ms) and JMeter (74 ms)** because Locust starts 20 users/s and bcrypt is CPU-bound by design.

## How it works

SLOs (k6 thresholds, [docs/slo.md](docs/slo.md)):

| SLO | Target |
|---|---|
| Send a message | p95 < 300 ms, p99 < 800 ms |
| Open a channel, unread counts | p95 < 300 ms |
| Message reaches other clients (websocket) | p95 < 500 ms |
| Errors, websocket connect failures | < 1% |

Delivery latency is end to end: each message carries its send time; websocket listeners record arrival minus send.

Tools, same mix, 60 users, 2 min (tuned):

| Tool | Role | Result |
|---|---|---|
| k6 1.8 | open-model load, websockets, SLO thresholds, stage tags | send p95 13 ms, read p95 4 ms |
| Locust 2.48 | Python comparison, SLO check on exit | send p95 14 ms, read p95 5 ms, 0 errors |
| JMeter 5.6.3 | JMX plan, HTML report | send p95 7 ms, read p95 5 ms, 0 errors |
| Prometheus + Grafana | k6 remote write, cAdvisor, postgres-exporter, `pg_stat_statements` | one dashboard |

CI: every push runs the tuned stack on the runner, seed, k6 `ci` profile (50 listeners, 10 posts/s, 20 reads/s, 2 min). A broken SLO makes k6 exit 99 and the build red. Locust and JMeter run 1 minute each (error rate < 1%). `workflow_dispatch` runs `load` or `stress` on demand.

Stack: Mattermost 12.2, Postgres 17, k6 1.8, Locust 2.48, JMeter 5.6.3, Prometheus 3.17, Grafana 13.2, cAdvisor 0.61, postgres-exporter 0.21, Python 3.13 + uv, Docker Compose, GitHub Actions.

## Screenshots

Grafana panels are the real runs behind the Results table, picked with the "Test run" variable.

<!-- gallery:screenshots:start -->
4 screenshots from local runs (showcase, not client data).

<table>
<tr><td width="50%" valign="top"><a href="docs/screenshots/01-channel-under-load.png"><img src="docs/screenshots/01-channel-under-load.png" alt="Mattermost under load: k6 users posting into a seeded channel, seen live by a websocket client"></a><br><sub>Mattermost under load: k6 users posting into a seeded channel, seen live by a websocket client</sub></td><td width="50%" valign="top"><a href="docs/screenshots/02-stress-pool100.png"><img src="docs/screenshots/02-stress-pool100.png" alt="Stress, pool 100: Postgres (yellow) pinned at 2 cores, 100% throttled, send p95 2.5 s"></a><br><sub>Stress, pool 100: Postgres (yellow) pinned at 2 cores, 100% throttled, send p95 2.5 s</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/03-stress-pool20.png"><img src="docs/screenshots/03-stress-pool20.png" alt="Stress, pool 20: same hardware, latency flat until the last stage"></a><br><sub>Stress, pool 20: same hardware, latency flat until the last stage</sub></td><td width="50%" valign="top"><a href="docs/screenshots/04-soak-30min.png"><img src="docs/screenshots/04-soak-30min.png" alt="Soak, 30 min: send p95 13 ms flat, delivery p95 9 ms, app memory flat"></a><br><sub>Soak, 30 min: send p95 13 ms flat, delivery p95 9 ms, app memory flat</sub></td></tr>
</table>
<!-- gallery:screenshots:end -->

## Architecture

<!-- gallery:architecture:start -->
Nine draw.io diagrams; source in `docs/diagrams/architecture.drawio`. Click for full size.

<table>
<tr><td width="33%" valign="top"><a href="docs/diagrams/1-context.png"><img src="docs/diagrams/1-context.png" alt="1. System context"></a><br><sub>1. System context</sub></td><td width="33%" valign="top"><a href="docs/diagrams/2-containers.png"><img src="docs/diagrams/2-containers.png" alt="2. Containers"></a><br><sub>2. Containers</sub></td><td width="33%" valign="top"><a href="docs/diagrams/3-deployment.png"><img src="docs/diagrams/3-deployment.png" alt="3. CI deployment"></a><br><sub>3. CI deployment</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/4-data-flow.png"><img src="docs/diagrams/4-data-flow.png" alt="4. Data flow"></a><br><sub>4. Data flow</sub></td><td width="33%" valign="top"><a href="docs/diagrams/5-sequence.png"><img src="docs/diagrams/5-sequence.png" alt="5. Sequence"></a><br><sub>5. Sequence</sub></td><td width="33%" valign="top"><a href="docs/diagrams/6-use-cases.png"><img src="docs/diagrams/6-use-cases.png" alt="6. Use cases"></a><br><sub>6. Use cases</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/7-modules.png"><img src="docs/diagrams/7-modules.png" alt="7. Modules"></a><br><sub>7. Modules</sub></td><td width="33%" valign="top"><a href="docs/diagrams/8-data-model.png"><img src="docs/diagrams/8-data-model.png" alt="8. ERD"></a><br><sub>8. ERD</sub></td><td width="33%" valign="top"><a href="docs/diagrams/9-state-machines.png"><img src="docs/diagrams/9-state-machines.png" alt="9. State machines"></a><br><sub>9. State machines</sub></td></tr>
</table>
<!-- gallery:architecture:end -->

## Run it

```
docker compose up -d --wait                                     # stock; add -f compose.tuned.yaml for the fix
docker compose exec mattermost mmctl --local user create --email sysadmin@example.test --username sysadmin --password 'Sysadmin-local-only1!' --system-admin
(cd seed && MM_URL=http://localhost:8065 uv run python seed.py)
scripts/k6.sh smoke                                             # also: load, probe, stress, soak (SOAK_DURATION=2h)
```

Grafana: http://localhost:3001 (dashboard "Mattermost load test"). Passwords are local test defaults; override with env vars.
Team Edition without a license stops at 250 users, so the seed creates 240 ([ADR 1](docs/adr/0001-system-under-test.md)).

## Cloud version

No cloud target. Local: free. CI: one GitHub-hosted runner, about 8 minutes per push. The same compose files run on any 4-vCPU VM (about $30/month); results above are for the stated CPU limits, not the host.

## Decisions

<!-- gallery:decisions:start -->
- [1. System under test: Mattermost Team Edition 12.2 on Postgres 17, fixed resources](docs/adr/0001-system-under-test.md)
- [2. Measurement: client-side SLOs from k6, server-side from exporters](docs/adr/0002-measurement.md)
- [3. Load model: open arrival rates plus connected listeners; SLOs as k6 thresholds](docs/adr/0003-load-model-and-slos.md)
- [4. Size the database pool to the database's CPUs; keep Postgres defaults](docs/adr/0004-pool-size-and-tuning.md)
<!-- gallery:decisions:end -->

## Limits

- Results are for the stated CPU limits (Mattermost 2 CPU / 2 GB, Postgres 2 CPU / 1 GB), not the host.
- Team Edition without a license stops at 250 users, so the seed creates 240.
- Mattermost's own metrics endpoint is Enterprise-only, so there are no server-side Mattermost metrics.
