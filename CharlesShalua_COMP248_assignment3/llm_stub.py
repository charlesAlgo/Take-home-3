"""
llm_stub.py - The LLM behind Tool T3 (red-flag analyzer).

Design pattern: Strategy.
    GeniusAgent only knows the LLMClient interface: complete(system, user) -> text.
    * RuleBasedAnalyzer - used in this prototype. Offline and deterministic, so the
      demo needs no API key and gives the same result every time.
    * GroqLLMClient     - the production option (same interface, real LLM).
    Swapping one for the other is a one-line change in main.py.

The stand-in reads the SAME prompt a real LLM would get (it parses the JSON
inside <emails> ... </emails>) and returns the SAME JSON format. Unlike a real
LLM it does not read the known red flags, so it sometimes re-proposes a flag
that already exists. T4's duplicate check catches that, which is a good
demonstration of why the KB update tool must not trust the LLM blindly.
"""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass
from typing import Callable, Optional


class LLMClient(ABC):
    name = "llm"

    @abstractmethod
    def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Send the prompt, return the model's text answer."""


class GroqLLMClient(LLMClient):
    """Production option, not used offline. Needs `pip install langchain-groq`
    and a GROQ_API_KEY environment variable (as in Assignment 2)."""
    name = "groq"

    def __init__(self, model: str = "llama-3.3-70b-versatile"):
        from langchain_groq import ChatGroq          # imported only when used
        self.chat = ChatGroq(model=model, temperature=0)

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        return self.chat.invoke([("system", system_prompt), ("human", user_prompt)]).content


# ======================================================================
# Offline stand-in
# ======================================================================
@dataclass
class Rule:
    location: str
    red_flag: str
    rationale: str
    test: Callable[[dict, dict], Optional[str]]   # returns an example snippet or None


class RuleBasedAnalyzer(LLMClient):
    name = "rule-based stand-in (offline)"

    def complete(self, system_prompt: str, user_prompt: str) -> str:
        emails = _emails_from_prompt(user_prompt)
        context = _campaign_context(emails)

        new_flags = []
        for rule in RULES:
            evidence, example = [], ""
            for email in emails:
                snippet = rule.test(email, context)
                if snippet:
                    evidence.append(email["email_id"])
                    example = example or snippet
            if evidence:
                new_flags.append({
                    "location": rule.location,
                    "red_flag": rule.red_flag,
                    "rationale": rule.rationale,
                    "evidence_email_ids": evidence,
                    "example": example[:100],
                })

        answer = {
            "reasoning_summary": (f"Examined the sender, subject and body of {len(emails)} phishing "
                                  f"emails and grouped the signs into {len(new_flags)} patterns."),
            "new_red_flags": new_flags,
        }
        return json.dumps(answer, indent=2, ensure_ascii=False)


# ----------------------------------------------------------------------
# Helpers for reading emails
# ----------------------------------------------------------------------
def _emails_from_prompt(prompt: str) -> list:
    match = re.search(r"<emails>\s*(.*?)\s*</emails>", prompt, flags=re.S)
    return json.loads(match.group(1)) if match else []


def _parse_sender(sender: str):
    """'Daily Top 10 <abc@site.com>' -> ('Daily Top 10', 'abc', 'site.com')"""
    m = re.match(r'\s*"?([^"<]*?)"?\s*<([^>]+)>', sender)
    name, address = (m.group(1).strip(), m.group(2).strip()) if m else ("", sender.strip())
    local, _, domain = address.partition("@")
    return name, local, domain.lower()


def _base_domain(host: str) -> str:
    parts = host.lower().strip(".").split(".")
    return ".".join(parts[-2:])


def _link_domains(text: str) -> set:
    hosts = re.findall(r"(?:https?://|www\.)([A-Za-z0-9.-]+\.[A-Za-z]{2,})", text)
    return {_base_domain(h) for h in hosts}


def _without_links(text: str) -> str:
    return re.sub(r"(?:https?://|www\.)\S+", " ", text)


def _campaign_context(emails: list) -> dict:
    """Cross-email facts: which display names are used from several domains."""
    domains_by_name = defaultdict(set)
    for e in emails:
        name, _, domain = _parse_sender(e["sender"])
        if name:
            domains_by_name[name.lower()].add(_base_domain(domain))
    return {"domains_by_name": domains_by_name}


def _first(pattern: str, text: str, flags=re.I, around: int = 0) -> Optional[str]:
    """First match of pattern in text; with around > 0, include nearby words."""
    m = re.search(pattern, text, flags)
    if not m:
        return None
    if not around:
        return m.group(0)
    start, end = max(0, m.start() - around), min(len(text), m.end() + around)
    if start > 0:                                   # do not cut words in half
        start = text.find(" ", start, m.start()) + 1 or start
    if end < len(text):
        cut = text.rfind(" ", m.end(), end)
        end = cut if cut != -1 else end
    return ("..." if start else "") + text[start:end].strip() + ("..." if end < len(text) else "")


