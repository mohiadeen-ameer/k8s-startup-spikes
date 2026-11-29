#!/bin/bash
# Baseline experiment: co-locate both replicas on ONE node with no reservation,
# and let the simultaneous startup spikes OOM-kill them.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KUBECONFIG="$ROOT/kubeconfig.yaml"
EV="$ROOT/evidence"
mkdir -p "$EV"
K="kubectl"

echo "=== baseline: cordon 2 workers to force co-location on one node ==="
$K cordon startup-spikes-worker2 startup-spikes-worker3
$K get nodes

echo "=== baseline: apply workload (no reservation) ==="
$K delete deployment springboot-app --ignore-not-found=true
$K delete deployment springboot-app-resoglide --ignore-not-found=true
sleep 2
$K apply -f "$ROOT/manifests/springboot-baseline.yaml"

echo "=== t=0: pods ==="
$K get pods -o wide | tee "$EV/baseline-pods.txt"

sleep 75
echo "=== t=75s: pods (should show restarts/OOM) ==="
$K get pods -o wide | tee "$EV/baseline-t75.txt"

sleep 75
echo "=== t=150s: final pods ==="
$K get pods -o wide | tee "$EV/baseline-final.txt"

echo "=== t=150s: OOM-killed evidence (describe) ==="
for p in $($K get pods -l app=springboot-app -o jsonpath='{.items[*].metadata.name}'); do
  echo "----- describe $p -----"
  $K describe pod "$p" | grep -iE 'Last State|Reason|Exit Code|Restart Count|State:|OOMKilled' 
done | tee "$EV/baseline-final-oom.txt"

echo "=== t=150s: pod status JSON (restart counts + last termination) ==="
$K get pods -l app=springboot-app -o json | \
  /Users/mj/Documents/deepseek-harness/default-workspace/.venv312/bin/python3 -c '
import json,sys
d=json.load(sys.stdin)
for p in d["items"]:
    name=p["metadata"]["name"]
    rc=p["status"].get("containerStatuses",[{}])[0].get("restartCount",0)
    last=p["status"].get("containerStatuses",[{}])[0].get("lastState",{})
    print(f"{name}: restarts={rc} lastState={last}")
' | tee "$EV/baseline-restarts.txt"

echo "=== t=150s: node requests ==="
$K describe nodes | grep -A6 'Allocated resources' | tee "$EV/baseline-nodes.txt"

echo "=== baseline DONE ==="
