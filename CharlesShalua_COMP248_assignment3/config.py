"""
config.py - Environment configuration for Genius (procedural memory).

Everything Genius needs to know about its environment lives here, so the
tools contain no hard-coded paths, people or thresholds:
  * where the daily classified-email files arrive and where the Red Flag
    knowledge base (KB) and logs are kept,
  * who receives the alert (Customer Service, CC Mr. John),
  * the governance limits (allowed locations, duplicate threshold, daily cap).
"""

from pathlib import Path

# --------------------------------------------------------------------------
# Paths (all relative to this file, so the project runs from any folder)
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

INPUT_DIR = DATA_DIR / "input"                       # daily CSV drop folder
EMAIL_FILE_PATTERN = "emails_{date}.csv"             # date = YYYY-MM-DD

KB_DIR = DATA_DIR / "knowledge_base"
KB_PATH = KB_DIR / "red_flags.csv"                   # live Red Flag KB
KB_SEED_PATH = KB_DIR / "red_flags_seed.csv"         # Mr. John's original file
BACKUP_DIR = KB_DIR / "backups"                      # snapshot before each write

LOG_DIR = DATA_DIR / "logs"
RUN_LOG_PATH = LOG_DIR / "run_log.csv"               # one row per daily run
TOOL_CALL_LOG_PATH = LOG_DIR / "tool_calls.jsonl"    # every tool call (provenance)
KB_CHANGE_LOG_PATH = LOG_DIR / "kb_change_log.csv"   # every KB add / rollback

OUTBOX_DIR = DATA_DIR / "outbox"                     # drafted alert emails
KILL_SWITCH_PATH = DATA_DIR / "KILL_SWITCH"          # if this file exists, Genius stops

# --------------------------------------------------------------------------
# Daily email file (input contract with the ML classifier)
# --------------------------------------------------------------------------
EMAIL_COLUMNS = ["sender", "receiver", "date", "subject", "body", "label"]
PHISHING_LABEL = 1
BODY_EXCERPT_CHARS = 400          # how much body text is sent to the LLM per email

# --------------------------------------------------------------------------
# Red Flag knowledge base schema
# --------------------------------------------------------------------------
# Mr. John's original three columns stay first and unchanged, so his existing
# file and habits keep working. Genius appends extra columns on the right.
KB_ORIGINAL_COLUMNS = ["Location", "Red Flag", "Date identified"]
KB_EXTENDED_DEFAULTS = {
    "flag_id": "",                # RF-0001 ...
    "status": "approved",         # approved | proposed | rejected
    "added_by": "Mr. John",       # Mr. John | Genius
    "source_email_ids": "",       # evidence: which emails showed the flag
    "example": "",                # short example taken from an email
    "rationale": "",              # why the LLM thinks it is a red flag
    "run_id": "",                 # which Genius run added it
}
KB_COLUMNS = KB_ORIGINAL_COLUMNS + list(KB_EXTENDED_DEFAULTS)

# A red flag must point at a part of the email the file actually contains.
ALLOWED_LOCATIONS = ("sender", "subject", "body")
MIN_FLAG_LENGTH = 5               # characters
DUPLICATE_THRESHOLD = 0.75        # similarity >= this means "already known"
MAX_NEW_FLAGS_PER_RUN = 15        # governance cap on KB growth per day

# Date format already used in Mr. John's file, e.g. "Monday, 02 May 2005 16:31:02 -0700"
KB_DATE_FORMAT = "%A, %d %b %Y %H:%M:%S %z"

# --------------------------------------------------------------------------
# People (fictional company ABC; reserved .example domain)
# --------------------------------------------------------------------------
GENIUS_ADDRESS = "genius@abc-company.example"
CUSTOMER_SERVICE_ADDRESS = "customer.service@abc-company.example"
MANAGER_ADDRESS = "john.cybersecurity@abc-company.example"     # Mr. John
RECIPIENT_ALLOWLIST = {CUSTOMER_SERVICE_ADDRESS, MANAGER_ADDRESS}
