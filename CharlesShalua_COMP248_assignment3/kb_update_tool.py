"""
kb_update_tool.py - Tool T4, PROTOTYPE TOOL 2 of 2:
Red Flag knowledge-base UPDATE (pandas).

Genius uses this tool in the Plan Execution step to write the new red flags
the LLM found back into Mr. John's database ("Update Environment" arrow in the
Week 9 architecture).

  add_red_flags(candidates)  validate -> de-duplicate -> back up -> write -> log
  rollback(backup_file)      restore the KB from a backup (human override)
  list_backups()             the snapshots available for rollback

Safety rules built into the tool (governance hooks):
  * only sender / subject / body locations, no empty or very short flags
  * no duplicates: exact or near matches, against the KB and within the batch
  * at most MAX_NEW_FLAGS_PER_RUN new flags per run
  * a backup before every write, an atomic write, and a change-log entry
  * new flags enter with status "proposed" until Mr. John approves them
  * commit=False gives a dry run (sandbox): it reports what WOULD change
"""

from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

import config
from base_tool import BaseTool
from kb_retrieval_tool import RedFlagRetrievalTool, similarity

CHANGE_LOG_COLUMNS = ["timestamp", "run_id", "action", "flag_id", "location",
                      "red_flag", "source_email_ids", "added_by", "backup_file"]


