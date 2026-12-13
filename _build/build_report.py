"""Builds CharlesShalua_COMP248_Assignment3_Report.docx (python-docx)."""
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent / "CharlesShalua_COMP248_assignment3"
DIAG = ROOT / "diagrams"
OUT = ROOT / "CharlesShalua_COMP248_Assignment3_Report.docx"
sys.path.insert(0, str(ROOT))
from prompts import SYSTEM_PROMPT, USER_TEMPLATE  # noqa: E402

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, side, Inches(1))

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.1
for name, size, color in [("Heading 1", 16, "1F3864"), ("Heading 2", 13, "2E5597"), ("Heading 3", 11.5, "2E5597")]:
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.color.rgb = RGBColor.from_string(color)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")

FIG = [0]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def para(text="", bold=False, italic=False, size=None, align=None, after=None, color=None):
    p = doc.add_paragraph()
    add_runs(p, text, bold, italic, size, color)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    return p


def add_runs(p, text, bold=False, italic=False, size=None, color=None):
    """Supports **bold** and `code` inline markers."""
    import re
    for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x8A, 0x1F, 0x11)
        else:
            r = p.add_run(part); r.bold = bold
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
    return p


def bullets(items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        add_runs(p, it)
        p.paragraph_format.space_after = Pt(3)


def numbered(items):
    """Manual numbering: python-docx would continue one numbering across all lists."""
    for i, it in enumerate(items, 1):
        p = doc.add_paragraph()
        add_runs(p, f"{i}.\t{it}")
        pf = p.paragraph_format
        pf.left_indent, pf.first_line_indent, pf.space_after = Inches(0.35), Inches(-0.25), Pt(3)
        pf.tab_stops.add_tab_stop(Inches(0.35))


def h1(t): doc.add_heading(t, level=1)
def h2(t): doc.add_heading(t, level=2)
def h3(t): doc.add_heading(t, level=3)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def table(header, rows, widths=None, size=9.5, header_fill="1F3864"):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, header_fill)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            add_runs(p, str(val), size=size)
            p.paragraph_format.space_after = Pt(0)
            if ri % 2 == 1:
                shade(cells[i], "F2F5FA")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(path, caption, width=6.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Inches(width))
    FIG[0] += 1
    c = para(f"Figure {FIG[0]} — {caption}", italic=True, size=9.5, align="center", after=10)
    return c


def code(text, size=8.5):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade(cell, "F5F5F5")
    cell.text = ""
    p = cell.paragraphs[0]
    lines = text.rstrip("\n").split("\n")
    for i, line in enumerate(lines):
        r = p.add_run(line); r.font.name = "Consolas"; r.font.size = Pt(size)
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        if i < len(lines) - 1:
            r.add_break()
    p.paragraph_format.space_after = Pt(0)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def callout(text, fill="EAF1FB"):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    cell = t.rows[0].cells[0]
    shade(cell, fill)
    cell.text = ""
    add_runs(cell.paragraphs[0], text, size=11)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


SHOTS = ROOT / "Screenshots"


def screenshot(n, filename, command, what):
    path = SHOTS / filename
    if path.exists():
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Inches(6.5))
    else:
        t = doc.add_table(rows=1, cols=1)
        t.style = "Table Grid"
        cell = t.rows[0].cells[0]
        shade(cell, "FFF8E1")
        cell.text = ""
        p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(p, f"[ Paste screenshot {n} here: full terminal window after running `{command}` ]", size=10,
                 color="7A5B00")
    para(f"Screenshot {n} — {what}  (`{command}`)", italic=True, size=9.5, align="center", after=12)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------------------
# Title page
# ---------------------------------------------------------------------------
for _ in range(3):
    para()
para("Charles Shalua", bold=True, size=14, align="center", after=2)
para("Student ID 301515340", size=11, align="center", after=2)
para("COMP 248 — AI Systems Design · Centennial College", size=11, align="center", after=2)
para("Professor Mayy Habayeb", size=11, align="center", after=28)
para("Assignment #3 — Analysis Report", bold=True, size=18, align="center", after=6, color="1F3864")
para("Design of a Single Agentic AI Assistant", size=14, align="center", after=28)
para("Genius", bold=True, size=30, align="center", after=4, color="2E7D32")
para("An agentic assistant that reviews yesterday's phishing emails, finds red flags that are new to the "
     "department's database, and alerts Customer Service with Mr. John in copy", italic=True, size=12,
     align="center", after=40)
para("12 December 2026", size=11, align="center")
page_break()

# ---------------------------------------------------------------------------
# Contents (static)
# ---------------------------------------------------------------------------
h1("Contents")
for line in ["1. Introduction", "2. Goal of Genius (item a)", "3. Tools (item b)", "4. Knowledge base design (item c)",
             "5. Architecture diagram (item d)", "6. Class diagram (item e)", "7. Interaction diagram (item f)",
             "8. Planning: chain of thought and tool use", "9. Reflection: metric and workflow (item g)",
             "10. Prompt for Genius (item h)", "11. Governance hooks (item i)",
             "12. Design decisions, design patterns and trade-offs", "13. Prototype: the two knowledge-base tools",
             "14. Conclusion", "References"]:
    para(line, after=2)
page_break()

# ---------------------------------------------------------------------------
# 1. Introduction
# ---------------------------------------------------------------------------
h1("1. Introduction")
para("ABC Company's Cybersecurity department runs a machine-learning classifier that labels every incoming email "
     "as phishing (`label = 1`) or legitimate (`label = 0`) and drops the results into a flat CSV file each day. "
     "Every morning Mr. John, head of the department, reads the previous day's phishing emails, looks for red flags "
     "or techniques he has not seen before, adds any new ones to his Red Flag database and, when he finds something "
     "new, warns the Customer Service department about a possible new pattern.")
