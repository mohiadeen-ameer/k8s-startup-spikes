# When Everything Starts at Once: Beating Startup Spikes in Kubernetes

> *Cold starts, hot problems — a runnable pattern for flattening Kubernetes
> startup peaks without over-provisioning.*
>
> **Mohiadeen Ameer**

Most Kubernetes cost-optimization advice is about *steady state*: right-size
your requests, bin-pack your pods, buy spot. But a workload's resource demand is
not constant over its lifetime. A pod that idles at **2 GiB** can easily demand
**3.5 GiB** for the first minute while the JVM grows its heap, JIT-compiles hot
paths, builds indexes, and warms connection pools. The scheduler never sees that
peak — it places pods by their runtime request, and the moment several replicas
start *at once* (a rolling update, a scale-out, a node failure), the node's real
memory runs out and the kernel starts killing pods.

This post walks through the problem, why the usual fixes fall short, and a small
declarative pattern — **reserve the startup-peak delta with a placeholder pod,
then give it back** — that I reproduced end-to-end on a local `kind` cluster,
complete with real numbers.

---

## The problem: startup demand is a spike, not a plateau

A typical pod profile looks like this:

```mermaid
xychart-beta
    title "Pod memory over its lifetime"
    x-axis [0, 20, 40, 60, 80]
    y-axis "Memory (GiB)" 0 --> 4
    line [3.5, 3.5, 3.5, 2.0, 2.0]
```

During startup the pod needs **3.5 GiB**; once Ready it settles to **2 GiB**.
The delta — **1.5 GiB, or 75% of the request** — exists for only a few dozen
seconds, but it determines whether the pod survives its own boot.

The workloads that exhibit this are everywhere:

- **Java/JVM** — heap growth, class loading, JIT compilation.
- **Controllers** — syncing thousands of objects and building in-memory indexes.
- **Init containers** — schema migrations, cache warm-up, model loading.
- **ML/embedding services** — loading weights and building indices.

### Both of the obvious answers are wrong

| Strategy | What happens | Why it fails |
|----------|-------------|--------------|
| **Over-provision** for the peak | Startup is safe | After boot, **60–80%** of the reservation is idle — permanent waste and low utilization |
| **Under-provision** for steady state | Utilization stays high | A concurrent startup oversubscribes the node → **OOMKilled** (exit 137) and crash loops |

The goal is both at once: give every pod enough headroom to start cleanly, then
return that headroom to the cluster the moment the pod is Ready.

---

## Why the existing tools fall short

| Approach | What it gives | The catch |
|----------|---------------|-----------|
| **In-place pod resize** (K8s ≥ 1.33) | Adjust a running pod's quota without downtime | Too new for most clusters; JVM heap still tuned by hand |
| **Replace / tune the JDK** | Smaller peak, fewer long-running OOMs | Hard to push through a large org; Java-only |
| **Container live migration** (CRIU) | Restore a snapshot, skip init | Needs containerd ≥ 2.0 + CRIU everywhere; breaks on I/O and long-lived connections |

None of them reserves *exactly the startup delta* and then gives it back. That
gap is what the following pattern fills.

---

## The solution: reserve the delta, then release it

The idea is simple enough to describe in one sentence, but the details matter:

> Reserve only the **startup-peak delta** with a lightweight **placeholder
> pod**, bind the workload 1:1 to the placeholder's node, then delete the
> placeholder once the workload is **Ready** so a node autoscaler can
> consolidate.

```mermaid
flowchart TD
    A["Workload pod<br/>runtime request 2 GiB<br/>+ startup label + scheduling gate"] --> B["Resource Inflator"]
    B --> C["Resource placeholder pod<br/>requests the delta: 1.5 GiB"]
    C --> D["Co-locate 1:1 on a node<br/>(scheduler binding)"]
    D --> E["Lift the scheduling gate<br/>workload starts with headroom"]
    E --> F["Workload becomes Ready"]
    F --> G["Resource Deflator<br/>Queue &rarr; Evaluator &rarr; Evictor"]
    G --> H["Delete the placeholder<br/>capacity returned"]
    H --> I["Karpenter consolidates<br/>drain + delete empty nodes"]
```

The only thing a workload author changes is **declarative**:

```yaml
metadata:
  labels:
    resoglide.example.com/enabled: "true"
  annotations:
    resoglide.example.com/startup-resource: "memory=1536Mi,cpu=375m"
spec:
  schedulerName: resoglide
  schedulingGates:
    - name: resoglide.example.com/resource-ready
```

The pod keeps its **steady-state request** (`2 GiB`). The placeholder requests
the delta (`1.5 GiB`). Together they reserve exactly the startup peak on one
node — and nothing more.

### Inflator: reserving the peak