class RedFlagUpdateTool(BaseTool):
    name = "red_flag_update"
    description = "Adds new, validated, de-duplicated red flags to the knowledge base."
    actions = ("add_red_flags", "rollback", "list_backups")

    def __init__(self, retrieval: RedFlagRetrievalTool, kb_path: Path = config.KB_PATH,
                 backup_dir: Path = config.BACKUP_DIR,
                 change_log_path: Path = config.KB_CHANGE_LOG_PATH, logger=None):
        super().__init__(logger)
        self.retrieval = retrieval            # T2 is reused for the duplicate check
        self.kb_path = Path(kb_path)
        self.backup_dir = Path(backup_dir)
        self.change_log_path = Path(change_log_path)

    # ------------------------------------------------------------------
    # Action 1: add new red flags
    # ------------------------------------------------------------------
    def add_red_flags(self, candidates: list, run_id: str = "MANUAL",
                      added_by: str = "Genius", commit: bool = True) -> dict:
        kb = self.retrieval.load()                 # current KB state (T2)
        accepted, skipped = [], []
        next_no = _next_flag_number(kb)

        for cand in candidates:
            location = str(cand.get("location", "")).strip().lower()
            text = " ".join(str(cand.get("red_flag", "")).split())

            # Step 1 - validate
            reason = self._validate(location, text, len(accepted))
            if reason:
                skipped.append({"location": location, "red_flag": text, "reason": reason})
                continue

            # Step 2a - duplicate inside this batch?
            twin = next((a for a in accepted if a["Location"] == location
                         and similarity(text, a["Red Flag"]) >= config.DUPLICATE_THRESHOLD), None)
            if twin:
                skipped.append({"location": location, "red_flag": text,
                                "reason": f"duplicate within batch of {twin['flag_id']}"})
                continue

            # Step 2b - already in the knowledge base? (T2 does the check)
            match = self.retrieval.exists(location, text, kb=kb)
            if match["exists"]:
                known = "" if match["match_type"] == "exact" else f" '{match['matched_text']}'"
                skipped.append({"location": location, "red_flag": text,
                                "reason": f"{match['match_type']} duplicate of {match['flag_id']}{known} "
                                          f"(score {match['score']:.2f})"})
                continue

            # Step 3 - build the new KB row
            accepted.append({
                "Location": location,
                "Red Flag": text,
                "Date identified": datetime.now().astimezone().strftime(config.KB_DATE_FORMAT),
                "flag_id": f"RF-{next_no:04d}",
                "status": "proposed",               # human-in-the-loop: John approves later
                "added_by": added_by,
                "source_email_ids": ";".join(map(str, cand.get("evidence_email_ids", []))),
                "example": str(cand.get("example", ""))[:120],
                "rationale": str(cand.get("rationale", ""))[:300],
                "run_id": run_id,
            })
            next_no += 1

        result = {"added": accepted, "skipped": skipped, "backup": None, "committed": False}
        if not accepted or not commit:
            return result                           # nothing to write, or dry run

        # Step 4 - back up, then write atomically, then log every change
        backup = self._backup()
        new_kb = pd.concat([kb[config.KB_COLUMNS], pd.DataFrame(accepted)[config.KB_COLUMNS]],
                           ignore_index=True)
        self._atomic_write(new_kb)
        self._log_changes("ADD", accepted, run_id, backup)
        result.update(backup=backup.name, committed=True)
        return result

    # ------------------------------------------------------------------
    # Action 2: rollback (governance: human override / undo)
    # ------------------------------------------------------------------
    def rollback(self, backup_file: str = None, run_id: str = "MANUAL") -> dict:
        backups = self.list_backups()
        if not backups:
            raise FileNotFoundError("no backups available to roll back to")
        chosen = self.backup_dir / (backup_file or backups[-1])
        if not chosen.exists():
            raise FileNotFoundError(f"backup not found: {chosen.name}")

        tmp = self.kb_path.with_suffix(".tmp")
        shutil.copy2(chosen, tmp)
        os.replace(tmp, self.kb_path)
        self._log_changes("ROLLBACK", [{"Location": "", "Red Flag": f"restored {chosen.name}",
                                        "flag_id": "", "source_email_ids": "", "added_by": "Mr. John"}],
                          run_id, chosen)
        return {"restored_from": chosen.name, "rows_now": len(self.retrieval.load())}

    def list_backups(self) -> list:
        if not self.backup_dir.exists():
            return []
        return sorted(p.name for p in self.backup_dir.glob("red_flags_*.csv"))

    # ------------------------------------------------------------------
    # Internal steps
    # ------------------------------------------------------------------
    @staticmethod
    def _validate(location: str, text: str, accepted_so_far: int) -> str:
        if location not in config.ALLOWED_LOCATIONS:
            return f"invalid location '{location}' (allowed: {', '.join(config.ALLOWED_LOCATIONS)})"
        if len(text) < config.MIN_FLAG_LENGTH:
            return "empty or too short"
        if accepted_so_far >= config.MAX_NEW_FLAGS_PER_RUN:
            return f"daily cap of {config.MAX_NEW_FLAGS_PER_RUN} new flags reached"
        return ""

    def _backup(self) -> Path:
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        target = self.backup_dir / f"red_flags_{stamp}.csv"
        shutil.copy2(self.kb_path, target)
        return target

    def _atomic_write(self, kb: pd.DataFrame) -> None:
        """Write to a temporary file first, then swap it in.
        If anything fails half-way, the old KB is still intact."""
        tmp = self.kb_path.with_suffix(".tmp")
        kb.to_csv(tmp, index=False, encoding="utf-8-sig")   # BOM so Excel opens it cleanly
        os.replace(tmp, self.kb_path)

    def _log_changes(self, action: str, rows: list, run_id: str, backup: Path) -> None:
        log = pd.DataFrame([{
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "run_id": run_id,
            "action": action,
            "flag_id": r.get("flag_id", ""),
            "location": r.get("Location", ""),
            "red_flag": r.get("Red Flag", ""),
            "source_email_ids": r.get("source_email_ids", ""),
            "added_by": r.get("added_by", ""),
            "backup_file": Path(backup).name,
        } for r in rows], columns=CHANGE_LOG_COLUMNS)
        self.change_log_path.parent.mkdir(parents=True, exist_ok=True)
        log.to_csv(self.change_log_path, mode="a", index=False,
                   header=not self.change_log_path.exists(), encoding="utf-8")


def _next_flag_number(kb: pd.DataFrame) -> int:
    numbers = kb["flag_id"].str.extract(r"RF-(\d+)", expand=False).dropna().astype(int)
    return int(numbers.max()) + 1 if len(numbers) else 1
