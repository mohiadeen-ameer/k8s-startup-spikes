"""Render the real kubectl evidence as dark 'terminal screenshot' PNGs for the deck.

The pod names and counts below are the actual values captured from the local
run (see evidence/). Regenerate with: .venv312/bin/python3 diagrams/make_screenshots.py
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "screenshots"))
os.makedirs(OUT, exist_ok=True)


def terminal(filename, title, lines):
    fig = plt.figure(figsize=(8.6, 4.4), facecolor="#1e1e1e")
    fig.text(0.02, 0.95, title, fontsize=11, color="#c9d1d9",
             family="monospace", va="top", ha="left", fontweight="bold")
    body = "\n".join(lines).replace("$", r"\$")
    fig.text(0.02, 0.86, body, fontsize=9.5, color="#a8e6a3",
             family="monospace", va="top", ha="left", linespacing=1.5)
    plt.savefig(os.path.join(OUT, filename), dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)


terminal(
    "baseline-oom.png",
    "baseline: no reservation  (2 replicas co-located on 1 x 4 GiB node)",
    [
        "$ kubectl get pods -o wide",
        "NAME                          READY  STATUS             RESTARTS  NODE",
        "springboot-app-...-4gwgk      0/1    Running            3         worker",
        "springboot-app-...-ljxhx      0/1    CrashLoopBackOff   4         worker",
        "",
        "reason=OOMKilled  exitCode=137   (both replicas; 7 restarts; 0/2 Ready)",
    ],
)

terminal(
    "resoglide-clean.png",
    "ResoGlide: placeholder reservation  (2 workloads + 2 placeholders, 1:1)",
    [
        "$ kubectl get pods -o wide",
        "NAME                                READY  STATUS   RESTARTS  NODE",
        "springboot-app-...-9sdcx            1/1    Running  0         worker2",
        "springboot-app-...-9sdcx-resoglide  1/1    Running  0         worker2",
        "springboot-app-...-xrzn5            1/1    Running  0         worker3",
        "springboot-app-...-xrzn5-resoglide  1/1    Running  0         worker3",
        "",
        "-> 2/2 Ready, 0 restarts, 1:1 co-located with placeholders",
    ],
)

terminal(
    "release.png",
    "ResoGlide: Deflator releases placeholders (after Ready + 20 s settle)",
    [
        "$ kubectl get pods",
        "NAME                          READY  STATUS    RESTARTS",
        "springboot-app-...-9sdcx      1/1    Running   0",
        "springboot-app-...-xrzn5      1/1    Running   0",
        "",
        "-> placeholders released; reserved capacity returned to the cluster",
    ],
)

print("screenshots:", sorted(os.listdir(OUT)))
