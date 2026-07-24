"""Deterministic PII/secret redaction — applied BEFORE any claim is persisted (S7).

A private-data connector must never persist raw PII. This is a model-free,
dependency-free redactor: ~8 tested regexes cover the classes that actually appear
in chat exports (email, phone, card, SSN, and the credential tokens people paste).
Presidio (MIT, spacy + a model download) is the documented swap behind this same
`redact()` seam if entity-level NLP redaction is ever needed — YAGNI for v0.

Deterministic: same input → same output, so redacted checksums stay reproducible.
Each finding is returned for the audit trail (what was removed, and where).
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

# Order matters: run the most specific patterns first so a Slack token isn't
# partly eaten by a looser rule. Each entry is (label, compiled_pattern).
_PATTERNS: List[Tuple[str, "re.Pattern[str]"]] = [
    ("SLACK_TOKEN", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("GITHUB_TOKEN", re.compile(r"gh[pousr]_[0-9A-Za-z]{20,}")),
    ("AWS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?!\w)")),
]


def _luhn_ok(digits: str) -> bool:
    """Reject false-positive card matches (e.g. long ID numbers) that fail Luhn."""
    nums = [int(d) for d in digits if d.isdigit()]
    if not 13 <= len(nums) <= 16:
        return False
    total, parity = 0, len(nums) % 2
    for i, n in enumerate(nums):
        if i % 2 == parity:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def redact(text: str) -> Tuple[str, List[Dict]]:
    """Return (redacted_text, findings). Findings: [{type, match}] for the audit log.
    Replacements are `[TYPE]` placeholders, so downstream faithfulness holds against
    the redacted text (the only text that is ever persisted)."""
    findings: List[Dict] = []
    out = text
    for label, pattern in _PATTERNS:
        def _sub(m: "re.Match[str]") -> str:
            hit = m.group(0)
            if label == "CARD" and not _luhn_ok(hit):
                return hit  # not actually a card number — leave it
            findings.append({"type": label, "match": hit})
            return f"[{label}]"
        out = pattern.sub(_sub, out)
    return out, findings


if __name__ == "__main__":  # tiny self-check
    red, found = redact("mail me at a@b.com or call (415) 555-0132, token xoxb-123456789012-abcdef")
    assert "a@b.com" not in red and "555-0132" not in red and "xoxb-" not in red, red
    assert {f["type"] for f in found} >= {"EMAIL", "PHONE", "SLACK_TOKEN"}, found
    print("redact self-check OK:", red)
