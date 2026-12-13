"""
main.py - Command line entry point for the Genius prototype.

  python main.py --reset                     restore Mr. John's original KB, clear logs/outbox
  python main.py --demo retrieve             prototype tool 1: T2 KB retrieval
  python main.py --demo update               prototype tool 2: T4 KB update + rollback
  python main.py --date 2008-08-05           full morning run on that day's file
  python main.py                             full run on YESTERDAY's file (the scheduled job)
  python main.py --date 2008-08-05 --dry-run sandbox: show what would change, change nothing
  python main.py --date 2008-08-05 --show-prompt   print the prompt sent to the LLM
  python main.py --kill-switch on|off        human override: stop / allow Genius
"""

from __future__ import annotations

import argparse
import shutil
import sys

import pandas as pd

import config
from audit_logger import AuditLogger
from genius_agent import GeniusAgent
from kb_retrieval_tool import RedFlagRetrievalTool
from kb_update_tool import RedFlagUpdateTool
from llm_stub import RuleBasedAnalyzer

pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 60)


def title(text: str) -> None:
    print("\n" + "=" * 78 + f"\n {text}\n" + "=" * 78)


def show(label: str, result) -> None:
    print(f"\n>>> {label}")
    print(f"    {result}")


# ----------------------------------------------------------------------
# Prototype tool 1 demo - T2 RedFlagRetrievalTool
# ----------------------------------------------------------------------
def demo_retrieve() -> None:
    logger = AuditLogger()
    logger.start_run()
    tool = RedFlagRetrievalTool(logger=logger)
    title("PROTOTYPE TOOL 1 of 2 - T2 RedFlagRetrievalTool (knowledge-base retrieval)")

    res = tool.run("get_all")
    show("get_all()  - the whole KB, cleaned (note: messy dates parsed)", res)
    print(res.data[["flag_id", "Location", "Red Flag", "Date identified", "date_parsed", "status"]]
          .to_string(index=False))

    res = tool.run("get_by_location", location="sender")
    show("get_by_location('sender')", res)
    print(res.data[["flag_id", "Location", "Red Flag"]].to_string(index=False))

    res = tool.run("search", keyword="password")
    show("search('password')", res)
    print(res.data[["flag_id", "Location", "Red Flag"]].to_string(index=False))

    for loc, text in [("body", "Ask for password"),
                      ("body", "Asks for the password"),
                      ("sender", "Strange sender email address"),
                      ("subject", "Emoticons or repeated exclamation marks in the subject")]:
        res = tool.run("exists", location=loc, red_flag=text)
        d = res.data
        show(f"exists('{loc}', '{text}')", res)
        print(f"    -> exists={d['exists']}  match={d['match_type']}  "
              f"closest={d['flag_id']} '{d['matched_text']}'  score={d['score']}")

    res = tool.run("summary")
    show("summary()", res)
    for key, value in res.data.items():
        print(f"    {key:<12}: {value}")

    res = tool.run("as_prompt_context")
    show("as_prompt_context()  - text injected into the LLM prompt", res)
    print(res.data)

    res = tool.run("get_by_location", location="attachment")
    show("get_by_location('attachment')  - invalid input is refused, not crashed", res)


# ----------------------------------------------------------------------
# Prototype tool 2 demo - T4 RedFlagUpdateTool
# ----------------------------------------------------------------------
DEMO_CANDIDATES = [
    {"location": "body", "red_flag": "Threatens to close the account within 24 hours",
     "rationale": "Urgency pushes people to act before thinking.",
     "evidence_email_ids": ["DEMO-1"], "example": "Your account will be closed in 24 hours"},
    {"location": "subject", "red_flag": "Fake 'RE:' prefix to look like an ongoing conversation",
     "rationale": "A reply looks trusted.", "evidence_email_ids": ["DEMO-2"], "example": "RE: your invoice"},
    {"location": "body", "red_flag": "Ask for password", "evidence_email_ids": ["DEMO-3"]},
    {"location": "body", "red_flag": "Asks for the password", "evidence_email_ids": ["DEMO-4"]},
    {"location": "attachment", "red_flag": "Unexpected .zip attachment", "evidence_email_ids": ["DEMO-5"]},
    {"location": "subject", "red_flag": "  ", "evidence_email_ids": ["DEMO-6"]},
    {"location": "body", "red_flag": "Threatens to close your account within 24 hours!",
     "evidence_email_ids": ["DEMO-7"]},
]


