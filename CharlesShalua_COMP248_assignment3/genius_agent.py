"""
genius_agent.py - GeniusAgent, the orchestrator (design pattern: Facade).

Genius works SEQUENTIALLY, following the Week 9 deliberative architecture:

  Input            : the 07:00 schedule + yesterday's classified email file
  Sensing          : a  - load the file, keep the phishing emails      (T1 phishing_filter)
                     b1 - acquire the current Red Flag KB state        (T2 red_flag_retrieval)  *prototype tool 1*
  Knowledge update : the phishing emails become today's working memory
  Planning/Reason. : b2 - LLM thinks step by step to find NEW flags    (T3 llm_red_flag_analyzer)
  Plan execution   : b3 - validate, de-duplicate, store new flags      (T4 red_flag_update)     *prototype tool 2*
                     c  - only if new flags exist, draft the alert     (T5 alert_email_composer)
  Output           : alert email (pending Mr. John's approval) + run log (T7 audit_logger)
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import config
from audit_logger import AuditLogger
from email_composer_tool import EmailComposerTool
from kb_retrieval_tool import RedFlagRetrievalTool
from kb_update_tool import RedFlagUpdateTool
from llm_stub import LLMClient, RuleBasedAnalyzer
from phishing_filter_tool import PhishingFilterTool
from red_flag_analyzer_tool import RedFlagAnalyzerTool

PLAN = [
    ("a ", "Sensing        | load yesterday's file, keep phishing emails   -> phishing_filter"),
    ("b1", "Sensing        | acquire the current Red Flag KB state         -> red_flag_retrieval"),
    ("b2", "Reasoning      | LLM looks for NEW red flags, step by step      -> llm_red_flag_analyzer"),
    ("b3", "Plan execution | validate, de-duplicate, store new red flags   -> red_flag_update"),
    ("c ", "Plan execution | IF new flags: draft alert to CS, CC Mr. John  -> alert_email_composer"),
]


class GeniusAgent:
    def __init__(self, llm: LLMClient = None, logger: AuditLogger = None):
        self.logger = logger or AuditLogger()
        self.filter_tool = PhishingFilterTool(logger=self.logger)
        self.retrieval_tool = RedFlagRetrievalTool(logger=self.logger)              # T2 (prototype tool 1)
        self.update_tool = RedFlagUpdateTool(self.retrieval_tool, logger=self.logger)  # T4 (prototype tool 2)
        self.analyzer_tool = RedFlagAnalyzerTool(llm or RuleBasedAnalyzer(), logger=self.logger)
        self.email_tool = EmailComposerTool(logger=self.logger)
        # Tool registry: every capability Genius has, by name
        self.tools = {t.name: t for t in (self.filter_tool, self.retrieval_tool, self.update_tool,
                                          self.analyzer_tool, self.email_tool)}

    # ------------------------------------------------------------------
    def run_daily(self, file_date: str = None, dry_run: bool = False) -> dict:
        run_id = self.logger.start_run()
        record = {"run_id": run_id, "started_at": _now(), "email_file_date": file_date or "yesterday"}
        _banner(f"GENIUS - daily phishing red-flag review   {run_id}" + ("   [DRY RUN]" if dry_run else ""))

        # Governance hook: kill switch (human override)
        if config.KILL_SWITCH_PATH.exists():
            self.logger.trace("stop", "KILL_SWITCH file found - Genius will not act today.")
            return self._finish(record, "STOPPED_BY_KILL_SWITCH")

        print("PLAN (sequential: a -> b -> c)")
        for step, text in PLAN:
            print(f"  {step}  {text}")
        print("-" * 78)

        # ---- a: Sensing - phishing emails ---------------------------------
        res = self.filter_tool.run("load_phishing_emails", file_date=file_date)
        if not res.ok:
            self.logger.trace("a", f"cannot continue: {res.message}")
            return self._finish(record, "FAILED_INPUT", notes=res.message)
        info = res.data
        record.update(email_file_date=info["file_date"], total_emails=info["total_emails"],
                      phishing_emails=info["phishing_emails"])
        self.logger.trace("a", f"{info['file']}: {info['total_emails']} emails -> "
                               f"{info['phishing_emails']} phishing, {info['legitimate_emails']} legitimate")
        if info["phishing_emails"] == 0:
            self.logger.trace("a", "no phishing emails yesterday - nothing to analyse.")
            return self._finish(record, "NO_PHISHING")

        # ---- b1: Sensing - current knowledge-base state --------------------
        res = self.retrieval_tool.run("as_prompt_context")
        if not res.ok:
            self.logger.trace("b1", f"cannot read the KB: {res.message}")
            return self._finish(record, "FAILED_KB_READ", notes=res.message)
        known_flags = res.data
        self.logger.trace("b1", f"knowledge base holds {len(known_flags.splitlines())} known red flags")

        # ---- b2: Planning & reasoning - LLM -------------------------------
        res = self.analyzer_tool.run("analyze", emails=info["emails"], known_flags=known_flags,
                                     file_date=info["file_date"])
        if not res.ok:
            self.logger.trace("b2", f"LLM answer rejected: {res.message}")
            return self._finish(record, "FAILED_LLM", notes=res.message)
        analysis = res.data
        candidates = analysis["candidates"]
        record["candidates"] = len(candidates)
        self.logger.trace("b2", f"LLM = {analysis['llm']}; prompt {analysis['prompt_chars']} chars")
        self.logger.trace("b2", f"LLM summary: {analysis['reasoning_summary']}")
        self.logger.trace("b2", f"{len(candidates)} candidate red flags, {len(analysis['rejected'])} rejected "
                                f"by output checks, {analysis['injection_warnings']} prompt-injection warnings")
        for c in candidates:
            print(f"        - ({c['location']:<7}) {c['red_flag']}  [{_plural(len(c['evidence_email_ids']), 'email')}]")

        # ---- b3: Plan execution - update the knowledge base ----------------
        res = self.update_tool.run("add_red_flags", candidates=candidates, run_id=run_id, commit=not dry_run)
        if not res.ok:
            self.logger.trace("b3", f"KB update failed: {res.message}")
            return self._finish(record, "FAILED_KB_UPDATE", notes=res.message)
        added, skipped = res.data["added"], res.data["skipped"]
        record.update(added=len(added), skipped=len(skipped))
        verb = "would add" if dry_run else "added"
        self.logger.trace("b3", f"{verb} {len(added)} new red flag(s), skipped {len(skipped)}")
        for a in added:
            print(f"        + {a['flag_id']} ({a['Location']:<7}) {a['Red Flag']}")
        for s in skipped:
            print(f"        x ({s['location']:<7}) {s['red_flag']}  <- {s['reason']}")
        if res.data["backup"]:
            self.logger.trace("b3", f"backup saved: {Path(res.data['backup']).name}")

        # ---- c: Plan execution - alert only when something is new -----------
        if dry_run:
            self.logger.trace("c", "dry run: nothing written, no email drafted.")
            return self._finish(record, "DRY_RUN")
        if not added:
            self.logger.trace("c", "no NEW red flags -> no email to Customer Service (log only).")
            record["alert_drafted"] = False
            return self._finish(record, "SUCCESS_NO_NEW_FLAGS")

        stats = {"total_emails": info["total_emails"], "phishing_emails": info["phishing_emails"]}
        res = self.email_tool.run("compose_alert", new_flags=added, file_date=info["file_date"],
                                  run_id=run_id, stats=stats)
        if not res.ok:
            self.logger.trace("c", f"alert not drafted: {res.message}")
            return self._finish(record, "FAILED_ALERT", notes=res.message)
        record.update(alert_drafted=True, alert_path=res.data["path"])
        self.logger.trace("c", f"alert drafted To: {res.data['to']}  Cc: {res.data['cc']}")
        self.logger.trace("c", f"status {res.data['status']} -> {Path(res.data['path']).name}")
        return self._finish(record, "SUCCESS_NEW_FLAGS")

    # ------------------------------------------------------------------
    def _finish(self, record: dict, status: str, notes: str = "") -> dict:
        record.update(status=status, finished_at=_now(), notes=notes)
        self.logger.log_run(record)
        print("-" * 78)
        print(f"RUN STATUS: {status}   (logged to data/logs/run_log.csv and tool_calls.jsonl)")
        return record


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _banner(title: str) -> None:
    print("=" * 78)
    print(" " + title)
    print("=" * 78)
