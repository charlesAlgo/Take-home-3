# Genius: phishing red-flag assistant (prototype)

COMP 248 Take-home #3 · Charles Shalua

Every morning Genius:

- **a.** reads the previous day's classified email file and keeps the phishing emails;
- **b.** uses an LLM to find red flags that are **new** to Mr. John's Red Flag database;
- **c.** drafts an alert to Customer Service (CC Mr. John), but only when something new was found.

The full design is in `CharlesShalua_COMP248_Assignment3_Report.docx`.

## The two prototype tools (graded)

| Tool | File | Purpose |
|---|---|---|
| **T2 RedFlagRetrievalTool** | `kb_retrieval_tool.py` | Knowledge-base **retrieval**: `get_all`, `get_by_location`, `search`, `exists` (duplicate check), `as_prompt_context`, `summary` |
| **T4 RedFlagUpdateTool** | `kb_update_tool.py` | Knowledge-base **update**: `add_red_flags` (validate, de-duplicate, back up, atomic write, change log), `rollback`, `list_backups` |

Both tools use pandas. The other files exist so that the whole flow can be shown working:

| File | Role |
|---|---|
| `base_tool.py` | `BaseTool` (Template Method: check, run, log) and `ToolResult` |
| `phishing_filter_tool.py` | T1: load yesterday's CSV, check its columns, keep `label == 1` |
| `red_flag_analyzer_tool.py` | T3: builds the prompt (receiver removed for PII), calls the LLM, checks its JSON |
| `llm_stub.py` | `LLMClient` interface, `RuleBasedAnalyzer` (offline stand-in), `GroqLLMClient` (production option) |
| `prompts.py` | System prompt and user prompt template |
| `email_composer_tool.py` | T5: writes the alert `.eml` to `data/outbox` with status PENDING_APPROVAL |
| `audit_logger.py` | T7: `run_log.csv` and `tool_calls.jsonl` |
| `genius_agent.py` | `GeniusAgent`: the sequential plan a → b1 → b2 → b3 → c |
| `main.py` | Command line |
| `config.py` | Paths, recipients, allowlist, thresholds |
| `test_kb_tools.py` | 14 automated checks of T2, T4 and the LLM-output guards (uses a temp copy of the KB) |

## Requirements

Python 3.9 or newer with `pandas` (included in Anaconda). No API key is needed, because the LLM step uses an
offline stand-in.

## How to run

```bash
cd CharlesShalua_COMP248_assignment3

python main.py --reset                  # restore Mr. John's original KB, clear logs/outbox/backups
python main.py --demo retrieve          # prototype tool 1: T2 retrieval
python main.py --demo update            # prototype tool 2: T4 update (dry run, update, rollback)
python main.py --date 2008-08-05        # full morning run on the sample file
python main.py --date 2008-08-05        # again: idempotent (0 added, no email)
python main.py --date 2008-08-05 --dry-run    # sandbox: report only, change nothing
python main.py --show-prompt            # print the prompt sent to the LLM
python main.py --kill-switch on         # governance: Genius refuses to run
python main.py --kill-switch off
python main.py                          # the scheduled job: yesterday's file (fails cleanly if missing)
python test_kb_tools.py                 # 14 automated checks
```

## Data

```
data/input/emails_2008-08-05.csv          the assignment's Sample.csv, named as a daily drop
data/knowledge_base/red_flags_seed.csv    the assignment's Red Flag.csv (never modified)
data/knowledge_base/red_flags.csv         the live KB that Genius reads and updates
data/knowledge_base/backups/              a snapshot before every write (for rollback)
data/logs/run_log.csv                     one row per run
data/logs/tool_calls.jsonl                every tool call and reasoning step
data/logs/kb_change_log.csv               every ADD / ROLLBACK
data/outbox/alert_<date>_<run>.eml        drafted alert (PENDING_APPROVAL)
```

## Diagrams

`diagrams/` holds the architecture, data model (ER), class, interaction (sequence) and reflection-workflow
diagrams as PNG files. The ER, class and sequence diagrams also have their Mermaid sources (`.mmd`).
