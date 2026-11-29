# Clean English version of the talk

> **Source:** *"From Bottleneck to Breakthrough — Conquering Application Startup
> Peaks in Kubernetes"* (Mandarin, ~31 min). Speakers: Rentian Zhou (CloudPilot
> AI) and Xi He (Alibaba Cloud). This is a clean English rendering of the talk's
> content, not a word-for-word translation. The verbatim Mandarin transcription
> is in `transcript-original.txt`.

## The problem: startup demand far exceeds runtime demand

The talk opens with a shared challenge across cloud-native teams: **a pod needs
far more resources at startup than at runtime**. A typical profile shows the
startup phase requiring roughly **3× the steady-state resources**, after which
usage falls back to a low, stable level.

This pattern is common, not exotic:

- **Controllers** that synchronize many objects and build in-memory indexes on boot.
- **Java applications** doing JVM warm-up — heap growth, class loading, JIT compilation.
- **Containers** pulling extra images or data during startup.
- **Init containers** with complex initialization scripts that spike CPU.

## The two extremes — and why both fail

There are only two ways to declare a pod's request, and both are wrong:

1. **Over-provision** for the peak. Startup never starves, but once the workload
   stabilizes, **60–80% of the reservation is wasted** and cluster utilization
   stays low.
2. **Under-provision** for the runtime need. Utilization stays high, but startup
   speed and stability drop sharply — several co-located pods starting together
   can exhaust the node and freeze it.

The desired behavior is clear: give the pod enough to start smoothly, and after
startup, **return the extra capacity to the cluster**.

## Why existing approaches fall short

- **In-place resize (Kubernetes 1.33, beta).** Conceptually the best — adjust a
  running pod's quota without downtime. But it is too new; most users and
  public-cloud providers cannot upgrade to 1.33 yet.
- **Replace / tune the JDK.** Works for JVM workloads, but is very hard to push
  through a large organization.
- **Container live migration (CRIU checkpoint/restore).** Snapshot a Ready pod
  and start later replicas from the snapshot. It requires Kubernetes ≥ 1.30,
  containerd ≥ 2.0, and CRIU on every node; it fails on Java workloads with I/O
  or long-lived connections and carries data-consistency risks. Still
  experimental.

## The solution: reserve the delta, then release it

The add-on has three layers:

1. **Workload layer** — applications only add a "startup label" declaring their
   startup peak; no code changes. Workloads keep their steady-state requests.
2. **Add-on layer** — two modules:
   - **Resource Inflator:** a webhook injects a UID label and a scheduling gate
     into the workload pod; a controller creates a **resource-placeholder pod**
     whose request equals the startup delta (startup label minus the pod's own
     runtime request), with a required pod affinity binding it 1:1 to the
     workload so they are scheduled to the same node as a group.
   - **Resource Deflator:** three sub-modules — a Queue, an Evaluator, and an
     Evictor. Once workload pods are Ready, the Evaluator computes which
     placeholders to remove or keep (respecting Pod Disruption Budgets), and the
     Evictor performs the removal.
3. **Karpenter** — provisions new nodes when the reservation makes pods pending,
   and consolidates (drain + delete) after release, always respecting PDBs.

## The evaluator's formula

The new-node resource demand equals `N_w · R_r + N_p · R_p` (workload pods ×
runtime request, plus placeholder pods × placeholder request). This must at
least satisfy the PDB-allowed maximum disruptions × runtime request. Minimizing
the number of placeholder pods `N_p` leads to four strategies: raise per-node
pod density / use larger nodes, tune the PDB disruption allowance, reduce the
startup-to-runtime ratio, and automate the release decision.

## Demo walkthrough

A two-replica workload (500m CPU / 2 GiB memory each; placeholder = 75% of the
pod) is created with a PDB. The webhook labels the pods and adds scheduling
gates; placeholder pods reserve the delta with a required affinity. Four pending
pods trigger Karpenter to create two `t2.medium` nodes (2 vCPU / 4 GiB), each
holding one workload + one placeholder. Once pods are Ready, the controller
releases the placeholders, and Karpenter consolidates the two small nodes into a
single larger node, keeping the workloads' runtime requests unchanged.

## CloudPilot AI and the Karpenter community

CloudPilot AI offers a managed Karpenter service with intelligent node
selection, 45-minute spot-interruption notice, price-aware scheduling, and
cluster-cost monitoring. The talk closes with the Karpenter community (AWS and
Alibaba Cloud providers, with Azure/GCP in progress) and invites participation.
