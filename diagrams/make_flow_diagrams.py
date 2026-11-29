"""Generate the detailed flow diagrams for the startup-spike deck."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "diagrams"))
os.makedirs(OUT, exist_ok=True)

NAVY = "#14213D"
BLUE = "#2563EB"
TEAL = "#0E7C7B"
GREEN = "#2A9D8F"
CORAL = "#E4572E"
INK = "#1F2937"
GRAY = "#6B7280"
LIGHT = "#F1F5F9"

plt.rcParams.update({"font.size": 12, "font.family": "DejaVu Sans",
                     "text.color": INK})


def _flow(filename, title, steps, title_color=BLUE):
    n = len(steps)
    fig_h = max(2.4, 0.95 * n + 0.7)
    fig, ax = plt.subplots(figsize=(8.6, fig_h))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, fig_h + 0.3)
    ax.axis("off")
    ax.text(5.0, fig_h + 0.05, title, ha="center", va="bottom",
            fontsize=14, fontweight="bold", color=NAVY)
    top = fig_h - 0.35
    box_h = 0.62
    gap = 0.26
    for i, step in enumerate(steps):
        y = top - i * (box_h + gap)
        box = FancyBboxPatch((1.0, y), 8.0, box_h, boxstyle="round,pad=0.06",
                             fc=LIGHT, ec=title_color, lw=1.4)
        ax.add_patch(box)
        ax.text(5.0, y + box_h / 2, step, ha="center", va="center",
                fontsize=11, color=INK)
        if i < n - 1:
            ax.annotate("", xy=(5.0, y - gap + 0.02), xytext=(5.0, y - 0.02),
                        arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=1.6))
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, filename), dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close()


_flow(
    "inflator-flow.png",
    "Resource Inflator \u2014 how a workload gets its startup headroom",
    [
        "Workload pod created with the startup label, delta annotation, and a scheduling gate",
        "The scheduling gate holds the pod \u2014 it is not scheduled yet",
        "The Inflator sees the gated pod and creates a resource-placeholder pod",
        "The placeholder requests the startup delta (peak \u2212 runtime) and lands on a node",
        "Once the placeholder is Running, the Inflator binds the workload 1:1 to that node and lifts the gate",
        "The workload starts on a node whose startup headroom is already reserved",
    ],
    title_color=BLUE,
)

_flow(
    "deflator-flow.png",
    "Resource Deflator \u2014 how the reserved capacity is returned",
    [
        "The workload pod becomes Ready (steady state reached)",
        "The Queue collects Ready workloads with their node and placeholder",
        "The Evaluator decides which placeholders to keep or release, respecting the PDB",
        "The Evictor deletes the chosen placeholders via the Kubernetes API",
        "Karpenter consolidates: drains underutilized nodes and deletes the empties",
        "Capacity returns to the cluster \u2014 lower cost, higher utilization",
    ],
    title_color=GREEN,
)

print("flow diagrams:", [f for f in os.listdir(OUT) if f.endswith("flow.png")])
