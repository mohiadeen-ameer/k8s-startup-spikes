"""Fresh startup-spike deck — new title, author, style, font, and wording.

Build with the DeepSeek Harness bundled Python (has python-pptx).
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DIAG = os.path.join(ROOT, "diagrams")
SHOT = os.path.join(ROOT, "screenshots")
OUT = os.path.join(ROOT, "Startup-Spikes-Presentation.pptx")

# ---- fresh palette: slate + electric blue + coral/teal accents ----
NAVY = RGBColor(0x14, 0x21, 0x3D)
BLUE = RGBColor(0x25, 0x63, 0xEB)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
CORAL = RGBColor(0xE4, 0x57, 0x2E)
AMBER = RGBColor(0xF4, 0xA2, 0x61)
GREEN = RGBColor(0x2A, 0x9D, 0x8F)
INK = RGBColor(0x1F, 0x29, 0x37)
GRAY = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)

FONT = "Avenir Next"
MONO = "Menlo"

TITLE = "When Everything Starts at Once"
SUBTITLE = "Beating Startup Spikes in Kubernetes"
TAGLINE = "Cold starts, hot problems \u2014 flattening Kubernetes startup peaks"
AUTHOR = "Mohiadeen Ameer"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


def add_text(s, x, y, w, h, text, size, color=INK, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, font=FONT, italic=False, line_spacing=1.0):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
        r.font.name = font
    return tb


def rect(s, x, y, w, h, fill=None, line=None, line_w=None):
    shp = s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w or 1.0)
    shp.shadow.inherit = False
    return shp


def title_bar(s, text, kicker=None, accent=BLUE):
    rect(s, 0, 0, 13.333, 1.15, fill=NAVY)
    if kicker:
        add_text(s, 0.55, 0.14, 12.2, 0.3, kicker.upper(), 11, accent, bold=True)
        add_text(s, 0.55, 0.42, 12.2, 0.7, text, 26, WHITE, bold=True)
    else:
        add_text(s, 0.55, 0.28, 12.2, 0.7, text, 27, WHITE, bold=True)
    rect(s, 0.57, 1.13, 2.0, 0.045, fill=accent)


def bullets(s, x, y, w, h, items, size=16, gap=9, accent=BLUE):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        if isinstance(item, tuple):
            lead, rest = item
            r = p.add_run(); r.text = "\u25b8  "
            r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = accent; r.font.name = FONT
            r = p.add_run(); r.text = lead
            r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = NAVY; r.font.name = FONT
            r = p.add_run(); r.text = rest
            r.font.size = Pt(size); r.font.color.rgb = INK; r.font.name = FONT
        else:
            r = p.add_run(); r.text = "\u25b8  " + item
            r.font.size = Pt(size); r.font.color.rgb = INK; r.font.name = FONT
    return tb


def picture(s, path, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return s.shapes.add_picture(path, Inches(x), Inches(y), **kw)


def footer(s, idx):
    add_text(s, 0.55, 7.12, 9, 0.3, SUBTITLE, 9, GRAY)
    add_text(s, 12.4, 7.12, 0.6, 0.3, str(idx), 10, GRAY, align=PP_ALIGN.RIGHT)


def table(s, x, y, w, rows, col_widths, header_fill=NAVY, header_color=WHITE):
    tbl = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                             Inches(w), Inches(0.44 * len(rows))).table
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i, j)
            cell.margin_top = Pt(4); cell.margin_bottom = Pt(4)
            cell.margin_left = Pt(8); cell.margin_right = Pt(8)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run(); r.text = val; r.font.name = FONT; r.font.size = Pt(13)
            if i == 0:
                r.font.bold = True; r.font.color.rgb = header_color
                cell.fill.solid(); cell.fill.fore_color.rgb = header_fill
            else:
                r.font.color.rgb = INK
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT if i % 2 == 0 else WHITE
    return tbl


# =============================================================== 1. title
s = slide()
rect(s, 0, 0, 13.333, 7.5, fill=NAVY)
rect(s, 0, 0, 13.333, 0.18, fill=BLUE)
add_text(s, 0.9, 2.05, 11.5, 1.9, TITLE, 44, WHITE, bold=True)
add_text(s, 0.9, 2.95, 11.5, 0.9, SUBTITLE, 30, BLUE, bold=True)
add_text(s, 0.9, 4.05, 11.5, 0.5, TAGLINE, 18, RGBColor(0xBF, 0xD8, 0xF5), italic=True)
rect(s, 0.95, 4.7, 2.6, 0.05, fill=CORAL)
add_text(s, 0.9, 5.35, 11.5, 0.6, AUTHOR, 20, WHITE, bold=True)
add_text(s, 0.9, 6.6, 11.5, 0.4, "A reproducible Kubernetes demo \u00b7 paper \u00b7 blog", 13, GRAY)

# =============================================================== 2. problem
s = slide()
title_bar(s, "Startup demand is a spike, not a plateau", "The problem")
bullets(s, 0.55, 1.5, 6.0, 5.0, [
    ("One-time boot work. ", "JVM heap growth and JIT, controller index "
     "construction, connection-pool warm-up, and init containers all run only at startup."),
    ("The demo app needs 3.5 GiB to start ", "but only 2 GiB once running \u2014 a 75% spike."),
    ("The scheduler never sees the peak. ", "It places pods by runtime request, so "
     "several pods starting together oversubscribe a node."),
], size=16)
picture(s, os.path.join(DIAG, "startup-peak.png"), 6.8, 1.7, w=6.1)
add_text(s, 6.8, 6.55, 6.1, 0.4, "Startup-spike memory profile of the demo workload",
         12, GRAY, align=PP_ALIGN.CENTER, italic=True)
footer(s, 2)

# =============================================================== 3. over/under
s = slide()
title_bar(s, "Sizing for the peak or for steady state both fail", "The problem")
bullets(s, 0.55, 1.6, 12.2, 2.7, [
    ("Over-provisioning. ", "Reserve the peak. Startup is safe, but after the workload "
     "stabilizes, 60\u201380% of the reservation is idle \u2014 pure waste."),
    ("Under-provisioning. ", "Reserve close to runtime. Utilization stays high, but a "
     "concurrent startup exhausts the node and OOM-kills or freezes the pods."),
], size=17, accent=CORAL)
rect(s, 0.55, 4.35, 12.2, 2.0, fill=LIGHT)
add_text(s, 0.8, 4.55, 11.8, 0.4, "THE GOAL", 14, TEAL, bold=True)
bullets(s, 0.8, 5.0, 11.6, 1.3, [
    ("Give every pod enough headroom to start cleanly, ", "then return that headroom "
     "to the cluster the moment the pod is Ready."),
], size=17, accent=TEAL)
footer(s, 3)

# =============================================================== 4. related
s = slide()
title_bar(s, "Existing approaches leave a gap", "Related work")
rows = [
    ("Approach", "What it gives", "Why it falls short"),
    ("In-place pod resize", "Adjust a running pod's quota without downtime", "Needs Kubernetes \u2265 1.33; JVM heap still tuned by hand"),
    ("Replace / tune the JDK", "Smaller peak; avoids long-running OOM", "Java-only; hard to push through a large org"),
    ("Live migration (CRIU)", "Restore a snapshot, skip initialization", "Experimental; needs containerd 2.0 + CRIU; breaks on I/O and long connections"),
]
table(s, 0.55, 1.55, 12.2, rows, [3.3, 4.2, 4.7])
bullets(s, 0.55, 4.5, 12.2, 2.0, [
    ("None of these ", "reserves exactly the startup delta and then gives it back \u2014 "
     "that is the gap this project fills."),
], size=16)
footer(s, 4)

# =============================================================== 5. architecture
s = slide()
title_bar(s, "A three-layer architecture", "Design", accent=TEAL)
picture(s, os.path.join(DIAG, "architecture.png"), 1.5, 1.4, w=10.4)
add_text(s, 1.5, 6.6, 10.4, 0.4,
         "Workloads \u2192 the controller (inflate / deflate) \u2192 Karpenter (provision / consolidate)",
         12, GRAY, align=PP_ALIGN.CENTER, italic=True)
footer(s, 5)

# =============================================================== 6. inflator
s = slide()
title_bar(s, "Reserving the spike: the inflator", "Design \u2014 inflator")
picture(s, os.path.join(DIAG, "inflator-flow.png"), 0.55, 1.45, w=6.6)
bullets(s, 7.35, 1.6, 5.5, 4.8, [
    ("Declarative only. ", "A label, an annotation, and a scheduling gate in the pod "
     "template \u2014 no code changes."),
    ("Placeholder pod. ", "A tiny sleep container whose request equals the startup "
     "delta (peak \u2212 runtime)."),
    ("1:1 binding. ", "The workload is pinned to its placeholder's node, then the gate "
     "lifts so it can start."),
], size=15)
footer(s, 6)

# =============================================================== 7. deflator
s = slide()
title_bar(s, "Returning the capacity: the deflator", "Design \u2014 deflator", accent=GREEN)
picture(s, os.path.join(DIAG, "deflator-flow.png"), 0.55, 1.45, w=6.6)
bullets(s, 7.35, 1.6, 5.5, 4.8, [
    ("Queue \u2192 Evaluator \u2192 Evictor. ", "Three stages decide what to release."),
    ("PDB-aware. ", "The evaluator keeps enough placeholders so a concurrent drain "
     "never starves a restarting pod."),
    ("Safety-first. ", "Only Ready workloads trigger a release; a settle window avoids flapping."),
], size=15, accent=GREEN)
footer(s, 7)

# =============================================================== 8. karpenter
s = slide()
title_bar(s, "Karpenter closes the loop", "Design \u2014 node autoscaling", accent=AMBER)
bullets(s, 0.55, 1.6, 12.2, 4.6, [
    ("Provision. ", "When the placeholders make pods pending, Karpenter adds nodes "
     "sized for the startup spike."),
    ("Consolidate. ", "After the deflator releases placeholders, Karpenter drains "
     "underutilized nodes into fewer, larger ones and deletes the empties."),
    ("PDB respected at every step. ", "Both the deflator and Karpenter bound how many "
     "pods can be disrupted at once, so migration is smooth and lossless."),
    ("Net effect. ", "The cluster tracks the workload's natural lifecycle with zero "
     "manual intervention."),
], size=17, accent=AMBER)
footer(s, 8)

# =============================================================== 9. formula
s = slide()
title_bar(s, "How many placeholders to keep", "Design \u2014 the evaluator formula")
add_text(s, 0.55, 1.5, 12.2, 0.6, "A replacement node is safe only when its reserved capacity "
         "covers the worst-case simultaneous restart:", 16, INK)
rect(s, 2.1, 2.1, 9.1, 0.9, fill=LIGHT)
add_text(s, 2.1, 2.25, 9.1, 0.6, "N_w \u00b7 R_r  +  N_p \u00b7 R_p   \u2265   D \u00b7 R_s", 24, NAVY,
         bold=True, align=PP_ALIGN.CENTER)
add_text(s, 0.55, 3.1, 12.2, 0.5,
         "N_w = workload pods / node    R_r = runtime request    N_p = placeholders    "
         "R_p = placeholder request    D = PDB max disruption    R_s = startup spike",
         13, GRAY)
rows = [
    ("Strategy", "Mechanism", "Trade-off"),
    ("1. Raise pod density or node size", "Increase N_w", "Higher per-node demand"),
    ("2. Tune the PDB", "Reduce D", "Less disruption tolerance"),
    ("3. Shrink the startup/runtime ratio", "Reduce R_s / R_r", "Needs app-side work"),
    ("4. Automate the decision", "Controller-driven", "Depends on controller stability"),
]
table(s, 0.55, 3.75, 12.2, rows, [4.4, 3.2, 4.6])
footer(s, 9)

# =============================================================== 10. two phases
s = slide()
title_bar(s, "A workload passes through two phases", "Lifecycle")
rect(s, 0.55, 1.6, 5.95, 3.6, fill=LIGHT, line=BLUE)
add_text(s, 0.8, 1.8, 5.4, 0.5, "STARTUP PHASE", 16, BLUE, bold=True)
bullets(s, 0.8, 2.35, 5.4, 2.6, [
    "A scheduling gate holds the pod.",
    "The inflator reserves the delta with a placeholder pod.",
    "The workload is bound 1:1 to the placeholder's node, then the gate lifts.",
    "The pod starts with its headroom already in place.",
], size=14)
rect(s, 6.85, 1.6, 5.95, 3.6, fill=LIGHT, line=GREEN)
add_text(s, 7.1, 1.8, 5.4, 0.5, "POST-READY CONSOLIDATION PHASE", 16, GREEN, bold=True)
bullets(s, 7.1, 2.35, 5.4, 2.6, [
    "The deflator releases placeholders per the formula.",
    "Karpenter drains underutilized nodes and deletes the empties.",
    "Capacity returns to the cluster \u2014 lower cost, higher utilization.",
], size=14, accent=GREEN)
footer(s, 10)

# =============================================================== 11. demo setup
s = slide()
title_bar(s, "Demo \u2014 workload and disruption budget", "Step by step")
bullets(s, 0.55, 1.6, 6.2, 4.6, [
    ("Workload. ", "2 replicas; each requests 500m CPU / 2 GiB memory."),
    ("Startup spike. ", "Each pod needs 3.5 GiB for 40 s, then settles to 2 GiB."),
    ("Placeholder delta. ", "75% of the request \u2014 375m CPU / 1.5 GiB memory."),
    ("PodDisruptionBudget. ", "maxUnavailable: 1, to bound Karpenter's disruption rate."),
], size=16)
rect(s, 7.05, 1.6, 5.7, 3.6, fill=NAVY)
add_text(s, 7.25, 1.75, 5.3, 3.3,
         'replicas: 2\nresources:\n  requests:\n    cpu: 500m\n    memory: 2Gi\nstartup spike: 3.5 GiB\nplaceholder: 375m / 1.5 GiB\npdb: maxUnavailable 1',
         14, WHITE, font=MONO)
footer(s, 11)

# =============================================================== 12. baseline
s = slide()
title_bar(s, "Demo \u2014 baseline: co-located startup OOMs", "Step by step", accent=CORAL)
picture(s, os.path.join(SHOT, "baseline-oom.png"), 0.55, 1.6, w=7.3)
bullets(s, 8.1, 1.7, 4.7, 4.6, [
    ("Two workers cordoned ", "force both replicas onto one 4 GiB node."),
    ("Both pods OOM-killed ", "(exit 137) during the simultaneous 3.5 GiB spikes."),
    ("7 restarts, 0 Ready. ", "Startup never completes cleanly."),
], size=15, accent=CORAL)
footer(s, 12)

# =============================================================== 13. resoglide
s = slide()
title_bar(s, "Demo \u2014 with reservation: clean startup", "Step by step", accent=TEAL)
picture(s, os.path.join(SHOT, "resoglide-clean.png"), 0.55, 1.6, w=7.3)
bullets(s, 8.1, 1.7, 4.7, 4.6, [
    ("One placeholder per workload ", "reserves the 1.5 GiB delta on the same node."),
    ("2/2 Ready, 0 restarts. ", "The reserved headroom absorbs the spike."),
    ("1 workload + 1 placeholder per node. ", "Exactly the startup spike per node."),
], size=15, accent=TEAL)
footer(s, 13)

# =============================================================== 14. release
s = slide()
title_bar(s, "Demo \u2014 release and consolidation", "Step by step", accent=GREEN)
bullets(s, 0.55, 1.6, 6.2, 4.4, [
    ("Release. ", "Once Ready, the deflator deletes the placeholder after a 20 s settle window."),
    ("Consolidate. ", "The two steady workloads (4 GiB) now fit on one 4 GiB node, "
     "so Karpenter drains and deletes the second node."),
], size=16, accent=GREEN)
picture(s, os.path.join(DIAG, "node-utilization.png"), 7.0, 1.5, w=5.8)
footer(s, 14)

# =============================================================== 15. results
s = slide()
title_bar(s, "Results", "Evaluation", accent=BLUE)
picture(s, os.path.join(DIAG, "results-restarts.png"), 0.7, 1.6, w=5.9)
picture(s, os.path.join(DIAG, "node-utilization.png"), 6.8, 1.6, w=5.9)
bullets(s, 0.7, 6.1, 12.0, 0.9, [
    "Baseline: 2/2 OOMKilled (exit 137), 7 restarts.    ResoGlide: 2/2 Ready, 0 restarts, "
    "capacity returned after release.",
], size=15)
footer(s, 15)

# =============================================================== 16. conclusion
s = slide()
title_bar(s, "Conclusion & References", "Wrap-up", accent=TEAL)
bullets(s, 0.55, 1.5, 12.2, 3.6, [
    ("A small declarative change + one controller ", "resolves the startup-spike mismatch "
     "without over- or under-provisioning."),
    ("Measured: ", "guaranteed OOM (baseline) \u2192 clean start with 0 restarts and returned capacity."),
    ("Future work: ", "mutating-webhook auto-injection, deeper PDB-aware eviction planning, "
     "and a full Karpenter/KWOK end-to-end run."),
], size=17, accent=TEAL)
add_text(s, 0.55, 5.15, 12.2, 0.4, "References", 15, NAVY, bold=True)
add_text(s, 0.55, 5.6, 12.2, 1.4,
         "Kubernetes \u2014 Scheduling Gates \u00b7 In-Place Pod Resize \u00b7 Pod Disruption Budgets\n"
         "Karpenter (karpenter.sh) \u2014 just-in-time node provisioning and consolidation\n"
         "CRIU (criu.org) \u2014 checkpoint/restore container live migration",
         13, GRAY)
footer(s, 16)

prs.save(OUT)
print("saved", OUT, "with", len(prs.slides._sldIdLst), "slides")
