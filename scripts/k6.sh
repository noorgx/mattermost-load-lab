#!/usr/bin/env bash
# Run a k6 profile inside the compose network, push metrics to Prometheus, keep the summary.
#   scripts/k6.sh <profile> [label]     e.g. scripts/k6.sh stress baseline
set -uo pipefail
cd "$(dirname "$0")/.."
profile=$1; label=${2:-$1}
mkdir -p results
export MSYS_NO_PATHCONV=1                       # Git Bash on Windows: keep container paths as written
here=$(pwd -W 2>/dev/null || pwd)
docker run --rm --network mmlab_default -v "$here:/work" -w /work/k6 \
  -e MM_URL=http://mattermost:8065 -e PROFILE="$profile" ${SOAK_DURATION:+-e SOAK_DURATION=$SOAK_DURATION} \
  -e K6_PROMETHEUS_RW_SERVER_URL=http://prometheus:9090/api/v1/write -e "K6_PROMETHEUS_RW_TREND_STATS=p(50),p(95),p(99),max" \
  grafana/k6:1.8.3 run -o experimental-prometheus-rw --quiet --tag testid="$label" \
  --summary-export "/work/results/$label.json" chat.js > "results/$label.txt" 2>&1
code=$?
grep -E "✓|✗|http_req_failed\.|ws_delivery_ms\.|name:create_post|name:get_posts|http_reqs\." "results/$label.txt"
echo "k6 exit $code (99 = SLO broken)"
exit $code
