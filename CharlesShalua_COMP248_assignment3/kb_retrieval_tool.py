"""
kb_retrieval_tool.py - Tool T2, PROTOTYPE TOOL 1 of 2:
Red Flag knowledge-base RETRIEVAL (pandas).

Genius uses this tool to "acquire the current KB state" (Sensing step of the
Week 9 deliberative architecture) before it reasons about new emails:

  get_all()             the whole KB, cleaned
  get_by_location(loc)  flags for one part of the email: sender | subject | body
  search(keyword)       flags whose text contains a keyword
  exists(loc, text)     is this red flag already known? (exact or near duplicate)
  as_prompt_context()   the known flags as a bullet list for the LLM prompt
  summary()             counts by location and status

The tool is read-only. It never changes the KB; that is T4's job (kb_update_tool.py).
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

import config
from base_tool import BaseTool

# Small words ignored when comparing two red flags ("Ask for password" ~ "Asks for the password")
_STOP_WORDS = {"a", "an", "the", "of", "in", "to", "for", "and", "or", "with",
               "from", "by", "on", "is", "are", "be", "e", "g"}


class RedFlagRetrievalTool(BaseTool):
    name = "red_flag_retrieval"
    description = "Read-only access to the Red Flag knowledge base (Mr. John's database)."
    actions = ("get_all", "get_by_location", "search", "exists", "as_prompt_context", "summary")

    def __init__(self, kb_path: Path = config.KB_PATH, logger=None):
        super().__init__(logger)
        self.kb_path = Path(kb_path)

    # ------------------------------------------------------------------
    # Loading and cleaning (used by every action)
    # ------------------------------------------------------------------
    def load(self) -> pd.DataFrame:
        """Read the KB CSV and return a clean DataFrame.

        The file is read again on every call, so Genius always sees the
        latest state even if Mr. John edits it by hand during the day.
        """
        if not self.kb_path.exists():
            raise FileNotFoundError(f"Red Flag KB not found: {self.kb_path}")

        # utf-8-sig removes the BOM that Excel writes; dtype=str keeps text as text
        kb = pd.read_csv(self.kb_path, encoding="utf-8-sig", dtype=str, keep_default_na=False)
        kb.columns = [c.strip() for c in kb.columns]

        missing = [c for c in config.KB_ORIGINAL_COLUMNS if c not in kb.columns]
        if missing:
            raise ValueError(f"KB file is missing required column(s): {missing}")

        # Clean the original columns: trim spaces ("Promise significant price "),
        # make locations lower case and drop blank rows.
        for col in config.KB_ORIGINAL_COLUMNS:
            kb[col] = kb[col].astype(str).str.strip()
        kb["Location"] = kb["Location"].str.lower()
        kb = kb[kb["Red Flag"] != ""].reset_index(drop=True)

        # Mr. John's original file has only 3 columns: add the extended ones.
        for col, default in config.KB_EXTENDED_DEFAULTS.items():
            if col not in kb.columns:
                kb[col] = default
            elif col in ("status", "added_by"):
                kb[col] = kb[col].replace("", default)

        kb = _assign_missing_ids(kb)
        kb["date_parsed"] = parse_identified_dates(kb["Date identified"])
        kb["normalized"] = kb["Red Flag"].map(normalize_text)
        return kb

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def get_all(self) -> pd.DataFrame:
        return self._public(self.load())

    def get_by_location(self, location: str) -> pd.DataFrame:
        location = str(location).strip().lower()
        if location not in config.ALLOWED_LOCATIONS:
            raise ValueError(f"location must be one of {config.ALLOWED_LOCATIONS}, got '{location}'")
        kb = self.load()
        return self._public(kb[kb["Location"] == location])

    def search(self, keyword: str) -> pd.DataFrame:
        kb = self.load()
        mask = kb["Red Flag"].str.contains(str(keyword), case=False, regex=False)
        return self._public(kb[mask])

    def exists(self, location: str, red_flag: str, threshold: float = None,
               kb: pd.DataFrame = None) -> dict:
        """Is this red flag already in the KB for this location?

        Two checks, as in the design:
          exact - same text after normalising case, punctuation and spaces
          near  - similarity >= threshold (catches rewordings such as
                  "Strange sender email address" vs "Strange email address")
        Only flags with the same location are compared: a typo in the
        subject is a different red flag from a typo in the sender address.
        """
        threshold = config.DUPLICATE_THRESHOLD if threshold is None else threshold
        kb = self.load() if kb is None else kb
        location = str(location).strip().lower()
        same_location = kb[kb["Location"] == location]

        best = {"exists": False, "match_type": "none", "flag_id": None,
                "matched_text": None, "score": 0.0}
        for _, row in same_location.iterrows():
            score = similarity(red_flag, row["Red Flag"])
            if score > best["score"]:
                best.update(flag_id=row["flag_id"], matched_text=row["Red Flag"], score=round(score, 2))

        if best["matched_text"] is not None and normalize_text(red_flag) == normalize_text(best["matched_text"]):
            best.update(exists=True, match_type="exact")
        elif best["score"] >= threshold:
            best.update(exists=True, match_type="near")
        return best

    def as_prompt_context(self) -> str:
        """Known red flags as plain text, ready to paste into the LLM prompt."""
        kb = self.load()
        kb = kb[kb["status"] != "rejected"]
        lines = [f"- [{fid}] ({loc}) {flag}"
                 for fid, loc, flag in zip(kb["flag_id"], kb["Location"], kb["Red Flag"])]
        return "\n".join(lines) if lines else "- (the knowledge base is empty)"

    def summary(self) -> dict:
        kb = self.load()
        return {
            "total": int(len(kb)),
            "by_location": kb["Location"].value_counts().to_dict(),
            "by_status": kb["status"].value_counts().to_dict(),
            "added_by": kb["added_by"].value_counts().to_dict(),
            "oldest": str(kb["date_parsed"].min().date()) if kb["date_parsed"].notna().any() else None,
            "newest": str(kb["date_parsed"].max().date()) if kb["date_parsed"].notna().any() else None,
        }

    @staticmethod
    def _public(kb: pd.DataFrame) -> pd.DataFrame:
        """Hide helper columns from callers."""
        return kb[config.KB_COLUMNS + ["date_parsed"]].reset_index(drop=True)


# ----------------------------------------------------------------------
# Helpers (shared with T4)
# ----------------------------------------------------------------------
def parse_identified_dates(raw: pd.Series) -> pd.Series:
    """Parse dates such as 'Wedensday, 17 Aug 2005 16:31:02 -0700'.

    Mr. John's file has a misspelt weekday ('Wedensday') and invalid UTC
    offsets ('-0701' ... '-0705'), so a strict parser fails. We take only the
    'DD Mon YYYY HH:MM:SS' part and keep the raw text in its own column.
    """
    core = raw.astype(str).str.extract(r"(\d{1,2} [A-Za-z]{3} \d{4} \d{2}:\d{2}:\d{2})", expand=False)
    return pd.to_datetime(core, format="%d %b %Y %H:%M:%S", errors="coerce")


def normalize_text(text: str) -> str:
    text = re.sub(r"[^a-z0-9 ]+", " ", str(text).lower())
    return " ".join(text.split())


def _key_words(text: str) -> set:
    words = set()
    for word in normalize_text(text).split():
        if word in _STOP_WORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]                      # passwords -> password
        words.add(word)
    return words


def similarity(a: str, b: str) -> float:
    """0..1 score: the higher of character similarity and key-word overlap."""
    na, nb = normalize_text(a), normalize_text(b)
    if na == nb:
        return 1.0
    char_score = SequenceMatcher(None, na, nb).ratio()
    wa, wb = _key_words(a), _key_words(b)
    word_score = len(wa & wb) / len(wa | wb) if (wa | wb) else 0.0
    return max(char_score, word_score)


def _assign_missing_ids(kb: pd.DataFrame) -> pd.DataFrame:
    """Give RF-0001 style ids to rows that have none (e.g. Mr. John's originals)."""
    numbers = kb["flag_id"].str.extract(r"RF-(\d+)", expand=False).dropna().astype(int)
    next_no = (numbers.max() + 1) if len(numbers) else 1
    for idx in kb.index[kb["flag_id"] == ""]:
        kb.at[idx, "flag_id"] = f"RF-{next_no:04d}"
        next_no += 1
    return kb