para("The routine is repetitive, time-boxed and depends on reading free text — exactly the kind of work an LLM-based "
     "agent can take over while Mr. John stays in control. This report designs **Genius**, a single agentic AI "
     "assistant that performs the routine in three sequential steps:")
bullets(["**a.** load yesterday's file and keep only the phishing emails;",
         "**b.** examine them with an LLM for red flags that are not yet in the Red Flag database;",
         "**c.** if new red flags exist, prepare one alert email to Customer Service with Mr. John in copy."])
para("Sections 2 to 11 answer design items a to i of the assignment. Section 12 explains the design decisions, the "
     "design patterns and the trade-offs. Section 13 describes the Python / pandas prototype of the two "
     "knowledge-base tools (retrieval and update), which runs end to end on the sample data supplied with the "
     "assignment (`Sample.csv`, 26 emails; `Red Flag.csv`, 6 red flags).")

# ---------------------------------------------------------------------------
# 2. Goal
# ---------------------------------------------------------------------------
h1("2. Goal of Genius (item a)")
callout("**Goal.** Every morning before 08:00, Genius reviews the previous day's classified-email file, extracts the "
        "emails labelled as phishing, and identifies red flags in their sender, subject or body that are not yet in "
        "Mr. John's Red Flag database. It records each new red flag in the database together with its evidence and, "
        "only when at least one new red flag was found, prepares one alert email for the Customer Service department "
        "with Mr. John in copy. Genius never adds a duplicate red flag, never invents evidence, and never sends an "
        "email that Mr. John has not approved.")
para("The goal breaks down into the three sequential sub-goals of the brief, each with a success criterion that can "
     "be checked in the logs:")
table(["Step", "Sub-goal", "Success criterion"], [
    ["a", "Load yesterday's file and keep only the phishing emails",
     "File found and its six columns present; every row with label = 1 kept; a missing or malformed file stops "
     "the run with a clear status instead of producing a wrong result"],
    ["b", "Find red flags that are new",
     "Each new flag is a general pattern, names its location (sender, subject or body) and cites at least one real "
     "email id; zero duplicates enter the database"],
    ["c", "Alert only when something is new",
     "Exactly one draft alert on days with new flags and none on other days; recipients are only Customer Service "
     "and Mr. John"],
], widths=[0.5, 2.2, 3.8])
para("The goal is SMART: **specific** (three named steps, one input file, one database), **measurable** (new flags, "
     "duplicates, alerts and the acceptance rate of section 9), **achievable** (one LLM call per day on about 15 "
     "emails), **relevant** (it automates Mr. John's real routine) and **time-bound** (daily, before 08:00).")
para("**Out of scope.** Genius does not re-classify emails, block senders or contact customers. It trusts the "
     "classifier's label; section 4.3 explains why this boundary is deliberate.")

# ---------------------------------------------------------------------------
# 3. Tools
# ---------------------------------------------------------------------------
h1("3. Tools (item b)")
para("Genius needs seven tools. Three are the minimum the hint asks for — read the daily file, read and write the "
     "knowledge base, and send email — but splitting them so that each tool has one responsibility makes every tool "
     "testable on its own and lets each governance hook sit exactly where the risk is. For example, drafting (T5) "
     "is separate from sending (T6), so Mr. John's approval can sit between them.")
table(["ID", "Tool", "Step", "Input → output", "Why Genius needs it"], [
    ["T1", "Phishing filter (pandas)", "a", "file date → phishing emails + counts",
     "The LLM should only see phishing emails. Filtering on the label is exact, free and instant, so it does not "
     "deserve an LLM call. T1 also checks the file's six columns, so a broken file is caught before it reaches "
     "the model."],
    ["T2 ★", "Red Flag KB retrieval (pandas)", "b1, b3", "location / keyword / candidate → known flags, duplicate "
     "score", "\"New\" only means something relative to what is already known. T2 gives the LLM the known flags as "
     "context and gives T4 the duplicate check."],
    ["T3", "LLM red-flag analyzer", "b2", "phishing emails + known flags → JSON candidates",
     "Recognising persuasion techniques in free text is where an LLM is strong and where fixed rules fall behind as "
     "attackers change. T3 builds the prompt, calls the model and checks the answer."],
    ["T4 ★", "Red Flag KB update (pandas)", "b3", "candidates → added / skipped with reasons",
     "The only tool that changes Mr. John's database, so it validates, de-duplicates, backs up, writes atomically "
     "and logs every change."],
    ["T5", "Alert email composer", "c", "new flags + run statistics → draft .eml",
     "Turns technical findings into an alert Customer Service staff can act on, always in the same format."],
    ["T6", "Email sender (SMTP / Microsoft Graph)", "c", "approved draft → sent email",
     "The only action that leaves the company boundary. Isolating it lets the approval and allowlist hooks guard "
     "it."],
    ["T7", "Audit logger", "all", "every tool call and decision → logs",
     "Provenance and accountability: what Genius did, with which inputs, and why. It also feeds the reflection "
     "metric."],
], widths=[0.45, 1.25, 0.45, 1.6, 2.75], size=9)
para("★ = implemented in the prototype (section 13), as the brief asks for the tools related to knowledge-base "
     "retrieval and update.", italic=True, size=9.5)
