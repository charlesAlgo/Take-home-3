"""
phishing_filter_tool.py - Tool T1: daily file loader and phishing filter.

Step (a) of Genius's goal: open the previous day's flat file produced by the
ML classifier, check it has the expected columns, and keep only the rows
labelled as phishing (label == 1).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

import config
from base_tool import BaseTool


class PhishingFilterTool(BaseTool):
    name = "phishing_filter"
    description = "Loads the previous day's classified email CSV and keeps the phishing emails."
    actions = ("load_phishing_emails",)

    def __init__(self, input_dir: Path = config.INPUT_DIR, logger=None):
        super().__init__(logger)
        self.input_dir = Path(input_dir)

    def resolve_file(self, file_date: date) -> Path:
        return self.input_dir / config.EMAIL_FILE_PATTERN.format(date=file_date.isoformat())

    def load_phishing_emails(self, file_date=None) -> dict:
        # "Every morning, check the PREVIOUS day's file": default is yesterday
        if file_date is None:
            file_date = date.today() - timedelta(days=1)
        elif isinstance(file_date, str):
            file_date = datetime.strptime(file_date, "%Y-%m-%d").date()

        path = self.resolve_file(file_date)
        if not path.exists():
            raise FileNotFoundError(f"no email file for {file_date} (expected {path.name})")

        emails = pd.read_csv(path, dtype=str, keep_default_na=False)
        emails.columns = [c.strip().lower() for c in emails.columns]

        # Governance hook: validate the input contract before trusting it
        missing = [c for c in config.EMAIL_COLUMNS if c not in emails.columns]
        if missing:
            raise ValueError(f"{path.name} is missing column(s): {missing}")

        # Stable id per email, based on its row in the original file (provenance)
        emails.insert(0, "email_id", [f"E{file_date:%Y%m%d}-{i + 1:03d}" for i in range(len(emails))])

        emails["label"] = pd.to_numeric(emails["label"], errors="coerce")
        bad_labels = int(emails["label"].isna().sum())
        phishing = emails[emails["label"] == config.PHISHING_LABEL].copy()

        # Short, single-line body for the LLM prompt (cost and context-size control)
        phishing["body_excerpt"] = (phishing["body"].str.split().str.join(" ")
                                    .str.slice(0, config.BODY_EXCERPT_CHARS))
        return {
            "file": path.name,
            "file_date": file_date.isoformat(),
            "total_emails": int(len(emails)),
            "phishing_emails": int(len(phishing)),
            "legitimate_emails": int((emails["label"] == 0).sum()),
            "unreadable_labels": bad_labels,
            "emails": phishing.reset_index(drop=True),
        }
