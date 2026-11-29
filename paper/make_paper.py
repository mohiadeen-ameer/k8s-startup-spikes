"""Build the startup-spike paper as a Word document (and export PDF).

Run with the DeepSeek Harness bundled Python (has python-docx).
"""
import os
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "paper", "Startup-Spikes-Paper.docx")

NAVY = RGBColor(0x14, 0x21, 0x3D)
BLUE = RGBColor(0x25, 0x63, 0xEB)
GRAY = RGBColor(0x6B, 0x72, 0x80)

TITLE = "When Everything Starts at Once:\nBeating Startup Spikes in Kubernetes"
AUTHOR = "Mohiadeen Ameer"


def style_run(r, size=11, bold=False, italic=False, color=None, name="Arial"):
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    r.font.name = name
    if color is not None:
        r.font.color.rgb = color


doc = Document()

# margins
for s in doc.sections:
    s.top_margin = Inches(0.9)
    s.bottom_margin = Inches(0.9)
    s.left_margin = Inches(1.0)
    s.right_margin = Inches(1.0)

# Title
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(TITLE)
style_run(r, size=22, bold=True, color=NAVY)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(AUTHOR)
style_run(r, size=13, color=BLUE)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("A reproducible pattern for reserving the startup-peak delta of a "
              "Kubernetes workload and returning it after readiness.")
style_run(r, size=10, italic=True, color=GRAY)

# Abstract
doc.add_heading("Abstract", level=1)
doc.add_paragraph(
    "A container's resource demand is not constant over its lifetime: during "
    "startup it frequently needs two to three times the memory it consumes in "
    "steady state. Sizing a pod for its peak wastes 60\u201380% of the "
    "reservation after startup, while sizing it for steady state risks "
    "OOMKilled pods whenever several replicas start concurrently. This paper "
    "describes a controller that reserves only the startup-peak delta through "
    "lightweight resource-placeholder pods, binds each workload one-to-one to "
    "its placeholder's node, and releases the reservation once the workload is "
    "Ready so that a node autoscaler (Karpenter) can consolidate the cluster. "
    "We reproduce the failure and the fix end-to-end on a local kind cluster "
    "and report the measurements."
)

# 1. Introduction
doc.add_heading("1. Introduction", level=1)
doc.add_paragraph(
    "Kubernetes schedules pods by the resource requests declared in their pod "
    "template. Those requests are static, but a pod's actual consumption is "
    "not. The startup phase runs one-time work \u2014 JVM heap growth and JIT "
    "compilation, index construction, connection-pool warm-up, and heavy init "
    "containers \u2014 so the startup demand is frequently two to three times "
    "the steady-state request, then falls back to a low, stable level."
)
doc.add_paragraph(
    "This mismatch forces operators to choose between two bad options. "
    "Over-provisioning (sizing for the peak) guarantees a clean start but "
    "leaves 60\u201380% of the reservation idle afterwards. Under-provisioning "
    "(sizing for steady state) keeps utilization high but allows concurrent "
    "starts to exhaust a node's memory and trigger OOM kills and crash loops. "
    "Neither satisfies the real requirement: enough headroom to start cleanly, "
    "returned to the cluster the moment startup ends."
)

# 2. Related work
doc.add_heading("2. Related Work", level=1)
rows = [
    ("Approach", "Limitation"),
    ("In-place pod resize (Kubernetes \u2265 1.33)", "Too new for most clusters; JVM heap still tuned manually"),
    ("Replace / tune the JDK", "Java-only; hard to roll out across a large organization"),
    ("Container live migration (CRIU)", "Needs containerd \u2265 2.0 and CRIU everywhere; breaks on I/O and long connections"),
]
t = doc.add_table(rows=len(rows), cols=2)
t.style = "Light Grid Accent 1"
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = t.cell(i, j)
        cell.text = ""
        r = cell.paragraphs[0].add_run(val)
        style_run(r, size=10, bold=(i == 0))
doc.add_paragraph(
    "None of these reserves exactly the startup delta and then returns it, "
    "which is the gap addressed here."
)