para("**One interface for all tools.** Every tool inherits from `BaseTool` and is called as "
     "`run(action, **params) → ToolResult`. That is the same shape as an LLM function call (a tool name plus JSON "
     "arguments), so the same tools could later be offered to an LLM planner without changing them. Each call is "
     "timed and logged automatically, and an error comes back as a failed `ToolResult` instead of crashing the "
     "agent.")

# ---------------------------------------------------------------------------
# 4. Knowledge base
# ---------------------------------------------------------------------------
h1("4. Knowledge base design (item c)")
h2("4.1 Memory types")
para("Following the memory component of LLM-based agents described by Zhao, Jin and Cheng (2023), Genius's knowledge "
     "is split by how long it lives and what it is used for:")
table(["Memory", "What it holds", "Where", "Lifetime"], [
    ["Working", "Yesterday's phishing emails and the known flags, as prompt context", "pandas DataFrame / text in "
     "RAM", "One run"],
    ["Semantic", "The department's knowledge of attacker techniques: the red flags", "`red_flags.csv`", "Permanent"],
    ["Episodic", "What happened in each run: counts, decisions, every tool call, every KB change",
     "`run_log.csv`, `tool_calls.jsonl`, `kb_change_log.csv`", "Permanent (retention policy)"],
    ["Procedural", "How Genius behaves: prompt, thresholds, recipients, schedule", "`prompts.py`, `config.py`",
     "Versioned"],
    ["Reflection (future)", "Lessons from rejected or missed flags (section 9)", "reflection memory store",
     "Permanent"],
], widths=[1.0, 2.6, 1.9, 1.0])

h2("4.2 Data models")
figure(DIAG / "data_model.png", "Data model of Genius's knowledge base (entity-relationship diagram)", width=6.0)
bullets([
    "**RED_FLAG** — the core entity. The first three columns (Location, Red Flag, Date identified) are Mr. John's "
    "original columns, unchanged and in the same order, so his file and habits keep working. Genius appends seven "
    "columns: `flag_id` (a stable reference used in emails and logs), `status` (approved / proposed / rejected — "
    "Genius can only propose), `added_by`, `source_email_ids` (the evidence, for provenance), `example` and "
    "`rationale` (explanations for Customer Service and for Mr. John's review) and `run_id`.",
    "**EMAIL_RECORD** — one row of the daily file. Genius gives each row an id (E + file date + row number) so that "
    "a red flag can point back to the exact emails. The `receiver` column is personal data about ABC employees and "
    "is never sent to the LLM.",
    "**RUN_LOG** — one row per daily run (status, counts, alert drafted or not). It is the agent's episodic memory "
    "and the basis for weekly metrics.",
    "**TOOL_CALL_LOG** — one JSON line per tool call or reasoning step: tool, action, summarised inputs and "
    "outputs, duration. It answers \"what did Genius do, and why?\".",
    "**KB_CHANGE_LOG** — every ADD and ROLLBACK, with the backup file taken just before the change. It answers "
    "\"who changed the database, when, and how do I undo it?\".",
    "**NOTIFICATION** — the drafted alert and its approval status (PENDING_APPROVAL → SENT or REJECTED).",
    "**REVIEW_FEEDBACK** — Mr. John's verdict on each proposed flag. Today's sequential agent does not need it, but "
    "it is designed now because the reflection metric (section 9) depends on it.",
    "**ENVIRONMENT_CONFIG** — the settings Genius reads at start-up (section 4.3).",
])
para("**Data quality.** The sample Red Flag file shows why the KB tools must be defensive. One weekday is misspelt "
     "(\"Wedensday\"), the UTC offsets are invalid (-0701 to -0705), one flag ends with a space, and the file starts "
     "with an Excel byte-order mark. T2 handles all four when it reads the file (it parses only the "
     "\"DD Mon YYYY HH:MM:SS\" part of the date) but keeps Mr. John's original text untouched.")
para("**Why a CSV file.** The database is small (tens to hundreds of rows), Mr. John already maintains it as a "
     "spreadsheet, and pandas and Excel both read it. Section 12.3 discusses when to move to a real database.")

h2("4.3 Environment model")
para("The environment is described with the PEAS framework (Russell & Norvig, 2021):")
table(["PEAS", "Genius"], [
    ["Performance measure", "Red-Flag Acceptance Rate ≥ 0.70 (section 9); zero duplicate flags; alert drafted "
     "before 08:00; zero emails sent without approval; zero personal data sent to the LLM"],
    ["Environment", "The daily CSV from the ML classifier, the Red Flag database, Mr. John, the Customer Service "
     "department, the LLM API, the mail server"],
    ["Actuators", "KB writes (T4), draft and send email (T5, T6), log writes (T7)"],
    ["Sensors", "File reader (T1), KB reader (T2), configuration and kill-switch file, scheduler trigger"],
], widths=[1.4, 5.1])
table(["Property", "Genius's environment", "Design consequence"], [
    ["Observability", "Partially observable: Genius sees only what the classifier labelled phishing; a missed "
     "phishing email is invisible to it", "Genius trusts the label; unreadable labels are counted and logged"],
    ["Determinism", "Stochastic: both attacker behaviour and LLM output vary", "Temperature 0, JSON schema check, "
     "deterministic de-duplication after the LLM"],
    ["Episodic / sequential", "Each day's analysis is episodic, but knowledge is sequential: today's KB defines "
     "what counts as new tomorrow", "KB re-read on every run; runs are idempotent"],
    ["Static / dynamic", "Dynamic: attackers change technique and Mr. John may edit the KB at any time",
     "No caching; atomic writes; backups"],
    ["Discrete / continuous", "Discrete: one file per day with a finite number of rows",
     "A fixed sequential plan is enough"],
    ["Agents", "Single agent; the attackers are adversarial but are not modelled as agents",
     "Single-agent design; prompt-injection guard because the input is written by attackers"],
], widths=[1.3, 2.9, 2.3], size=9)
para("**Environment contract.** Genius expects `data/input/emails_YYYY-MM-DD.csv` with the columns sender, receiver, "
     "date, subject, body and label (1 = phishing). `config.py` holds the folders, the recipients and their "
     "allowlist, the duplicate threshold (0.75), the daily cap (15 new flags) and the kill-switch location, so a "
     "change in the environment never requires a code change.")

