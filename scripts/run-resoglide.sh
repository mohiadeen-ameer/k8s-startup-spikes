#!/bin/bash
# ResoGlide experiment: apply the workload WITH placeholder reservation.
# The controller reserves the startup delta, spreads pairs across nodes, and
# releases the placeholders once the workloads are Ready.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KUBECONFIG="$ROOT/kubeconfig.yaml"
EV="$ROOT/evidence"
mkdir -p "$EV"
K="kubectl"

echo "=== resoglide: uncordon workers, clear baseline ==="
$K uncordon startup-spikes-worker2 startup-spikes-worker3
$K delete deployment springboot-app --ignore-not-found=true
sleep 3

echo "=== resoglide: apply workload + PDB (placeholder reservation) ==="
$K apply -f "$ROOT/manifests/springboot-resoglide.yaml"

echo "=== t=12s: placeholders should be reserved ==="
sleep 12
$K get pods -o wide | tee "$EV/resoglide-phase1.txt"

echo "=== t=75s: workloads should be Ready ==="
sleep 63
$K get pods -o wide | tee "$EV/resoglide-ready.txt"

echo "=== t=120s: placeholders should be released ==="
sleep 45
$K get pods -o wide | tee "$EV/resoglide-final.txt"

echo "=== workload pod restarts ==="
$K get pods -l app=springboot-app -o json | \
  /Users/mj/Documents/deepseek-harness/default-workspace/.venv312/bin/python3 -c '
import json,sys
d=json.load(sys.stdin)
for p in d["items"]:
    name=p["metadata"]["name"]
    rc=p["status"].get("containerStatuses",[{}])[0].get("restartCount",0)
    state=p["status"].get("containerStatuses",[{}])[0].get("state",{})
    print(f"{name}: restarts={rc} state={list(state.keys())}")
' | tee "$EV/resoglide-restarts.txt"

echo "=== node allocated resources ==="
$K describe nodes | grep -A6 'Allocated resources' | tee "$EV/resoglide-nodes.txt"

echo "=== controller log tail ==="
tail -25 "$EV/controller.log" | tee "$EV/resoglide-controller.txt"

echo "=== resoglide DONE ==="
