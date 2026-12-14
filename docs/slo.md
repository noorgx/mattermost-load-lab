# Service level objectives

Measured client-side by k6 (Mattermost Team Edition has no server metrics endpoint, see ADR 2).
A run passes only when every line holds; k6 exits 99 otherwise and CI fails.

| SLO | Target | k6 threshold |
|---|---|---|
| Send a message | p95 < 300 ms, p99 < 800 ms | `http_req_duration{name:create_post}` |
| Open a channel (60 posts) | p95 < 300 ms | `http_req_duration{name:get_posts}` |
| Unread counts | p95 < 300 ms | `http_req_duration{name:unreads}` |
| Message reaches other clients | p95 < 500 ms, send to websocket event | `ws_delivery_ms` |
| Errors | < 1% of requests | `http_req_failed{scenario:post|read}` |
| Websocket connects | < 1% fail | `ws_connect_failed` |

Why these numbers: a chat message that takes more than half a second to appear for others feels broken;
300 ms for API calls leaves room for the browser to render within one second.

Profiles: `smoke` (CI, 1 min), `load` (target traffic, 5 min), `stress` (ramp until it breaks, 6 min), `soak` (30 min+).