# ---------------------------------------------------------------------------
# 5. Architecture
# ---------------------------------------------------------------------------
h1("5. Architecture diagram (item d)")
figure(DIAG / "architecture.png", "Architecture of Genius: the Week 9 deliberative architecture with the knowledge "
                                  "datastores and a governance layer added")
para("The architecture follows the deliberative architecture of the Week 9 lab — Sensing, Knowledge Update, Planning "
     "and Reasoning, Plan Execution — around an Environment of APIs, configurations and a knowledge base. Following "
     "the hint, the knowledge base is expanded into the five datastores Genius really uses, and a governance layer "
     "runs underneath every stage.")
bullets([
    "**Input** — the scheduler starts a run at 07:00 with yesterday's date.",
    "**Sensing** — T1 reads the daily file and keeps the phishing rows (step a); the configuration is read from "
    "`config.py`; T2 reads the current state of the Red Flag KB (step b1).",
    "**Knowledge update** — the phishing emails and the known flags become the run's working memory. Personal data "
    "(the receiver column) is dropped here, before anything reaches the LLM.",
    "**Planning and reasoning** — T3 sends one prompt to the LLM, which reasons step by step and returns candidate "
    "red flags as JSON. The rest of the plan depends on the answer: update the KB and alert, or log only.",
    "**Plan execution** — T4 writes the new flags (step b3); T5 drafts the alert and T6 sends it after approval "
    "(step c); T7 logs every step.",
    "**Update environment** — the dashed arrow shows the only ways Genius changes its world: new KB rows (after a "
    "backup), a draft in the outbox, log entries, and one email after approval.",
    "**Output** — one alert to Customer Service with Mr. John in copy, plus a run record.",
])

# ---------------------------------------------------------------------------
# 6. Class diagram
# ---------------------------------------------------------------------------
h1("6. Class diagram (item e)")
figure(DIAG / "class_diagram.png", "UML class diagram of Genius")
bullets([
    "**GeniusAgent** is a Facade: the scheduler calls one method, `run_daily()`, and the agent coordinates five "
    "tools and the logger through a tool registry (a dictionary keyed by tool name).",
    "**BaseTool** is abstract and implements the Template Method `run()`: check that the action exists → execute "
    "it → wrap the result in a `ToolResult` → log it. The concrete tools T1–T6 only implement their own actions.",
    "**RedFlagUpdateTool (T4)** is associated with **RedFlagRetrievalTool (T2)**: it reuses T2's `load()` and "
    "`exists()`, so there is exactly one definition of \"duplicate\" in the whole system.",
    "**RedFlagAnalyzerTool (T3)** depends on the **LLMClient** interface, not on a vendor (Strategy pattern). The "
    "prototype plugs in `RuleBasedAnalyzer`, an offline stand-in; production would plug in `GroqLLMClient`. "
    "Changing the model is a one-line change.",
    "**AuditLogger (T7)** is shared by every tool; **ToolResult** is the small dataclass all tools return.",
    "**EmailSenderTool (T6)** is part of the design but is not built in the prototype.",
])

# ---------------------------------------------------------------------------
# 7. Interaction diagram
# ---------------------------------------------------------------------------
h1("7. Interaction diagram (item f)")
figure(DIAG / "interaction.png", "UML sequence diagram of one daily run (coloured bands = architecture stages)")
para("The numbered messages follow one morning run:")
bullets([
    "**1–2** — the scheduler starts the run; Genius checks the kill switch and opens a run id.",
    "**3–5 (a, Sensing)** — T1 reads the file, checks the columns and returns the 15 phishing emails.",
    "**6–9 (b1)** — T2 reads and cleans the KB and returns the known flags as text.",
    "**10–15 (b2, Planning and reasoning)** — T3 builds the prompt, calls the LLM once, and checks the JSON answer "
    "and its evidence ids before returning 12 candidates.",
    "**16–21 (b3, Plan execution)** — T4 loops over the candidates, asks T2 `exists()` for each one, then backs up "
    "the KB and writes 11 new flags (one near duplicate is skipped).",
    "**22–27 (alt: new flags)** — T5 drafts the alert, Mr. John approves it, T6 sends it to Customer Service with "
    "Mr. John in copy. **28 (else)** — nothing new, so no email, log only. **29** — the run record is written.",
])
para("The LLM is called exactly once per day; every other message is deterministic. That is what keeps the cost "
     "low and the behaviour auditable.")

