#!/bin/bash
# Wipe any previous cluster/images and recreate the demo cluster from scratch.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KUBECONFIG="$ROOT/kubeconfig.yaml"
CLUSTER=startup-spikes
KIND_IMAGE=kindest/node:v1.34.3

echo "=== 1. wipe previous cluster(s) ==="
kind delete cluster --name "$CLUSTER" 2>/dev/null || true
kind delete cluster --name resoglide 2>/dev/null || true

echo "=== 2. wipe previous demo image ==="
docker rmi -f startup-peak-demo:latest 2>/dev/null || true

echo "=== 3. create fresh cluster ($KIND_IMAGE) ==="
kind create cluster --name "$CLUSTER" --config "$ROOT/kind-config.yaml" --image "$KIND_IMAGE"

echo "=== 4. cap each worker to 2 vCPU / 4 GiB (t2.medium-class) ==="
for w in ${CLUSTER}-worker ${CLUSTER}-worker2 ${CLUSTER}-worker3; do
  docker update --memory=4g --memory-swap=4g --cpus=2 "$w"
  echo "capped $w -> $(docker inspect "$w" --format 'Mem={{.HostConfig.Memory}} Cpus={{.HostConfig.NanoCpus}}')"
done

echo "=== 5. wait for nodes Ready ==="
kubectl wait --for=condition=Ready node --all --timeout=300s

echo "=== 6. show node allocatable ==="
kubectl get nodes
kubectl describe node ${CLUSTER}-worker | grep -iE 'Capacity:|Allocatable:|memory|systemReserved' | head -20

echo "=== DONE: cluster ready ==="
