#!/bin/bash
# Consolidation demonstration: after the placeholders are released, the two
# steady workloads (4 GiB total) fit on a single 4 GiB node. We emulate the
# operation Karpenter automates: drain one node so its workload reschedules
# onto the other, then the drained node is free to delete.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KUBECONFIG="$ROOT/kubeconfig.yaml"
EV="$ROOT/evidence"
mkdir -p "$EV"
K="kubectl"

echo "=== consolidation: state before ==="
$K get nodes | tee "$EV/consolidation-before.txt"
$K get pods -o wide | tee "$EV/consolidation-before-pods.txt"

# The two workloads sit on two distinct workers. Cordon the empty worker and
# the node we are about to drain, leaving exactly one schedulable node so the
# evicted pod must co-locate with its sibling (the consolidation move).
SRC=$($K get pods -l app=springboot-app -o jsonpath='{.items[0].spec.nodeName}')
DST=$($K get pods -l app=springboot-app -o jsonpath='{.items[1].spec.nodeName}')
echo "workload nodes: $SRC and $DST"

for n in startup-spikes-worker startup-spikes-worker2 startup-spikes-worker3; do
  if [ "$n" != "$SRC" ]; then
    $K cordon "$n"
  fi
done

echo "=== drain $SRC (consolidate onto $DST) ==="
$K drain "$SRC" --ignore-daemonsets --delete-emptydir-data --grace-period=30 2>&1 | tee "$EV/consolidation-drain.txt"

echo "=== consolidation: state after ==="
$K get pods -o wide | tee "$EV/consolidation-after-pods.txt"
$K get nodes | tee "$EV/consolidation-after.txt"
$K describe nodes | grep -A6 'Allocated resources' | tee "$EV/consolidation-after-nodes.txt"

echo "=== consolidation DONE ==="
