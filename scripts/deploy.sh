#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for task_command in docker kind kubectl helm rg curl; do
  command -v "$task_command" >/dev/null || { echo "Missing required tool: $task_command" >&2; exit 1; }
done
docker info >/dev/null
mkdir -p .local
export KUBECONFIG="$PWD/.local/kubeconfig"
if ! kind get clusters | rg -qx pulsewindow; then
  if ! docker network inspect pulsewindow-net >/dev/null 2>&1; then
    docker network create --subnet 10.253.242.0/24 pulsewindow-net
  fi
  KIND_EXPERIMENTAL_DOCKER_NETWORK=pulsewindow-net kind create cluster --config k8s/kind.yaml --kubeconfig "$KUBECONFIG"
fi
if [[ ! -s "$KUBECONFIG" ]]; then
  kind get kubeconfig --name pulsewindow > "$KUBECONFIG"
fi
chmod 600 "$KUBECONFIG"
docker build -t pulsewindow:local .
kind load docker-image pulsewindow:local --name pulsewindow
kubectl apply -f k8s/app.yaml
kubectl rollout restart deployment/pulsewindow -n pulsewindow
kubectl apply -f k8s/metrics-server.yaml
helm upgrade --install state-redis helm/charts/redis-22.0.7.tgz -n pulsewindow -f k8s/redis-state-values.yaml --wait --timeout 5m
helm upgrade --install cache-redis helm/charts/redis-22.0.7.tgz -n pulsewindow -f k8s/redis-cache-values.yaml --wait --timeout 5m
helm upgrade --install ingress helm/charts/nginx-ingress-2.9.1.tgz -n pulsewindow -f k8s/nginx-values.yaml --wait --timeout 5m
kubectl apply -f k8s/dashboards.json
helm upgrade --install monitor helm/charts/prometheus-31.0.2.tgz -n pulsewindow -f k8s/prometheus-values.yaml --wait --timeout 5m
helm upgrade --install grafana helm/charts/grafana-10.5.15.tgz -n pulsewindow -f k8s/grafana-values.yaml --wait --timeout 5m
kubectl rollout status deployment/pulsewindow -n pulsewindow --timeout=120s
curl --fail --max-time 3 --retry 20 --retry-all-errors --retry-delay 1 http://localhost:8088/readyz
task_bootstrap_id="$(date +%s)"
# Same event_id on retries makes the write readiness probe safe.
curl --fail --max-time 3 --retry 20 --retry-all-errors --retry-delay 1 \
  -H 'Content-Type: application/json' \
  --data "{\"source_id\":\"bootstrap\",\"event_id\":\"$task_bootstrap_id\",\"timestamp\":\"2026-12-05T00:00:00Z\",\"cpu\":40,\"rps\":1000}" \
  http://localhost:8088/events