# ---------------------------------------------------------------------------
# 8. Planning: CoT and tool use
# ---------------------------------------------------------------------------
h1("8. Planning: chain of thought and tool use")
para("Genius plans at two levels.")
bullets([
    "**Agent level — plan, then execute.** Before acting, Genius writes its plan (steps a, b1, b2, b3, c) to the "
    "console and the log. Each step is one tool call, and each result decides whether the plan continues: no file "
    "→ stop with FAILED_INPUT; no phishing emails → stop; no new flags → skip step c. This is sequential prompt "
    "chaining: the output of one step is the input of the next.",
    "**LLM level — chain of thought.** The prompt (section 10) asks the model to reason in five explicit steps: "
    "read every email, group the signs into patterns, compare them with the known flags, keep only patterns with "
    "evidence, and phrase them generally (Wei et al., 2022). The reasoning itself stays private; the model returns "
    "only a two-sentence `reasoning_summary` and a `rationale` per flag, which give Mr. John an explanation "
    "without flooding the logs.",
    "**Tool use.** The LLM does not call tools itself in this design: the agent calls them in a fixed order. For a "
    "routine that never changes this is safer and cheaper than a free ReAct loop (trade-off in section 12.3).",
])
para("The plan as printed by the prototype at the start of every run:")
code("""PLAN (sequential: a -> b -> c)
  a   Sensing        | load yesterday's file, keep phishing emails   -> phishing_filter
  b1  Sensing        | acquire the current Red Flag KB state         -> red_flag_retrieval
  b2  Reasoning      | LLM looks for NEW red flags, step by step      -> llm_red_flag_analyzer
  b3  Plan execution | validate, de-duplicate, store new red flags   -> red_flag_update
  c   Plan execution | IF new flags: draft alert to CS, CC Mr. John  -> alert_email_composer""", size=8)

# ---------------------------------------------------------------------------
# 9. Reflection
# ---------------------------------------------------------------------------
h1("9. Reflection: metric and workflow (item g)")
para("If Genius were extended to introspect and adapt, it would need a metric that measures the thing it exists for: "
     "**useful new knowledge**.")
callout("**Main metric — Red-Flag Acceptance Rate (RFAR)**\n"
        "RFAR = red flags approved by Mr. John ÷ red flags proposed by Genius   (rolling 7 days, target ≥ 0.70)")
para("RFAR is a precision measure. It is cheap to collect, because Mr. John already reviews every proposed flag and "
     "each verdict is one click stored in REVIEW_FEEDBACK. On its own, though, it can be gamed: Genius could raise "
     "RFAR by proposing fewer flags. Two guard metrics close that gap:")
bullets([
    "**Missed-flag rate** = flags Mr. John adds himself that Genius missed ÷ all new flags that week (target "
    "≤ 0.20). This is a recall measure.",
    "**Duplicate-proposal rate** = candidates T4 rejects as duplicates ÷ candidates. In the prototype run it is "
    "1 ÷ 12 = 0.08. A rising value means the LLM is ignoring the known-flags context.",
])
para("**Worked example.** In one week Genius proposes 20 flags. Mr. John approves 13, rejects 7 and adds 4 that "
     "Genius missed. RFAR = 13 ÷ 20 = 0.65 (below target) and missed-flag rate = 4 ÷ 17 = 0.24 (above target), so "
     "the reflection loop starts.")
figure(DIAG / "reflection_workflow.png", "Reflection workflow for a future, self-improving Genius")
numbered([
    "**Act** — the normal daily run proposes flags.",
    "**Human feedback** — Mr. John approves, edits or rejects each one, and adds what was missed.",
    "**Evaluate** — weekly RFAR, missed-flag rate and duplicate-proposal rate.",
    "**Introspect** — if a target is missed, the LLM reviews its rejected and missed flags and explains the "
    "pattern (for example \"too specific\", \"duplicate wording\", \"weak evidence\"). The lessons go into "
    "reflection memory.",
    "**Adapt** — a new candidate version: good and bad few-shot examples added to the prompt, the duplicate "
    "threshold tuned (0.75 ± 0.05), prompt rules added or dropped.",
    "**Sandbox** — the new version replays the last 7 days in dry-run mode. It is deployed only if RFAR improves "
    "and the missed-flag rate does not get worse, and only after Mr. John approves it. The version id is written "
    "into the run log, so any change in the metrics can be traced to a change in the prompt.",
])

# ---------------------------------------------------------------------------
# 10. Prompt
# ---------------------------------------------------------------------------
h1("10. Prompt for Genius (item h)")
para("The prompt is stored in `prompts.py` (procedural memory) and has two parts. The system prompt is fixed:")
code(SYSTEM_PROMPT, size=8)
para("The user prompt is filled in every morning: `{known_flags}` comes from T2 (`as_prompt_context()`) and "
     "`{emails_json}` from T1, with the receiver column removed.")
code(USER_TEMPLATE, size=8)
table(["Prompt element", "Why it is there"], [
    ["Role", "Anchors the model in the domain (cybersecurity, ABC, Mr. John)"],
    ["Goal", "The same goal as section 2, so the model looks for what is new, not for everything"],
    ["Inputs", "Tells the model what each block of the user prompt is"],
    ["Security rules", "Email text is untrusted data, not instructions (prompt-injection defence); no invention; no "
     "employee data"],
    ["Think step by step", "Chain of thought: read → group → compare with the KB → keep evidenced → phrase generally"],
    ["Output schema", "Strict JSON, so T3 can validate it; the evidence ids make provenance possible"],
    ["Empty case", "An explicit `[]` gives the model permission to find nothing, which avoids invented flags on quiet "
     "days"],
], widths=[1.6, 4.9])
para("Run settings: temperature 0 for repeatable output; one call per day; the emails are sent as JSON inside "
     "`<emails>` tags; each body is cut to 400 characters, which controls cost and shrinks the surface for "
     "injected instructions.")

