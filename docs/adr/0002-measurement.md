# 2. Measurement: client-side SLOs from k6, server-side from exporters

Date: 2026-12-14. Status: accepted.

## Context
Mattermost's Prometheus endpoint (:8067/metrics) is an Enterprise feature: Team Edition returns 404.

## Decision
- Latency, errors and delivery time are measured where users feel them: in k6, pushed to Prometheus by remote write.
- Delivery latency: each message carries its send time (`lt:<ms>`); websocket listeners record arrival minus send.
  k6 VUs share one clock, so there is no skew.
- Server side: cAdvisor (CPU, throttling, memory per container), postgres-exporter and `pg_stat_statements` (queries).
- One Grafana dashboard, provisioned from `monitoring/grafana`.

## Consequences
- No Go runtime or per-handler server metrics; bottlenecks are found from container and database data.
- The exporter's table-stats query costs 128 ms per scrape (5% of DB time at 5 s scrapes); noted in the bottleneck report.
