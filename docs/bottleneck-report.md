# Bottleneck report: Mattermost 12.2 on 2 + 2 CPUs

Showcase work, December 2026. Mattermost Team Edition 12.2.0, Postgres 17.12. Limits: Mattermost 2 CPU / 2 GB,
Postgres 2 CPU / 1 GB. Seed: 240 users, 20 channels, 4,000 posts (about 120,000 by the last runs).
Traffic mix: 1 post : 2 channel reads (each read = 3 requests), plus 240 connected websocket clients.

## 1. Where it breaks (stock configuration)

Stress profile, six one-minute steps, every request tagged with its step:

| Step | Posts/s | Requests/s | create_post p95 | get_posts p95 | Verdict |
|---|---|---|---|---|---|
| s1 | 10 | ~70 | 16 ms | 5 ms | ok |
| s2 | 30 | ~210 | 13 ms | 4 ms | ok |
| s3 | 60 | ~420 | 15 ms (p99 500 ms) | 5 ms | ok, tail growing |
| s4 | 90 | ~630 | **417 ms** | **320 ms** | SLO broken |
| s5 | 120 | ~840 | 463 ms | 389 ms | broken |
| s6 | 160 | ~1,120 | 2.5 s | 2.5 s | broken, throughput flat at ~600 req/s |

0 errors in 152,405 requests: Mattermost slows down instead of failing.

## 2. What saturates

From cAdvisor during the first stress run (30 s windows):

| Requests/s | Mattermost CPU | Postgres CPU | Postgres throttled | DB connections |
|---|---|---|---|---|
| 160 | 0.25 | 0.33 | 1% | 21 |
| 336 | 0.69 | 1.46 | 50% | 97 |
| 443 | 0.83 | 2.03 | 100% | 101 |
| 600 | 1.06 | 2.00 | 99% | 101 |

Postgres hits its 2-CPU quota first; Mattermost never passes 1.2 of its 2 cores. The connection pool (100) fills at the same moment.

Top statements (`pg_stat_statements`, 2-minute probe at ~420 req/s):

| Share of DB time | Statement | Mean |
|---|---|---|
| 19% | `INSERT INTO Posts ...` | 2.6 ms |
| 19% | `UPDATE Channels SET ... TotalMsgCount = TotalMsgCount + $3 WHERE Id = $5` | 2.5 ms |
| 27% | two post-list reads | 0.9 ms |
| 10% | ChannelMembers read | 0.7 ms |
| 5% | postgres-exporter table statistics (monitoring) | 128 ms |

No single slow query. Every post also updates its channel row; with 20 channels, concurrent posters queue on the same rows.

## 3. Diagnosis

100 connections on 2 CPUs: up to 100 backends run at once, wait on 20 hot channel rows and context-switch.
They burn the CPU quota without doing more work; once the quota is gone, the kernel throttles the whole container
for the rest of each 100 ms period, and every in-flight query waits. Same work (about 2,200 to 2,400 commits/s),
very different cost:

| Probe, ~420 req/s for 2 min | Pool 100 | Pool 20 |
|---|---|---|
| Postgres CPU | 1.28 cores | 0.78 cores |
| Postgres throttled | 70% | 32% |
| create_post p95 | 578 ms (rerun of 599 ms) | 12.9 ms |
| get_posts p95 | 438 ms | 4.0 ms |
| ws delivery p95 | 457 ms | 9 ms |

The pool-100 probe was run twice (before and after the pool-20 run, A/B/A): 599 ms and 578 ms.

## 4. Fix and result

`MM_SQLSETTINGS_MAXOPENCONNS=20` (`compose.tuned.yaml`). Same CPU and memory limits.

| Step | Requests/s | Stock create_post p95 | Tuned create_post p95 | Stock get_posts p95 | Tuned get_posts p95 |
|---|---|---|---|---|---|
| s3 | ~420 | 15 ms | 13 ms | 5 ms | 4 ms |
| s4 | ~630 | 417 ms | 14 ms | 320 ms | 4 ms |
| s5 | ~840 | 463 ms | 17 ms | 389 ms | 5 ms |
| s6 | ~1,120 | 2.5 s | 1.2 s | 2.5 s | 1.3 s |

Capacity within SLO: **~420 -> ~840 requests/s** (60 -> 120 posts/s with 240 reads/s), 2x, no new hardware.
Reproduced in a second tuned run at 120,077 posts (s5: 16.8 ms).

At target traffic (load profile, ~210 req/s for 5 min) both configurations meet the SLOs with the same numbers
(create_post p95 13 ms, delivery p95 9 ms): the change buys headroom, not speed at low load.

## 5. Tried and rejected

shared_buffers 256 MB, effective_cache_size 768 MB, max_wal_size 2 GB, checkpoint_timeout 15 min, wal_compression lz4,
random_page_cost 1.1 (on top of pool 20): step 5 went from 17 ms to **988 ms**, reads at idle from 3.8 to 5.9 ms.
The database is CPU-bound and fits in cache: WAL compression spends the scarce resource (CPU) to save the plentiful one (disk).
Reverted.

## 6. Soak (tuned, 30 min, ~135 req/s, 150 listeners)

252,240 requests, 0 errors. create_post p95 13.4 ms, delivery p95 9 ms in every 5-minute window.
Mattermost memory flat at ~386 MB after warm-up (no leak); Postgres 212 -> 255 MB as cache filled with 36,000 new posts.

## 7. Next limits and recommendations

- Next bottleneck at ~1,100 req/s: Postgres CPU again. More cores or a read replica (Mattermost supports `DataSourceReplicas`) for the 37% of DB time spent on reads.
- Channel counters are hot rows by design; very busy channels will contend first.
- Size the pool to the database, not the app: about 2 to 4x Postgres cores per Mattermost node.
- Monitoring has a price: scrape table statistics every 15 s, not 5 s.
