#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rps="${1:-500}"
run="$(date -u +%Y%m%dT%H%M%SZ)-$rps"
mkdir -p "evidence/$run"
docker run --rm --network pulsewindow-net -v "$PWD:/work" -w /work \
  -e TARGET_RPS="$rps" -e LOAD_USERS=100 -e RUN_ID="$run" \
  locustio/locust:2.48.0 -f tests/locustfile.py --headless \
  --host http://pulsewindow-control-plane:30080 --users 100 --spawn-rate 100 \
  --run-time 310s --csv "evidence/$run/locust" --csv-full-history \
  --html "evidence/$run/report.html" 2>&1 | tee "evidence/$run/console.txt"
