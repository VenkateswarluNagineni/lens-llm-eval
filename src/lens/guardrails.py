"""Input/output guardrails.

Phase 0 ships PII detection + redaction (regex-based, fast, no network). Schema
validation, injection/jailbreak heuristics, and OOD-prompt detection are layered in
later phases behind the same ``GuardResult`` interface.
"""

from __future__ import annotations

import re

from pydantic import BaseModel

# Conservative patterns — favour recall for emails/phones, precision for SSNs.
_PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "phone": re.compile(r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
}


class GuardResult(BaseModel):
    """Outcome of a guardrail check."""

    passed: bool
    findings: dict[str, list[str]]
    redacted: str


def scan_pii(text: str) -> GuardResult:
    """Detect and redact common PII categories.

    ``passed`` is True only when nothing is found. ``redacted`` replaces each hit with a
    ``[CATEGORY]`` placeholder so downstream logs/evals never store raw PII.
    """
    findings: dict[str, list[str]] = {}
    redacted = text
    for category, pattern in _PATTERNS.items():
        matches = pattern.findall(text)
        if matches:
            findings[category] = matches
            redacted = pattern.sub(f"[{category.upper()}]", redacted)
    return GuardResult(passed=not findings, findings=findings, redacted=redacted)