BRANDS = ("cnn", "paypal", "ebay", "amazon", "microsoft", "apple", "rolex", "visa")
GENERIC_SUBJECTS = {"your order", "order", "invoice", "your invoice", "payment",
                    "your account", "delivery notification"}


# ----------------------------------------------------------------------
# Detection rules (each one imitates a pattern an LLM would notice)
# ----------------------------------------------------------------------
def _brand_spoof(e, ctx):
    name, _, domain = _parse_sender(e["sender"])
    text = f"{name} {e['subject']}".lower()
    for brand in BRANDS:
        if brand in text and brand not in domain:
            return f"'{e['subject']}' sent from @{domain}"
    return None


def _one_name_many_domains(e, ctx):
    name, _, domain = _parse_sender(e["sender"])
    domains = ctx["domains_by_name"].get(name.lower(), set())
    return f"'{name}' sent from {len(domains)} different domains" if name and len(domains) >= 3 else None


def _strange_address(e, ctx):
    _, local, _ = _parse_sender(e["sender"])
    odd = len(re.findall(r"\d", local)) >= 2 or re.search(r"[^A-Za-z0-9._-]", local)
    return f"local part '{local}'" if odd and re.search(r"[A-Za-z]", local) else None


def _joined_words(e, ctx):
    return _first(r"\b(?:[A-Z][a-z]+){3,}\b", e["subject"], flags=0)


def _emoticons(e, ctx):
    hit = _first(r"[;:]-?[)(D]|!{2,}|\?{2,}", e["subject"], flags=0)
    return f"subject '{e['subject']}'" if hit else None


def _vague_subject(e, ctx):
    return f"subject '{e['subject']}'" if e["subject"].strip().lower() in GENERIC_SUBJECTS else None


def _unrelated_link(e, ctx):
    _, _, domain = _parse_sender(e["sender"])
    links = _link_domains(e["body_excerpt"]) - {_base_domain(domain)}
    return f"sender @{domain} links to {sorted(links)[0]}" if links and domain else None


def _adult_bait(e, ctx):
    return _first(r"\bsex\w*|porn\w*|p0rn|erection\w*|g-spot\w*|\blover\b",
                  f"{e['subject']} {e['body_excerpt']}", around=25)


def _obfuscated_words(e, ctx):
    body = _without_links(e["body_excerpt"])
    return _first(r"\b[a-z]+[0@$][a-z]+\b|\b[a-z]{3,}[A-Z]\b", body, flags=0, around=20)


def _counterfeit(e, ctx):
    return _first(r"replica\w*|counterfeit|\bfake\b|\boem\w*", f"{e['subject']} {e['body_excerpt']}",
                  around=25)


def _debt_relief(e, ctx):
    return _first(r"eliminat\w* (?:\w+ ){0,6}debt|debt\W+(?:\w+ ){0,6}eliminat\w*", e["body_excerpt"], around=10)


def _random_tokens(e, ctx):
    return _first(r"#[A-Za-z]{5,}", e["body_excerpt"], flags=0)


RULES = [
    Rule("sender", "Sender name copies a well-known brand but the domain is unrelated",
         "Brand impersonation borrows the trust of a known company (here CNN).", _brand_spoof),
    Rule("sender", "Same sender name used from several unrelated domains",
         "A bulk campaign rotates sending domains to avoid blocklists.", _one_name_many_domains),
    Rule("sender", "Strange sender email address",
         "Random letters and numbers in the address suggest a throw-away account.", _strange_address),
    Rule("subject", "Words run together without spaces to dodge spam filters",
         "Keyword filters miss words that are glued together.", _joined_words),
    Rule("subject", "Emoticons or repeated exclamation marks in the subject",
         "Informal, excited punctuation is used to provoke a click.", _emoticons),
    Rule("subject", "Vague 'Your order' style subject unrelated to the message",
         "A fake transaction makes the reader open the email out of worry.", _vague_subject),
    Rule("body", "Link points to a website unrelated to the sender's domain",
         "The visible sender and the real destination do not match.", _unrelated_link),
    Rule("body", "Adult content or sexual-enhancement offer used as bait",
         "Embarrassing topics lower caution and discourage reporting.", _adult_bait),
    Rule("body", "Trigger words deliberately misspelt (e.g. 'p0rn', 'creditT')",
         "Character swaps defeat keyword-based spam filters.", _obfuscated_words),
    Rule("body", "Offers counterfeit, replica or cheap OEM products",
         "Too-good-to-be-true goods lure victims to fraudulent shops.", _counterfeit),
    Rule("body", "Promises to legally wipe out debt without paying",
         "Financial relief offers target people under money stress.", _debt_relief),
    Rule("body", "Random code strings inserted to break spam filters",
         "Junk tokens make every copy unique so hash-based filters miss it.", _random_tokens),
]
