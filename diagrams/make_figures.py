"""Generate publication figures for the startup-spike paper, deck, and blog."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "diagrams"))
os.makedirs(OUT, exist_ok=True)

# Fresh palette: slate + electric blue + coral/teal accents
NAVY = "#14213D"
BLUE = "#2563EB"
TEAL = "#0E7C7B"
CORAL = "#E4572E"
AMBER = "#F4A261"
GREEN = "#2A9D8F"
INK = "#1F2937"
GRAY = "#6B7280"
LIGHT = "#F1F5F9"

plt.rcParams.update({"font.size": 12, "font.family": "DejaVu Sans",
                     "axes.edgecolor": GRAY, "axes.labelcolor": INK,
                     "text.color": INK, "xtick.color": GRAY, "ytick.color": GRAY})


def architecture():
    fig, ax = plt.subplots(figsize=(10, 6.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 8)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec=GRAY):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                           fc=fc, ec=ec, lw=1.4)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=10.5, fontweight="bold", color=INK)

    def arrow(x1, y1, x2, y2):
        a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                            mutation_scale=16, lw=1.6, color=GRAY)
        ax.add_patch(a)

    box(0.3, 6.3, 9.4, 1.3, "Application workloads (Java / .NET / Node.js / ML)\n"
                             "runtime request = 2 GiB  \u00b7  startup peak = 3.5 GiB\n"
                             "one label declares the startup-resource delta", "#DBEAFE")
    box(0.3, 3.7, 9.4, 1.9, "", "#D1FAE5")
    ax.text(5.0, 5.45, "ResoGlide add-on", ha="center", va="center",
            fontsize=12, fontweight="bold", color=TEAL)
    box(0.7, 3.9, 4.2, 1.3, "Resource Inflator\ncreate placeholder pod\n(delta = peak \u2212 runtime)\nthen bind 1:1 + lift gate", "#A7F3D0", TEAL)
    box(5.1, 3.9, 4.2, 1.3, "Resource Deflator\nwatch Ready pods \u2192\nrelease placeholder pods\n(settle window + PDB)", "#A7F3D0", TEAL)
    box(0.3, 1.5, 9.4, 1.5, "Karpenter\nprovision nodes during the startup spike \u00b7 consolidate (drain + delete) after release", "#FEF3C7")

    arrow(5.0, 6.3, 5.0, 5.75)
    arrow(5.0, 3.7, 5.0, 3.05)

    ax.set_title("ResoGlide architecture (local reproduction)", fontsize=14,
                 fontweight="bold", color=NAVY, pad=12)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "architecture.png"), dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close()


def restarts():
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    labels = ["Baseline\n(no reservation)", "ResoGlide\n(placeholder reservation)"]
    oom = [2, 0]
    restarts = [7, 0]
    x = range(len(labels))
    b1 = ax.bar([i - 0.18 for i in x], oom, width=0.36, label="OOMKilled pods",
                color=CORAL)
    b2 = ax.bar([i + 0.18 for i in x], restarts, width=0.36, label="Total restarts",
                color=BLUE)
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.08,
                str(int(b.get_height())), ha="center", va="bottom", fontsize=12,
                fontweight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Count (2 replicas, 150 s window)")
    ax.set_title("Startup OOM: baseline vs ResoGlide", fontweight="bold", color=NAVY)
    ax.legend(frameon=False)
    ax.set_ylim(0, 9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "results-restarts.png"), dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close()


def utilization():
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    labels = ["During startup\n(with placeholders)", "Steady state\n(placeholders released)"]
    vals = [3584, 2048]
    bars = ax.bar(labels, vals, width=0.5, color=[AMBER, GREEN])
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 40,
                f"{v} MiB", ha="center", va="bottom", fontsize=12, fontweight="bold")
    ax.set_ylabel("Allocated requests (MiB) on a node")
    ax.set_title("Node memory requests before vs after release", fontweight="bold",
                 color=NAVY)
    ax.set_ylim(0, 4200)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "node-utilization.png"), dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close()


def startup_peak():
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    t = list(range(0, 90))
    mem = [3584 if x < 40 else 2048 for x in t]
    ax.plot(t, mem, lw=2.5, color=BLUE)
    ax.axhline(3584, ls="--", lw=1, color=CORAL)
    ax.axhline(2048, ls="--", lw=1, color=GREEN)
    ax.text(42, 3660, "startup spike = 3.5 GiB", color=CORAL, fontsize=11)
    ax.text(42, 1880, "steady request = 2 GiB", color=GREEN, fontsize=11)
    ax.fill_between(t, mem, 0, alpha=0.12, color=BLUE)
    ax.annotate("the delta the scheduler\nnever sees", xy=(40, 3584), xytext=(56, 3000),
                fontsize=10, color=INK,
                arrowprops=dict(arrowstyle="-|>", color=GRAY))
    ax.set_xlabel("time (s)")
    ax.set_ylabel("memory (MiB)")
    ax.set_ylim(0, 4200)
    ax.set_title("Startup-spike memory profile of the demo workload",
                 fontweight="bold", color=NAVY)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "startup-peak.png"), dpi=160, bbox_inches="tight",
                facecolor="white")
    plt.close()


if __name__ == "__main__":
    architecture()
    restarts()
    utilization()
    startup_peak()
    print("figures written to", OUT)
    print([f for f in os.listdir(OUT) if f.endswith(".png")])