# 3. Design
doc.add_heading("3. Design", level=1)
doc.add_paragraph(
    "The system inserts a small add-on between the workloads and the node "
    "autoscaler. A workload author adds a label, an annotation naming the "
    "startup delta, and a scheduling gate to the pod template \u2014 no code "
    "changes. Two controller modules then run the lifecycle:"
)
doc.add_paragraph(
    "Resource Inflator. Watches gated pods carrying the startup label, creates "
    "a placeholder pod whose request equals the startup delta (peak minus "
    "runtime), binds the workload one-to-one to the placeholder's node through "
    "the scheduler binding API, and lifts the scheduling gate.",
    style="List Bullet",
)
doc.add_paragraph(
    "Resource Deflator. Watches Ready workloads and, after a settle window, "
    "deletes the placeholder so the reserved capacity returns to the cluster. "
    "A Queue\u2013Evaluator\u2013Evictor pipeline decides what to release while "
    "respecting Pod Disruption Budgets.",
    style="List Bullet",
)
doc.add_paragraph(
    "Karpenter. Provisions nodes while the peak is reserved and consolidates "
    "(drain plus delete) after release, always respecting PDBs."
)

# 4. The evaluator formula
doc.add_heading("4. The Evaluator Formula", level=1)
doc.add_paragraph(
    "A replacement node is safe only when its reserved capacity covers the "
    "worst-case simultaneous restart:"
)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("N_w \u00b7 R_r  +  N_p \u00b7 R_p   \u2265   D \u00b7 R_s")
style_run(r, size=14, bold=True, color=NAVY)
doc.add_paragraph(
    "where N_w is the number of workload pods per node, R_r the runtime request, "
    "N_p the number of placeholders, R_p the placeholder request, D the PDB "
    "maximum disruption, and R_s the startup peak. Minimizing N_p points to "
    "raising per-node density or node size, tuning the PDB, shrinking the "
    "startup-to-runtime ratio, and automating the release decision."
)

# 5. Evaluation
doc.add_heading("5. Evaluation", level=1)
doc.add_paragraph(
    "The experiment uses a two-replica workload whose container allocates and "
    "touches 3.5 GiB for 40 seconds, then releases it and reports Ready. The "
    "cluster is kind (Kubernetes v1.34.3) with three workers capped to 2 vCPU "
    "and 4 GiB each, and systemReserved aligned so the scheduler's allocatable "
    "matches the real cgroup limit."
)
rows = [
    ("Metric", "Baseline (no reservation)", "Reservation"),
    ("Replicas Ready", "0 / 2", "2 / 2"),
    ("OOMKilled pods (exit 137)", "2", "0"),
    ("Total restarts (150 s window)", "7", "0"),
    ("Node requests at startup", "\u2014", "3.5 GiB (2 GiB + 1.5 GiB placeholder)"),
    ("Node requests after release", "\u2014", "2 GiB"),
]
t = doc.add_table(rows=len(rows), cols=3)
t.style = "Light Grid Accent 1"
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = t.cell(i, j)
        cell.text = ""
        r = cell.paragraphs[0].add_run(val)
        style_run(r, size=10, bold=(i == 0))
doc.add_paragraph(
    "Without reservation, both replicas are co-located on one 4 GiB node and "
    "both are OOMKilled during the simultaneous 3.5 GiB spikes (seven restarts "
    "total, zero Ready). With reservation, one placeholder per workload "
    "reserves the 1.5 GiB delta on the same node; both workloads become Ready "
    "with zero restarts. After the placeholders are released, the two steady "
    "workloads (4 GiB total) fit on a single node, freeing the second node for "
    "consolidation."
)

# 6. Limitations and future work
doc.add_heading("6. Limitations and Future Work", level=1)
doc.add_paragraph(
    "Karpenter consolidation is demonstrated by direct node drain: the KWOK "
    "provider compiles and boots locally, but its AWS pricing and instance-type "
    "catalog calls require real credentials. The prototype uses an explicit "
    "controller; a production version would add a mutating webhook for "
    "auto-injection and deeper PDB-aware eviction planning. The pattern is most "
    "effective for workloads with a large, predictable startup delta."
)

# References
doc.add_heading("References", level=1)
for ref in [
    "Kubernetes documentation \u2014 Scheduling Gates. https://kubernetes.io/docs/concepts/scheduling-eviction/pod-scheduling-gates/",
    "Kubernetes documentation \u2014 Pod Disruption Budgets. https://kubernetes.io/docs/concepts/workloads/pods/disruptions/",
    "Karpenter \u2014 just-in-time node provisioning and consolidation. https://karpenter.sh",
    "CRIU \u2014 checkpoint/restore container live migration. https://criu.org",
]:
    p = doc.add_paragraph(ref)
    p.paragraph_format.space_after = Pt(4)
    for r in p.runs:
        style_run(r, size=9, color=GRAY)

doc.save(OUT)
print("saved", OUT)
