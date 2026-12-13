"""
red_flag_analyzer_tool.py - Tool T3: LLM red-flag analyzer (step b).

Wraps the LLM so that the agent gets back clean, checked candidates:
  1. build the prompt: known red flags (T2) + phishing emails (T1)
     - PII minimisation: the receiver column (ABC employees) is never sent
  2. call the LLM (any LLMClient: offline stand-in or a real model)
  3. check the answer before anything else uses it
     - must be valid JSON in the agreed format
     - every evidence email id must exist (blocks invented evidence)
     - emails that try to give the model instructions are counted and logged
"""

from __future__ import annotations

import json
import re

import pandas as pd

from base_tool import BaseTool
from llm_stub import LLMClient
from prompts import SYSTEM_PROMPT, USER_TEMPLATE

INJECTION_PATTERN = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above) instructions|you are now|system prompt|"
    r"disregard (?:the|your) (?:rules|instructions)", re.I)


class RedFlagAnalyzerTool(BaseTool):
    name = "llm_red_flag_analyzer"
    description = "Asks the LLM to find new red flags in the phishing emails and checks its answer."
    actions = ("analyze", "build_prompt")

    def __init__(self, llm: LLMClient, logger=None):
        super().__init__(logger)
        self.llm = llm

    def build_prompt(self, emails: pd.DataFrame, known_flags: str, file_date: str) -> str:
        payload = emails[["email_id", "sender", "subject", "body_excerpt"]]   # no receiver (PII)
        emails_json = json.dumps(payload.to_dict(orient="records"), indent=1, ensure_ascii=False)
        return USER_TEMPLATE.format(file_date=file_date, count=len(emails),
                                    known_flags=known_flags, emails_json=emails_json)

    def analyze(self, emails: pd.DataFrame, known_flags: str, file_date: str) -> dict:
        user_prompt = self.build_prompt(emails, known_flags, file_date)
        injection_hits = int(emails["body_excerpt"].map(lambda t: bool(INJECTION_PATTERN.search(t))).sum())

        raw_answer = self.llm.complete(SYSTEM_PROMPT, user_prompt)

        try:
            answer = json.loads(raw_answer)
        except json.JSONDecodeError as exc:
            raise ValueError(f"LLM answer is not valid JSON ({exc})") from exc
        flags = answer.get("new_red_flags")
        if not isinstance(flags, list):
            raise ValueError("LLM answer has no 'new_red_flags' list")

        valid_ids = set(emails["email_id"])
        candidates, rejected = [], []
        for flag in flags:
            if not isinstance(flag, dict) or not flag.get("red_flag") or not flag.get("location"):
                rejected.append({"flag": str(flag)[:80], "reason": "missing location or red_flag"})
                continue
            evidence = [i for i in flag.get("evidence_email_ids", []) if i in valid_ids]
            if not evidence:
                rejected.append({"flag": flag["red_flag"], "reason": "no valid evidence email ids"})
                continue
            flag["evidence_email_ids"] = evidence
            candidates.append(flag)

        return {
            "llm": self.llm.name,
            "prompt_chars": len(SYSTEM_PROMPT) + len(user_prompt),
            "reasoning_summary": answer.get("reasoning_summary", ""),
            "candidates": candidates,
            "rejected": rejected,
            "injection_warnings": injection_hits,
        }
