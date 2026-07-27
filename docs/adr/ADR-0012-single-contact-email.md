# ADR-0012 — Single contact email

**Status:** Accepted (2026-07-27)

## Decision

`contact@eldrion.in` is the only contact email address used anywhere for this project — docs, forms, site copy, code. No other address (personal, `support@`, `hello@`, `info@`, etc.) is used in its place.

## Consequences

- Any future contact/email field defaults to `contact@eldrion.in`.
- A repo-wide search at the time of this ADR found no existing contact-email instances to migrate (only unrelated test fixtures, e.g. `test_redact.py`'s `jane.doe@example.com`, which stay as-is — they are redaction test data, not real contact info).