def demo_update() -> None:
    logger = AuditLogger()
    run_id = logger.start_run()
    retrieval = RedFlagRetrievalTool(logger=logger)
    tool = RedFlagUpdateTool(retrieval, logger=logger)
    title("PROTOTYPE TOOL 2 of 2 - T4 RedFlagUpdateTool (knowledge-base update)")

    before = len(retrieval.load())
    print(f"KB rows before: {before}")
    print("\nCandidate red flags handed to the tool:")
    for c in DEMO_CANDIDATES:
        print(f"  - ({c['location']:<10}) '{c['red_flag']}'")

    res = tool.run("add_red_flags", candidates=DEMO_CANDIDATES, run_id=run_id, commit=False)
    show("add_red_flags(..., commit=False)  - DRY RUN, nothing written", res)

    res = tool.run("add_red_flags", candidates=DEMO_CANDIDATES, run_id=run_id)
    show("add_red_flags(...)  - real update", res)
    for a in res.data["added"]:
        print(f"    + ADDED   {a['flag_id']} ({a['Location']}) {a['Red Flag']}  status={a['status']}")
    for s in res.data["skipped"]:
        print(f"    x SKIPPED ({s['location'] or '-'}) '{s['red_flag']}'  <- {s['reason']}")
    print(f"    backup: {res.data['backup']}")

    kb = retrieval.load()
    print(f"\nKB rows after: {len(kb)}  (last 3 rows below)")
    print(kb[["flag_id", "Location", "Red Flag", "status", "added_by", "Date identified"]]
          .tail(3).to_string(index=False))

    res = tool.run("rollback", run_id=run_id)
    show("rollback()  - human override: undo the demo changes from the latest backup", res)
    print(f"KB rows after rollback: {len(retrieval.load())}  (was {before})")


# ----------------------------------------------------------------------
# Utilities
# ----------------------------------------------------------------------
def reset() -> None:
    shutil.copy2(config.KB_SEED_PATH, config.KB_PATH)
    for folder, pattern in [(config.BACKUP_DIR, "*.csv"), (config.LOG_DIR, "*"), (config.OUTBOX_DIR, "*.eml")]:
        folder.mkdir(parents=True, exist_ok=True)
        for f in folder.glob(pattern):
            f.unlink()
    print(f"Reset done: {config.KB_PATH.name} restored from {config.KB_SEED_PATH.name}; "
          "backups, logs and outbox cleared.")


def kill_switch(state: str) -> None:
    if state == "on":
        config.KILL_SWITCH_PATH.write_text("Genius stopped by a human operator.\n", encoding="utf-8")
        print("Kill switch ON: Genius will refuse to run until it is turned off.")
    else:
        config.KILL_SWITCH_PATH.unlink(missing_ok=True)
        print("Kill switch OFF: Genius may run.")


def show_prompt(file_date: str) -> None:
    from prompts import SYSTEM_PROMPT
    from phishing_filter_tool import PhishingFilterTool
    from red_flag_analyzer_tool import RedFlagAnalyzerTool
    emails = PhishingFilterTool().load_phishing_emails(file_date)["emails"]
    known = RedFlagRetrievalTool().as_prompt_context()
    user_prompt = RedFlagAnalyzerTool(RuleBasedAnalyzer()).build_prompt(emails.head(2), known, file_date)
    title("SYSTEM PROMPT")
    print(SYSTEM_PROMPT)
    title("USER PROMPT (first 2 emails shown)")
    print(user_prompt)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Genius - phishing red-flag assistant (prototype)")
    parser.add_argument("--date", help="date of the email file to review, YYYY-MM-DD (default: yesterday)")
    parser.add_argument("--demo", choices=["retrieve", "update"], help="run one KB tool on its own")
    parser.add_argument("--dry-run", action="store_true", help="sandbox run: change nothing")
    parser.add_argument("--reset", action="store_true", help="restore the original KB and clear logs")
    parser.add_argument("--show-prompt", action="store_true", help="print the LLM prompt and exit")
    parser.add_argument("--kill-switch", choices=["on", "off"], help="stop or allow Genius")
    args = parser.parse_args()

    if not config.KB_PATH.exists():
        shutil.copy2(config.KB_SEED_PATH, config.KB_PATH)

    if args.reset:
        reset()
    elif args.kill_switch:
        kill_switch(args.kill_switch)
    elif args.demo == "retrieve":
        demo_retrieve()
    elif args.demo == "update":
        demo_update()
    elif args.show_prompt:
        show_prompt(args.date or "2008-08-05")
    else:
        record = GeniusAgent(llm=RuleBasedAnalyzer()).run_daily(args.date, dry_run=args.dry_run)
        return 0 if not record["status"].startswith(("FAILED", "STOPPED")) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
