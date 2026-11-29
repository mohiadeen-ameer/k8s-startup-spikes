# Startup-spike resource reservation — local demo results

## Environment
- `kind` cluster, Kubernetes **v1.34.3**, 1 control-plane + 3 workers.
- Each worker capped to **2 vCPU / 4 GiB** (`docker update --memory=4g`); kubelet
  `systemReserved: memory=9Gi,cpu=8` makes the scheduler's allocatable
  (**~4.6 GiB**) match the real cgroup limit.
- Demo workload: 2 replicas. Steady-state request **500m CPU / 2 GiB memory**;
  startup spike **3.5 GiB** (held 40 s); placeholder delta **375m / 1.5 GiB (75%)**.
- PodDisruptionBudget: `maxUnavailable: 1`.
- Karpenter KWOK provider: built from source (see `karpenter/`); local
  consolidation exercised via node drain.

## Experiment A — baseline (no reservation, co-located startup)
- 2 replicas forced onto one 4 GiB node (2 workers cordoned).
- Both pods OOMKilled during the simultaneous 3.5 GiB spikes (exit 137), then
  crash-loop.

  | pod | restarts @150s | last exit | reason |
  |-----|----------------|-----------|--------|
  | springboot-app-…-4gwgk | 3 | 137 | OOMKilled |
  | springboot-app-…-ljxhx | 4 | 137 | OOMKilled |

- Total restarts: **7**. **0/2 Ready**.

## Experiment B — ResoGlide (placeholder reservation)
- 2 workload pods + 2 placeholder pods (1.5 GiB each), bound 1:1 and spread
  across two workers (1 workload + 1 placeholder per node — the deck's
  "2 × t2.medium" layout).
- Both workloads became Ready with **0 restarts** (no OOM).
- Deflator released both placeholders after the 20 s settle window.
- Post-release node requests: **2098 MiB (~2 GiB) per node**.

## Consolidation
- During the reserved startup, a node carries 2 GiB (workload) + 1.5 GiB
  (placeholder) = **3.5 GiB** of requests.
- After release, the two steady workloads (**4 GiB** total) fit on a single
  4 GiB node — the consolidation step Karpenter automates (drain + delete).
- Draining a node re-triggers the reservation flow: the controller created a
  fresh placeholder and re-bound the rescheduled pod safely (see
  `evidence/consolidation-*.txt` and `evidence/controller.log`).
