"""Deterministic PII/secret redactor (connectors/redact.py) — per-pattern coverage.

Trust boundary: every class that can appear in a chat export must be scrubbed
before persistence, and redaction must be deterministic (stable checksums)."""
from __future__ import annotations

from praxis.connectors.redact import redact


def test_email_phone_and_tokens_are_redacted():
    text = ("Reach me at jane.doe@example.com or (415) 555-0132. "
            "Slack token xoxb-123456789012-abcdefghijkl, gh token ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ012345.")
    red, found = redact(text)
    for leaked in ("jane.doe@example.com", "555-0132", "xoxb-123456789012", "ghp_ABCDEF"):
        assert leaked not in red, f"{leaked!r} survived redaction: {red}"
    types = {f["type"] for f in found}
    assert {"EMAIL", "PHONE", "SLACK_TOKEN", "GITHUB_TOKEN"} <= types


def test_credit_card_luhn_gated():
    # a valid Visa test number (passes Luhn) is redacted ...
    red, found = redact("card 4111 1111 1111 1111 on file")
    assert "4111" not in red and any(f["type"] == "CARD" for f in found)
    # ... a 16-digit non-card that fails Luhn is left alone (no false positive)
    red2, found2 = redact("order id 1234 5678 9012 3456 shipped")
    assert "1234 5678 9012 3456" in red2 and not any(f["type"] == "CARD" for f in found2)


def test_ssn_and_aws_key():
    red, found = redact("ssn 123-45-6789, key AKIAIOSFODNN7EXAMPLE")
    assert "123-45-6789" not in red and "AKIAIOSFODNN7EXAMPLE" not in red
    assert {"SSN", "AWS_KEY"} <= {f["type"] for f in found}


def test_deterministic_and_clean_text_untouched():
    text = "We always run the formatter before merging. See CONTRIBUTING.md."
    a, fa = redact(text)
    b, fb = redact(text)
    assert a == b == text and fa == fb == []