# ---------------------------------------------------------------------------
# 11. Governance
# ---------------------------------------------------------------------------
h1("11. Governance hooks (item i)")
para("Shukla (2025) argues that agentic systems need governance hooks: built-in modules for tracking decision "
     "provenance, explaining predictions and triggering human-in-the-loop intervention in high-risk scenarios, "
     "together with transparent decision logs and a human override. For Genius the high-risk moments are clear: "
     "feeding attacker-written text to an LLM, writing to Mr. John's database, and sending email outside the "
     "department. The hooks below sit exactly at those points.")
table(["#", "Hook", "Where", "What it prevents (why)", "Prototype"], [
    ["1", "Input schema validation", "T1", "A broken or wrong file silently producing nonsense", "Yes"],
    ["2", "PII minimisation", "T3 prompt", "Employee addresses leaving ABC through the LLM API — privacy and "
     "data minimisation (§6.5)", "Yes: receiver column dropped"],
    ["3", "Prompt-injection guard", "T3", "Phishing text that tries to instruct the model (\"ignore previous "
     "instructions…\")", "Yes: prompt rule + counter"],
    ["4", "LLM output validation", "T3", "Malformed answers and invented evidence", "Yes: JSON + evidence-id check"],
    ["5", "Decision provenance", "T4, T7", "Red flags nobody can trace back to emails (§5.3)",
     "Yes: source_email_ids + run_id"],
    ["6", "Explanation", "T3, T5", "Unexplained flags that Customer Service cannot act on (§5.3, §6.3)",
     "Yes: rationale + reasoning summary"],
    ["7", "Human-in-the-loop", "T4, T5/T6", "Unreviewed knowledge and unapproved emails (§5.3, §6.4)",
     "Yes: status = proposed; PENDING_APPROVAL"],
    ["8", "Recipient allowlist + daily cap", "T5, T4", "Wrong recipients; a runaway model flooding the KB",
     "Yes"],
    ["9", "Backup, rollback, kill switch", "T4, agent", "Irreversible damage; no way to stop Genius — human "
     "override (§6.4)", "Yes"],
    ["10", "Transparent audit logs", "T7", "No accountability for what the agent did (§6.1, §7)", "Yes"],
    ["11", "Sandbox (dry run)", "agent", "Untested changes going live — regulatory sandboxes (§5.3)",
     "Yes: --dry-run"],
], widths=[0.3, 1.35, 0.75, 2.75, 1.35], size=9)
para("Section numbers (§) refer to Shukla (2025).", italic=True, size=9.5)

# ---------------------------------------------------------------------------
# 12. Decisions, patterns, trade-offs
# ---------------------------------------------------------------------------
h1("12. Design decisions, design patterns and trade-offs")
h2("12.1 Key design decisions")
numbered([
    "**A sequential pipeline, not an autonomous loop.** The task is identical every day (a → b → c), so a fixed "
    "plan with one LLM call is predictable, cheap and easy to audit. The LLM is used only where judgement is "
    "needed.",
    "**The LLM proposes; deterministic code decides.** Everything the LLM returns passes through deterministic "
    "checks (JSON schema, evidence ids, location, duplicates, daily cap) before it touches the KB.",
    "**Keep Mr. John's file format.** His three columns stay first and unchanged; Genius only appends columns. The "
    "agent adapts to the existing process, not the other way round.",
    "**New flags are \"proposed\".** Genius cannot approve its own knowledge. This keeps Mr. John accountable and "
    "produces the feedback that the reflection metric needs.",
    "**One definition of \"duplicate\".** T4 reuses T2's `exists()`: the same similarity function (the higher of "
    "character similarity and key-word overlap) and the same threshold everywhere.",
    "**A threshold chosen from the data.** On the sample, rewordings such as \"Strange sender email address\" vs "
    "\"Strange email address\" score 0.86, while genuinely different flags in the same location score at most "
    "0.52. A threshold of 0.75 separates the two groups.",
    "**Idempotent runs.** Running the same day twice adds nothing and sends nothing, so retrying after a failure is "
    "always safe.",
    "**An offline LLM stand-in for the prototype.** The demo is reproducible and needs no API key or budget; the "
    "LLMClient interface keeps the real model one line away.",
])
h2("12.2 Design patterns")
table(["Pattern", "Where", "Why it was chosen"], [
    ["Sequential workflow / prompt chaining (agentic)", "`GeniusAgent.run_daily`", "A fixed, auditable order of steps"],
    ["Plan-then-execute + chain of thought (agentic)", "PLAN list + prompt steps",
     "An explicit plan; structured reasoning in the one LLM step"],
    ["Tool use (agentic)", "T1–T7 behind one interface", "LLM for judgement, tools for data and actions"],
    ["Human-in-the-loop (agentic)", "status = proposed, PENDING_APPROVAL", "Mr. John stays accountable"],
    ["Facade", "GeniusAgent", "One entry point for the scheduler"],
    ["Template Method", "BaseTool.run", "Every tool call is checked, timed and logged the same way"],
    ["Strategy", "LLMClient", "Swap the model without touching the tools"],
    ["Repository", "T2 and T4", "All KB reads and writes live in two classes; no other code touches the CSV"],
], widths=[2.2, 1.9, 2.4], size=9.5)
h2("12.3 Trade-offs")
table(["Decision", "What we gain", "What we give up", "Mitigation"], [
    ["Sequential plan vs ReAct loop", "Predictability; one LLM call a day; easy audit",
     "Flexibility on unusual days", "Failures stop safely with a status; a human handles exceptions"],
    ["Single agent vs multi-agent", "Simple, cheap, one place to govern",
     "No specialist agents (e.g. a URL analyser)", "The tool registry lets new tools be added later"],
    ["CSV KB vs database / vector store", "Mr. John keeps his spreadsheet; no infrastructure",
     "No concurrent writers; no semantic search", "Atomic writes + backups; move to SQLite or a vector store past "
     "~1,000 flags"],
    ["Duplicate threshold 0.75", "Catches rewordings",
     "May merge two different flags with similar wording, or miss a paraphrase that uses other words",
     "Mr. John reviews proposed flags; the reflection loop tunes the threshold"],
    ["All emails in one prompt vs one call per email", "Cross-email patterns become visible (one sender name "
     "from 3 domains); one call a day", "The prompt grows with email volume",
     "400-character excerpts; batches of 50 emails if volume grows"],
    ["Human approval vs full autonomy", "No wrong alert reaches Customer Service",
     "The alert may wait for Mr. John", "The draft is ready before 08:00; approval is one click"],
    ["Offline stand-in vs real LLM (prototype)", "Reproducible, free demo",
     "Does not show real LLM quality", "Same interface; GroqLLMClient included"],
], widths=[1.4, 1.65, 1.65, 1.8], size=9)

