#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export KUBECONFIG="$PWD/.local/kubeconfig"
# Fixed replica count removes HPA changes as a confounder in the ABBA experiment.
kubectl -n pulsewindow patch hpa pulsewindow --type merge -p '{"spec":{"minReplicas":5,"maxReplicas":5}}'
trap 'kubectl -n pulsewindow patch hpa pulsewindow --type merge -p '\''{"spec":{"minReplicas":2,"maxReplicas":5}}'\''' EXIT
kubectl -n pulsewindow rollout status deployment/pulsewindow --timeout=90s
sleep 10
python3 scripts/cache_benchmark.py
python3 scripts/cache_wrk.py
