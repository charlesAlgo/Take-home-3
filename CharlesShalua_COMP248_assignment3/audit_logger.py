"""
audit_logger.py - Tool T7: the audit trail (episodic memory + decision provenance).

Two log files:
  * tool_calls.jsonl  one JSON line per tool call or reasoning step, so anyone can
                      replay what Genius did, with which inputs, and what came back.
  * run_log.csv       one row per daily run (the episodic memory of the agent;
                      later used for the reflection metric).
"""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

import config

RUN_LOG_COLUMNS = [
    "run_id", "started_at", "finished_at", "email_file_date", "status",
    "total_emails", "phishing_emails", "candidates", "added", "skipped",
    "alert_drafted", "alert_path", "notes",
]


class AuditLogger:
    def __init__(self, log_dir: Path = config.LOG_DIR, echo: bool = True):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.tool_log = self.log_dir / config.TOOL_CALL_LOG_PATH.name
        self.run_log = self.log_dir / config.RUN_LOG_PATH.name
        self.echo = echo
        self.run_id = "NO-RUN"

    def start_run(self) -> str:
        self.run_id = datetime.now().strftime("RUN-%Y%m%d-%H%M%S")
        return self.run_id

    # ---- per tool call ----------------------------------------------------
    def log_tool_call(self, result, params: dict) -> None:
        self._append_json({
            "type": "tool_call",
            "run_id": self.run_id,
            "tool": result.tool,
            "action": result.action,
            "ok": result.ok,
            "params": {k: _short(v) for k, v in params.items()},
            "result": result.message,
            "duration_ms": result.duration_ms,
        })

    # ---- reasoning trace (the agent's numbered steps) --------------------
    def trace(self, step: str, message: str) -> None:
        if self.echo:
            print(f"  [{step}] {message}")
        self._append_json({"type": "trace", "run_id": self.run_id, "step": step, "message": message})

    # ---- per run ----------------------------------------------------------
    def log_run(self, record: dict) -> None:
        new_file = not self.run_log.exists()
        with open(self.run_log, "a", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=RUN_LOG_COLUMNS, extrasaction="ignore")
            if new_file:
                writer.writeheader()
            writer.writerow({col: record.get(col, "") for col in RUN_LOG_COLUMNS})

    def _append_json(self, entry: dict) -> None:
        entry = {"ts": datetime.now().isoformat(timespec="seconds"), **entry}
        with open(self.tool_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _short(value, limit: int = 80) -> str:
    """Keep log lines small: describe tables and lists instead of dumping them."""
    if isinstance(value, pd.DataFrame):
        return f"<DataFrame {value.shape[0]}x{value.shape[1]}>"
    if isinstance(value, (list, tuple)):
        return f"<{type(value).__name__} of {len(value)}>"
    text = str(value)
    return text if len(text) <= limit else text[:limit] + "..."