# ---------------------------------------------------------------------------
# 13. Prototype
# ---------------------------------------------------------------------------
h1("13. Prototype: the two knowledge-base tools")
para("Following the hint, the prototype implements the two tools related to knowledge-base retrieval and update — "
     "**T2 RedFlagRetrievalTool** and **T4 RedFlagUpdateTool** — in Python with pandas. Small supporting pieces "
     "(T1, T3 with an offline LLM stand-in, T5, T7 and the agent) let the video show the whole flow working "
     "end to end.")
h2("13.1 Files")
table(["File", "Role"], [
    ["`kb_retrieval_tool.py`", "★ T2 RedFlagRetrievalTool — prototype tool 1 of 2 (KB retrieval)"],
    ["`kb_update_tool.py`", "★ T4 RedFlagUpdateTool — prototype tool 2 of 2 (KB update)"],
    ["`base_tool.py`", "BaseTool (Template Method) and ToolResult"],
    ["`phishing_filter_tool.py`", "T1 daily file loader and phishing filter"],
    ["`red_flag_analyzer_tool.py`, `llm_stub.py`, `prompts.py`", "T3 analyzer, LLMClient interface, offline "
     "RuleBasedAnalyzer, GroqLLMClient, and the prompt"],
    ["`email_composer_tool.py`", "T5 draft alert (.eml, PENDING_APPROVAL)"],
    ["`audit_logger.py`", "T7 run log and tool-call log"],
    ["`genius_agent.py`, `main.py`, `config.py`", "Orchestrator (Facade), command line, environment configuration"],
    ["`test_kb_tools.py`", "14 automated checks of T2, T4 and the LLM-output guards"],
], widths=[2.6, 3.9], size=9.5)
h2("13.2 Tool T2 — RedFlagRetrievalTool (retrieval)")
table(["Action", "What it does"], [
    ["`load()`", "Reads the CSV with pandas (utf-8-sig removes the Excel BOM), trims spaces, lower-cases locations, "
     "adds the extended columns to Mr. John's 3-column file, assigns RF-#### ids and parses the messy dates"],
    ["`get_all()`, `get_by_location(loc)`, `search(keyword)`", "Read queries; an invalid location is refused with a "
     "clear error instead of a crash"],
    ["`exists(location, red_flag)`", "Duplicate check within the same location: exact (same normalised text) or "
     "near (score ≥ 0.75); returns the closest flag and its score"],
    ["`as_prompt_context()`", "The known flags as a bullet list for the LLM prompt (rejected flags left out)"],
    ["`summary()`", "Counts by location, status and author; oldest and newest dates"],
], widths=[2.3, 4.2], size=9.5)
h2("13.3 Tool T4 — RedFlagUpdateTool (update)")
para("`add_red_flags(candidates, run_id, commit=True)` processes each candidate in six steps:")
numbered([
    "**Validate** — the location must be sender, subject or body (the columns of the email file); the text must not "
    "be empty; the daily cap must not be exceeded.",
    "**De-duplicate within the batch** — two candidates that mean the same thing are added once.",
    "**De-duplicate against the KB** — through T2's `exists()`.",
    "**Build the row** — the next RF id, Date identified in Mr. John's format, status = proposed, evidence, "
    "example, rationale, run id.",
    "**Back up, then write atomically** — copy the KB to `backups/`, write to a temporary file, then swap it in, "
    "so a failure half-way never corrupts the database.",
    "**Log** — one KB_CHANGE_LOG row per added flag.",
])
para("Every skipped candidate comes back with a reason (for example \"near duplicate of RF-0004 'Strange email "
     "address' (score 0.86)\"). `commit=False` is the dry run, and `rollback()` restores the latest backup.")
h2("13.4 How to run")
code("""cd CharlesShalua_COMP248_assignment3
python main.py --reset                    # restore Mr. John's original KB, clear logs and outbox
python main.py --demo retrieve            # prototype tool 1: T2 retrieval
python main.py --demo update              # prototype tool 2: T4 update (dry run, update, rollback)
python main.py --date 2008-08-05          # full morning run on the sample file
python main.py --date 2008-08-05          # run again: idempotent, nothing added, no email
python main.py --show-prompt              # print the prompt sent to the LLM
python main.py --kill-switch on|off       # governance: stop / allow Genius
python test_kb_tools.py                   # 14 automated checks""", size=8)
h2("13.5 Results on the sample data")
para("First run: 26 emails → 15 phishing → 12 candidate red flags → **11 added**, 1 skipped as a near duplicate of "
     "RF-0004 \"Strange email address\" (score 0.86) → one alert drafted To: Customer Service, Cc: Mr. John, with "
     "status PENDING_APPROVAL. Second run on the same file: 0 added, 12 skipped as duplicates, no email.")
