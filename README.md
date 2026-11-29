# Startup-peak resource reservation for Kubernetes

**When Everything Starts at Once: Beating Startup Spikes in Kubernetes**

> *Cold starts, hot problems — a runnable pattern for flattening Kubernetes
> startup peaks without over-provisioning.*
>
> **Mohiadeen Ameer**

A pod's resource demand is not constant over its lifetime. During startup a
container does one-time work — JVM heap growth and JIT compilation, index
construction, connection-pool warm-up, and heavy init containers — so its
startup demand is frequently **2–3× the steady-state request**. This
repository contains a runnable add-on (codename **ResoGlide**) that reserves
only the *startup-peak delta* with lightweight **resource-placeholder pods**,
binds each workload 1:1 to its placeholder's node, and releases the reservation
once the workload is `Ready` so a node autoscaler
([Karpenter](https://karpenter.sh)) can consolidate the cluster.

Everything here was reproduced end-to-end on a local `kind` cluster, with real
numbers, plus a paper, a slide deck, and a technical blog post.

---

## The problem

- **Over-provisioning** (size for the peak) wastes **60–80%** of the reservation
  after startup.
- **Under-provisioning** (size for steady state) risks `OOMKilled` pods and slow
  starts when several replicas start concurrently (rolling update, scale-out,
  node failure).

## The solution

ResoGlide adds two controllers between the workloads and Karpenter:

| Component | Responsibility |
|-----------|----------------|
| **Resource Inflator** | Watches gated pods carrying the startup label, creates a placeholder pod that reserves the startup-peak delta, binds the workload 1:1 to the placeholder's node, then lifts the scheduling gate. |
| **Resource Deflator** | Watches `Ready` workloads and, after a settle window, deletes the placeholder so the reserved capacity returns to the cluster. |
| **Karpenter** | Provisions extra nodes while the peak is reserved, and consolidates (drain + delete) after release. |

The only change a workload author makes is declarative:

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

## Repository layout

```
controller/resoglide.py            # the ResoGlide reconciler (Inflator + Deflator)
controller/requirements.txt        # kubernetes client
demo/app.py                        # workload with a real startup memory spike
demo/Dockerfile
manifests/
  springboot-baseline.yaml         # workload WITHOUT reservation (reproduces OOM)
  springboot-resoglide.yaml        # workload WITH reservation + PDB
scripts/
  setup-cluster.sh                 # wipe + recreate the kind cluster from scratch
  run-baseline.sh                  # reproduce the OOM failure
  run-resoglide.sh                 # reproduce the fix
  run-consolidation.sh             # consolidation (drain) demonstration
diagrams/                          # figure/flow/screenshot generators + PNGs
screenshots/                       # terminal evidence as images
evidence/                          # raw kubectl + controller output
paper/                             # Startup-Spikes-Paper.docx / .pdf + generator
ppt/                               # deck generator
BLOG.md                            # technical blog post (Markdown + Mermaid)
Startup-Spikes-Presentation.pptx   # the deck (16 slides) + .pdf
audio/                             # talk transcription (original + English)
RESULTS.md                         # raw measurements
kind-config.yaml                   # cluster definition
```

## Local reproduction

Prerequisites: Docker + `kind` + `kubectl` (run on macOS, arm64), and Python
3.12 with the `kubernetes` client.

```bash
# 1. wipe and recreate the cluster (caps workers to 2 vCPU / 4 GiB,
#    aligns kubelet systemReserved so allocatable matches the real cgroup limit)
./scripts/setup-cluster.sh

# 2. build and load the demo image
DOCKER_BUILDKIT=0 docker build -t startup-peak-demo:latest demo/
kind load docker-image startup-peak-demo:latest --name startup-spikes

# 3. run the controller (long-lived)
KUBECONFIG="$PWD/kubeconfig.yaml" python controller/resoglide.py

# 4. reproduce the failure (baseline)
./scripts/run-baseline.sh      # -> OOMKilled (exit 137), 0/2 Ready

# 5. reproduce the fix (ResoGlide)
./scripts/run-resoglide.sh     # -> 2/2 Ready, 0 restarts, placeholders released

# 6. consolidation
./scripts/run-consolidation.sh
```

## Measured results

| Metric | Baseline (no reservation) | ResoGlide (reservation) |
|--------|---------------------------|-------------------------|
| Replicas `Ready` | 0 / 2 | 2 / 2 |
| `OOMKilled` pods (exit 137) | 2 | 0 |
| Total restarts (150 s) | 7 | 0 |
| Node requests at startup | — | 3.5 GiB (2 GiB workload + 1.5 GiB placeholder) |
| Node requests after release | — | 2 GiB |

See [`RESULTS.md`](RESULTS.md) for the full run and the raw evidence in
[`evidence/`](evidence/).

## A note on Karpenter

Karpenter's KWOK provider was built from source (see `karpenter/`) and KWOK's
fake kubelet is available in the cluster. The provider compiles and boots, but
its remaining AWS dependencies (pricing API, EC2 `DescribeInstanceTypes`
instance-type catalog, SSM) require AWS credentials, so local node provisioning
was exercised on the real `kind` nodes and consolidation was demonstrated by
node drain — the operation Karpenter automates.

## Paper, slides, and blog

- **Paper:** [`paper/Startup-Spikes-Paper.docx`](paper/Startup-Spikes-Paper.docx) / [`.pdf`](paper/Startup-Spikes-Paper.pdf)
- **Slides:** [`Startup-Spikes-Presentation.pptx`](Startup-Spikes-Presentation.pptx) / [`.pdf`](Startup-Spikes-Presentation.pdf)
- **Blog post:** [`BLOG.md`](BLOG.md) — technical write-up with Mermaid diagrams
- **Talk (clean English):** [`audio/talk-english.md`](audio/talk-english.md)
