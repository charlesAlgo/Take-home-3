"""Draws diagrams/reflection_workflow.png: the future introspection / reflection loop for Genius."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, FancyArrowPatch, Polygon

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("reflection_workflow.png")

PINK, YELLOW, BLUE, GREEN, GREY = "#E2AFAF", "#FFF4CC", "#95AECB", "#8DBF8B", "#F4F4F4"

fig, ax = plt.subplots(figsize=(17, 8.6))
ax.set_xlim(0, 170)
ax.set_ylim(0, 86)
ax.axis("off")


def box(x, y, w, h, fc, title, body, ec="#555"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=11, fontweight="bold")
    ax.text(x + w / 2, y + (h - 4.5) / 2, body, ha="center", va="center", fontsize=9.3, linespacing=1.35)


def diamond(cx, cy, hw, hh, title, body):
    ax.add_patch(Polygon([(cx - hw, cy), (cx, cy + hh), (cx + hw, cy), (cx, cy - hh)], closed=True,
                         fc=BLUE, ec="#5F7C9E", lw=1.3))
    ax.text(cx, cy + 3.2, title, ha="center", va="center", fontsize=10.5, fontweight="bold")
    ax.text(cx, cy - 1.8, body, ha="center", va="center", fontsize=8.9, linespacing=1.3)


def cylinder(cx, y, w, h, label):
    ax.add_patch(Rectangle((cx - w / 2, y), w, h, fc=GREY, ec="#555", lw=1.2))
    ax.add_patch(Ellipse((cx, y), w, 2.4, fc=GREY, ec="#555", lw=1.2))
    ax.add_patch(Rectangle((cx - w / 2 + 0.15, y), w - 0.3, 0.6, fc=GREY, ec="none"))
    ax.add_patch(Ellipse((cx, y + h), w, 2.4, fc="#E6E6E6", ec="#555", lw=1.2))
    ax.text(cx, y + h / 2, label, ha="center", va="center", fontsize=9.3, linespacing=1.3)


def arrow(points, label=None, lpos=None, color="#333"):
    xs, ys = zip(*points)
    ax.plot(xs[:-1] + (xs[-1],), ys, color=color, lw=1.6, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>", mutation_scale=15, color=color,
                                 lw=1.6, shrinkA=0, shrinkB=0))
    if label:
        ax.text(*lpos, label, fontsize=9.5, fontweight="bold", color=color, ha="center", va="center",
                bbox=dict(fc="white", ec="none", pad=0.6))


ax.text(85, 83.5, "Future reflection loop: act, get feedback, evaluate, introspect, adapt, test in a sandbox",
        ha="center", fontsize=14, fontweight="bold")

# Row 1 (left -> right): daily operation and evaluation
box(3, 51, 25, 19, PINK, "1. ACT (daily)", "Genius runs as today and\nproposes new red flags\n(status = proposed)")
box(34, 51, 29, 19, YELLOW, "2. HUMAN FEEDBACK",
    "Mr. John approves, edits or\nrejects each proposed flag\nand adds any flag Genius\nmissed")
cylinder(73, 53.5, 14, 13, "REVIEW_\nFEEDBACK\nstore")
box(86, 51, 31, 19, BLUE, "3. EVALUATE (weekly)",
    "RFAR = approved / proposed\nDuplicate-proposal rate\nMissed-flag rate =\nJohn's additions / all new flags")
diamond(137, 60.5, 14, 12, "Healthy?", "RFAR >= 0.70\nand missed-flag\nrate <= 0.20")
box(155, 52.5, 13.5, 16, "#EEEEEE", "KEEP", "current prompt,\nexamples and\nthresholds")

# Row 2 (right -> left): reflection and adaptation
box(121, 13, 32, 21, GREEN, "4. INTROSPECT",
    "The LLM reviews its rejected\nand missed flags: 'why did I\npropose / miss these?'\n(too specific, duplicate\nwording, weak evidence)")
cylinder(107, 16.5, 14, 13, "Reflection\nmemory:\nlessons +\ncounter-examples")
box(64, 13, 31, 21, GREEN, "5. ADAPT (new version)",
    "- add good / bad few-shot\n  examples to the prompt\n- tune duplicate threshold\n  (0.75 +/- 0.05)\n- add or drop prompt rules")
diamond(41, 23.5, 15, 12, "6. SANDBOX", "replay last 7 days (dry run):\nRFAR better, missed-flag\nrate no worse?")
box(3, 30, 17, 15, YELLOW, "DEPLOY", "Mr. John approves\nthe new version\n(version in run_log)")
box(3, 3, 22, 14, YELLOW, "DISCARD", "keep the old version,\ntell Mr. John why")

# arrows row 1
arrow([(28.6, 60.5), (33.6, 60.5)])
arrow([(63.4, 60.5), (65.6, 60.5)])
arrow([(80.2, 60.5), (85.6, 60.5)])
arrow([(117.4, 60.5), (122.8, 60.5)])
arrow([(151.2, 60.5), (154.6, 60.5)], "yes", (152.9, 64))
arrow([(161.75, 69), (161.75, 76), (15.5, 76), (15.5, 70.6)], "next day", (90, 76))
# healthy? no -> introspect
arrow([(137, 48.5), (137, 34.6)], "no", (137, 41.5))
# row 2
arrow([(120.6, 23.5), (114.2, 23.5)])
arrow([(99.8, 23.5), (95.4, 23.5)])
arrow([(63.6, 23.5), (56.2, 23.5)])
arrow([(41, 35.5), (41, 37.5), (20.4, 37.5)], "yes", (30.5, 37.5))
arrow([(41, 11.5), (41, 10), (25.4, 10)], "no", (33, 10))
arrow([(11.5, 45.4), (11.5, 50.6)])
arrow([(3, 10), (1.2, 10), (1.2, 56), (2.6, 56)])

# metric definitions
ax.add_patch(FancyBboxPatch((64, 1.5), 104.5, 8.5, boxstyle="round,pad=0.2,rounding_size=1", fc="white",
                            ec="#999", lw=1, ls="--"))
ax.text(116.25, 5.8,
        "RFAR (Red-Flag Acceptance Rate) - main metric, a precision proxy.   Missed-flag rate - recall proxy,\n"
        "stops Genius 'gaming' RFAR by proposing fewer flags.   Duplicate-proposal rate - shows if the prompt ignores the KB.",
        ha="center", va="center", fontsize=8.8, linespacing=1.4, color="#333")

fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
print("saved", OUT)