table(["ID", "Location", "New red flag", "Emails"], [
    ["RF-0007", "sender", "Sender name copies a well-known brand but the domain is unrelated", "5"],
    ["RF-0008", "sender", "Same sender name used from several unrelated domains", "5"],
    ["RF-0009", "subject", "Words run together without spaces to dodge spam filters", "1"],
    ["RF-0010", "subject", "Emoticons or repeated exclamation marks in the subject", "1"],
    ["RF-0011", "subject", "Vague 'Your order' style subject unrelated to the message", "1"],
    ["RF-0012", "body", "Link points to a website unrelated to the sender's domain", "13"],
    ["RF-0013", "body", "Adult content or sexual-enhancement offer used as bait", "6"],
    ["RF-0014", "body", "Trigger words deliberately misspelt (e.g. 'p0rn', 'creditT')", "2"],
    ["RF-0015", "body", "Offers counterfeit, replica or cheap OEM products", "2"],
    ["RF-0016", "body", "Promises to legally wipe out debt without paying", "1"],
    ["RF-0017", "body", "Random code strings inserted to break spam filters", "1"],
], widths=[0.75, 0.8, 4.2, 0.75], size=9.5)
para("`test_kb_tools.py` checks 14 behaviours on a temporary copy of the KB, and all 14 pass:")
bullets([
    "T2 parses all six messy seed dates and strips the trailing space;",
    "T2 recognises a reworded flag as a near duplicate and a different flag as new;",
    "T2 refuses an invalid location without crashing;",
    "T4's dry run writes nothing;",
    "T4 adds the new flag as 'proposed' and skips the duplicate and the invalid location;",
    "T4 keeps Mr. John's three columns first and his raw dates as written;",
    "T4 is idempotent;",
    "T4's rollback restores the KB byte-for-byte;",
    "T3 refuses a non-JSON answer and rejects invented evidence ids;",
    "T3 counts an injected 'ignore previous instructions';",
    "T3 never puts a receiver address in the prompt.",
])
h2("13.6 Screenshots")
para("The screenshots below are complete Command Prompt windows, captured in this order on the sample data, "
     "starting from Mr. John's original six red flags (`python main.py --reset`).")
screenshot(1, "01_T2_retrieval_demo.png", "python main.py --demo retrieve",
           "Prototype tool 1, T2 RedFlagRetrievalTool: cleaned KB with parsed dates, queries, duplicate checks, "
           "summary, prompt context and a refused invalid input")
screenshot(2, "02_T4_update_demo.png", "python main.py --demo update",
           "Prototype tool 2, T4 RedFlagUpdateTool: dry run, real update (2 added, 5 skipped with reasons), rollback")
screenshot(3, "03_full_run.png", "python main.py --date 2008-08-05",
           "Full morning run: 15 phishing emails, 12 candidates, 11 new red flags added, alert drafted")
screenshot(4, "04_second_run_idempotent.png", "python main.py --date 2008-08-05",
           "Second run on the same file: idempotent, 0 added, no email")
screenshot(5, "05_automated_tests.png", "python test_kb_tools.py", "Automated checks: 14 of 14 pass")

# ---------------------------------------------------------------------------
# 14. Conclusion + references
# ---------------------------------------------------------------------------
h1("14. Conclusion")
para("Genius turns Mr. John's morning routine into a short, governed pipeline. Deterministic tools do what must be "
     "exact — filtering, de-duplication, storage, delivery. The LLM is used once a day for what needs judgement: "
     "spotting attacker techniques in free text. Its knowledge base extends Mr. John's own file rather than "
     "replacing it, and every new red flag carries its evidence and its reason. Nothing leaves the department "
     "without his approval. The prototype shows the two knowledge-base tools working on the real sample data: they "
     "handle messy input, reject duplicates and invalid entries, back up before every write, and are safe to run "
     "twice. The reflection metric (RFAR with its guard metrics) and the sandboxed adaptation loop give a clear "
     "path for Genius to improve over time without giving up control.")
h1("References")
for ref in [
    "Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). Design patterns: Elements of reusable "
    "object-oriented software. Addison-Wesley.",
    "Habayeb, M. (2026). COMP 248 Week 9 lab: Deliberative architecture of an agentic system [Course material]. "
    "Centennial College.",
    "Naser Abdullah Alam. (n.d.). Phishing email dataset [Data set]. Kaggle. "
    "https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset/data",
    "Russell, S., & Norvig, P. (2021). Artificial intelligence: A modern approach (4th ed.). Pearson.",
    "Shukla, A. K. (2025). From AI agents to agentic intelligence: A comparative study of autonomy, adaptation, "
    "and ethical design. SSRN Working Paper 5341168.",
    "Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., Chi, E., Le, Q., & Zhou, D. (2022). "
    "Chain-of-thought prompting elicits reasoning in large language models. Advances in Neural Information "
    "Processing Systems, 35.",
    "Zhao, P., Jin, Z., & Cheng, N. (2023). An in-depth survey of large language model-based artificial "
    "intelligence agents. arXiv:2309.14365.",
]:
    p = para(ref, size=10, after=4)
    p.paragraph_format.left_indent = Inches(0.4)
    p.paragraph_format.first_line_indent = Inches(-0.4)

# page numbers in footer
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer.add_run()
for tag, text in [("begin", None), (None, "PAGE"), ("end", None)]:
    if tag:
        el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), tag); run._r.append(el)
    else:
        el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text; run._r.append(el)

doc.save(OUT)
print("saved", OUT)
