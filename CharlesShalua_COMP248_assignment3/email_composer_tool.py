"""
email_composer_tool.py - Tool T5: drafts the alert email (step c).

The email goes To: Customer Service and Cc: Mr. John. In this prototype it is
saved as an .eml file in data/outbox with the header
X-Genius-Status: PENDING_APPROVAL. Sending (tool T6, SMTP/Microsoft Graph) only
happens after Mr. John approves it: a human-in-the-loop governance hook.
"""

from __future__ import annotations

import textwrap
from email.message import EmailMessage
from pathlib import Path

import config
from base_tool import BaseTool


class EmailComposerTool(BaseTool):
    name = "alert_email_composer"
    description = "Drafts the new-red-flag alert for Customer Service (CC Mr. John)."
    actions = ("compose_alert",)

    def __init__(self, outbox_dir: Path = config.OUTBOX_DIR, logger=None):
        super().__init__(logger)
        self.outbox_dir = Path(outbox_dir)

    def compose_alert(self, new_flags: list, file_date: str, run_id: str, stats: dict) -> dict:
        if not new_flags:
            raise ValueError("no new red flags: an alert must not be drafted")

        to_addr, cc_addr = config.CUSTOMER_SERVICE_ADDRESS, config.MANAGER_ADDRESS
        # Governance hook: only people on the allowlist may ever receive an alert
        for addr in (to_addr, cc_addr):
            if addr not in config.RECIPIENT_ALLOWLIST:
                raise ValueError(f"recipient {addr} is not on the allowlist")

        msg = EmailMessage()
        msg["From"] = config.GENIUS_ADDRESS
        msg["To"] = to_addr
        msg["Cc"] = cc_addr
        msg["Subject"] = f"[Phishing alert] {len(new_flags)} new red flag(s) seen in emails of {file_date}"
        msg["X-Genius-Run-Id"] = run_id
        msg["X-Genius-Status"] = "PENDING_APPROVAL"
        msg.set_content(self._body(new_flags, file_date, stats), cte="8bit")

        self.outbox_dir.mkdir(parents=True, exist_ok=True)
        path = self.outbox_dir / f"alert_{file_date}_{run_id}.eml"
        path.write_bytes(bytes(msg))
        return {"path": _relative(path), "to": to_addr, "cc": cc_addr,
                "subject": msg["Subject"], "status": "PENDING_APPROVAL"}

    @staticmethod
    def _body(new_flags: list, file_date: str, stats: dict) -> str:
        intro = (f"Yesterday's email review ({file_date}) found {stats.get('phishing_emails', '?')} phishing "
                 f"emails out of {stats.get('total_emails', '?')}. Genius identified {len(new_flags)} red "
                 "flag(s) that are NEW to our Red Flag database. Customers may contact you about "
                 "messages like these.")
        lines = ["Hello Customer Service team,", "", textwrap.fill(intro, 76), ""]
        for i, flag in enumerate(new_flags, 1):
            evidence = [x for x in flag["source_email_ids"].split(";") if x]
            lines += [
                textwrap.fill(f"{i}. [{flag['Location'].upper()}] {flag['Red Flag']}", 76,
                              subsequent_indent="   "),
                _field("Why it matters", flag["rationale"]),
                _field("Example", flag["example"]),
                _field("Seen in", f"{len(evidence)} email(s)  (ref {flag['flag_id']})"),
                "",
            ]
        lines += [
            "What to tell customers: ABC will never ask for passwords, payment details or",
            "personal data by email. Do not click links; forward suspicious emails to the",
            "Cybersecurity department.",
            "",
            "Regards,",
            "Genius - AI assistant of the Cybersecurity department",
            "(Drafted automatically; reviewed and approved by Mr. John before sending.)",
        ]
        return "\n".join(lines)


def _field(label: str, value: str) -> str:
    return textwrap.fill(f"{value}", 76, initial_indent=f"   {label:<15}: ", subsequent_indent=" " * 20)


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(config.BASE_DIR))
    except ValueError:
        return str(path)
