"""Draws diagrams/architecture.png: the Week 9 deliberative architecture applied to Genius,
with the knowledge datastores and a governance layer added."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, FancyArrowPatch

plt.rcParams["font.family"] = ["Segoe UI", "DejaVu Sans"]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("architecture.png")

ORANGE, BLUE, GREEN, PINK, GREY = "#F8CB9C", "#95AECB", "#8DBF8B", "#E2AFAF", "#A9A9A9"
YELLOW, LINE = "#FFF4CC", "#333333"

fig, ax = plt.subplots(figsize=(17, 11))
ax.set_xlim(0, 170)
ax.set_ylim(0, 110)
ax.axis("off")


def box(x, y, w, h, fc, ec=LINE, lw=1.4, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0", fc=fc, ec=ec, lw=lw, ls=ls))


def text(x, y, s, size=10, weight="normal", ha="center", va="center", color="#111"):
    ax.text(x, y, s, fontsize=size, fontweight=weight, ha=ha, va=va, color=color, linespacing=1.35)


def cylinder(cx, y, w, h, label, sub, fc="#F4F4F4"):
    ax.add_patch(Rectangle((cx - w / 2, y), w, h, fc=fc, ec="#555", lw=1.2))
    ax.add_patch(Ellipse((cx, y), w, 2.4, fc=fc, ec="#555", lw=1.2))
    ax.add_patch(Rectangle((cx - w / 2 + 0.15, y), w - 0.3, 0.6, fc=fc, ec="none"))
    ax.add_patch(Ellipse((cx, y + h), w, 2.4, fc="#E6E6E6", ec="#555", lw=1.2))
    text(cx, y + h - 3.2, label, 9.5, "bold")
    text(cx, y + h / 2 - 2.0, sub, 8.0, color="#333")


def arrow(p1, p2, color=LINE, lw=2, ms=16, both=False, ls="-"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="<|-|>" if both else "-|>", mutation_scale=ms,
                                 color=color, lw=lw, ls=ls, shrinkA=0, shrinkB=0))


def block_arrow(x, y, color):
    ax.add_patch(FancyArrowPatch((x, y), (x + 4.2, y),
                                 arrowstyle="simple,head_width=1.6,head_length=1.1,tail_width=0.7",
                                 mutation_scale=14, color=color))


# ---- title ---------------------------------------------------------------------------
text(85, 108, "Genius - deliberative agent architecture (Week 9 model) with knowledge datastores", 15, "bold")

# ---- ENVIRONMENT (y 72 .. 104) -------------------------------------------------------------
box(18, 72, 134, 32, "#FAFAFA", lw=2)
text(85, 102, "ENVIRONMENT", 12, "bold")

box(20.5, 75, 25, 23.5, "white")
text(33, 95.8, "Configurations", 11, "bold")
text(33, 85.4, "config.py\n- folders and file pattern\n- recipients + allowlist\n- duplicate threshold 0.75\n"
               "- daily cap 15 new flags\n- KILL_SWITCH file", 9)

box(47.5, 74.4, 71, 25, "#EEF3F8", ec="#5F7C9E", ls="--")
text(83, 97.3, "Knowledge base - datastores (memory)", 11, "bold", color="#2F4F70")
cylinder(55.5, 78, 12.6, 14, "Email files", "emails_DATE.csv\n(daily input)")
cylinder(69.3, 78, 12.6, 14, "Red Flag KB", "red_flags.csv\n(semantic\nmemory)", fc="#FFE7C2")
cylinder(83.1, 78, 12.6, 14, "KB backups", "backups/*.csv\n(rollback)")
cylinder(96.9, 78, 12.6, 14, "Logs", "run, tool-call,\nKB-change logs\n(episodic)")
cylinder(110.7, 78, 12.6, 14, "Outbox", "alert_DATE.eml\n(pending\napproval)")

box(121, 75, 28.5, 23.5, "white")
text(135.25, 95.8, "APIs", 11, "bold")
text(135.25, 85.6, "LLM API  (used by T3)\n\nMail server - SMTP /\nMicrosoft Graph  (T6)\n\nScheduler - 07:00 daily", 9)

# ---- INPUT / OUTPUT --------------------------------------------------------------------
box(2, 33, 13, 12, GREY)
text(8.5, 41.6, "Input", 11.5, "bold")
text(8.5, 36.8, "07:00 trigger +\nyesterday's\nclassified CSV", 8.5)
box(155, 32, 13.5, 14, GREY)
text(161.75, 42.6, "Output", 11.5, "bold")
text(161.75, 36.6, "Alert email to\nCustomer Service,\nCC Mr. John\n+ run report", 8.5)

# ---- FOUR STAGES (y 21 .. 57) -----------------------------------------------------------------
stages = [
    (19, ORANGE, "Sensing",
     "a. Receive input\nT1 phishing_filter:\nload CSV, check columns,\nkeep label = 1\n\nAcquire configurations\n\n"
     "b1. Acquire current KB state\nT2 red_flag_retrieval"),
    (53, BLUE, "Knowledge\nUpdate",
     "Update working memory\nwith current data:\n\n- 15 phishing emails\n  (receiver removed: PII)\n"
     "- known red flags\n  as prompt context"),
    (87, GREEN, "Planning and\nReasoning",
     "b2. T3 LLM, chain of thought\n1 read every email\n2 group signs into patterns\n3 drop known red flags\n"
     "4 cite evidence email ids\n\nPlan actions:\nupdate KB?  alert?  or log only"),
    (121, PINK, "Plan\nExecution",
     "b3. T4 red_flag_update:\nvalidate, de-duplicate,\nbackup, write (proposed)\n\nc. IF new flags:\n"
     "T5 draft alert\nT6 send after approval\n\nT7 audit log - every step"),
]
for x, color, title, body in stages:
    box(x, 21, 30, 36, color, ec="none")
    text(x + 15, 52.2, title, 12, "bold")
    text(x + 15, 35.2, body, 9.1)
for x, color in [(49.3, ORANGE), (83.3, BLUE), (117.3, GREEN)]:
    block_arrow(x, 39, color)
arrow((15, 39), (18.8, 39), lw=1.6)
arrow((151.2, 39), (154.8, 39), lw=1.6)

# ---- links between stages and environment (gap y 57 .. 72) -----------------------------------
arrow((27, 57.4), (27, 74.6), color="#777", lw=3.2, both=True, ms=18)          # Sensing <-> config
text(25.8, 65, "configuration", 8.2, ha="right", color="#444")
arrow((40, 57.4), (53, 76.6), color="#777", lw=2.6, ms=16)                     # email file -> Sensing
ax.patches[-1].set_arrowstyle("<|-")
text(47.6, 63.2, "a. read CSV", 8.2, ha="left", color="#444")
arrow((69.3, 76.6), (69.3, 57.6), color="#777", lw=2.6, ms=16)                 # KB -> Knowledge Update
text(70.5, 66.5, "b1. known\nred flags\n(T2)", 8.2, ha="left", color="#444")
arrow((110, 57.4), (124, 74.6), color="#2E7D32", lw=2.2, both=True, ms=15)     # Planning <-> LLM API
text(110.6, 67.6, "prompt /\nJSON answer", 8.4, ha="right", color="#2E7D32", weight="bold")
arrow((139, 57.4), (139, 74.6), color="#B07373", lw=2.2, ms=15)                # Execution -> mail API
text(140.2, 65, "T6 send\n(after approval)", 8.2, ha="left", color="#8A4F4F")

# dashed "Update Environment" - out of Plan Execution, round the right side, back into the environment
ax.plot([147, 147, 159.5, 159.5], [57.4, 61.5, 61.5, 100], ls="--", color="#444", lw=1.6)
arrow((159.5, 100), (152.4, 100), color="#444", lw=1.6, ms=13)
text(160.4, 86, "Update\nEnvironment:\nT4 writes KB\n+ backup,\nT5 outbox,\nT7 logs", 8.4, ha="left",
     weight="bold", color="#444")

# ---- GOVERNANCE LAYER ------------------------------------------------------------------
box(2, 2.5, 166.5, 15, YELLOW, ec="#C9A100", lw=1.6)
text(85.25, 14.8, "Governance layer - hooks applied across every stage", 11.5, "bold", color="#5C4A00")
hooks = ("1 input schema check   2 PII minimisation   3 prompt-injection guard   "
         "4 LLM output check (valid JSON, real evidence ids)\n"
         "5 provenance: evidence ids + run_id per flag   6 rationale per flag (explainability)   "
         "7 human-in-the-loop: flags 'proposed', email sent only after Mr. John approves\n"
         "8 recipient allowlist + daily cap   9 backup / rollback + kill switch   10 transparent audit logs   "
         "11 dry-run sandbox mode")
text(85.25, 8.3, hooks, 9)

fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
print("saved", OUT)