```mermaid
sequenceDiagram
    participant W as Workload pod
    participant I as Resource Inflator
    participant S as Scheduler
    participant P as Placeholder pod
    W->>W: created with startup label + scheduling gate
    Note over W: the gate holds the pod (not scheduled yet)
    I->>W: watch gated pod
    I->>P: create placeholder (delta request)
    S->>P: schedule placeholder onto a node
    P-->>I: Running on node N
    I->>S: bind workload 1:1 to node N
    I->>W: lift the scheduling gate
    W->>W: starts with its headroom already reserved
```

### Deflator: returning the capacity

```mermaid
sequenceDiagram
    participant W as Workload pod
    participant D as Resource Deflator
    participant P as Placeholder pod
    participant K as Karpenter
    W-->>D: Ready
    D->>D: settle window (20s) to avoid flapping
    D->>P: delete placeholder (PDB-aware)
    P-->>K: capacity freed
    K->>K: detect underutilized node
    K->>W: drain pods (respecting the PDB)
    K->>K: delete the empty node
```

The deflator is three stages — **Queue → Evaluator → Evictor**. The Evaluator
decides what to release while respecting Pod Disruption Budgets, so a concurrent
drain never starves a restarting pod.

### How many placeholders to keep

A replacement node is safe only when its reserved capacity covers the
worst-case simultaneous restart:

```
N_w · R_r  +  N_p · R_p   ≥   D · R_s
```

- `N_w` workload pods per node, `R_r` runtime request
- `N_p` placeholders, `R_p` placeholder request
- `D` PDB max disruption, `R_s` startup peak

Minimizing `N_p` (and therefore cost) points at four levers: raise pod density /
use larger nodes, tune the PDB, shrink the startup-to-runtime ratio, and
automate the release decision.

---

## The demo: OOM without it, clean start with it

I reproduced this locally with a two-replica workload whose container genuinely
allocates and touches **3.5 GiB** for 40 seconds, then releases it and reports
Ready. The cluster is `kind`, Kubernetes **v1.34.3**, with three workers capped
to **2 vCPU / 4 GiB** each (a `t2.medium`-class node) and `systemReserved`
aligned so the scheduler's allocatable matches the real cgroup limit.

| Parameter | Value |
|-----------|-------|
| Replicas | 2 |
| Runtime request | `500m` CPU / `2 GiB` memory |
| Startup peak | `3.5 GiB` (held 40 s) |
| Placeholder delta | `375m` / `1.5 GiB` (75%) |
| PodDisruptionBudget | `maxUnavailable: 1` |

### Baseline — no reservation

Two workers are cordoned so both replicas land on one 4 GiB node. Both start
their 3.5 GiB spike at once → **7 GiB demand on a 4 GiB node**:

| Result | Value |
|--------|-------|
| Replicas Ready | **0 / 2** |
| OOMKilled pods (exit 137) | **2** |
| Total restarts (150 s window) | **7** |

### With reservation

The placeholder reserves the 1.5 GiB delta on the same node as its workload, and
the two pairs spread across two workers (exactly the `2 × t2.medium` layout).

| Result | Value |
|--------|-------|
| Replicas Ready | **2 / 2** |
| OOMKilled pods | **0** |
| Total restarts | **0** |
| Node requests at startup | **3.5 GiB** (2 GiB workload + 1.5 GiB placeholder) |
| Node requests after release | **2 GiB** |

Once Ready, the deflator deletes both placeholders after the settle window, and
the two steady workloads (**4 GiB** total) fit on a single node — freeing the
second node for consolidation.

---

## Honest limitations

- **Karpenter consolidation** was demonstrated by direct node drain: Karpenter's
  KWOK provider compiles and boots locally, but its remaining AWS pricing /
  instance-type catalog calls need real credentials, so local provisioning was
  exercised on the real `kind` nodes.
- This is a **controller-level prototype**; a production version would add a
  mutating webhook for auto-injection and deeper PDB-aware eviction planning.
- The pattern helps most for workloads with a large, predictable startup delta
  (JVM, indexing, model loading).

---

## What this buys you

A small declarative change plus one controller turns the startup-peak mismatch
from an operational hazard into a scheduled, reversible event: pods start with
their headroom in place, the cluster tracks the workload's natural lifecycle,
and the peak never becomes a permanent reservation.

**References**

- [Kubernetes — Scheduling Gates](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-gates/)
- [Kubernetes — Pod Disruption Budgets](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/)
- [Karpenter](https://karpenter.sh) — just-in-time node provisioning & consolidation
- [CRIU](https://criu.org) — checkpoint/restore container live migration

*The full project — controller, manifests, demo workload, diagrams, and raw
measurements — is in this repository.*
