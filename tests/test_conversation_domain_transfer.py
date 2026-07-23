"""Domain-transfer eval for the conversation scorer — process-verb widening.

Root cause (found live on GowipeNo1/Sata-Solver during S-C onboarding, recorded
in SHARED_TASK_NOTES): `_PROCESS_VERB` is a hardcoded SWE vocabulary (merge/
rebase/deploy/lint/ci...). A genuinely normative sentence outside software
("Every referral must be scheduled within 48 hours of intake.") matches
`_MARKER` (score 2) but never `_PROCESS_VERB` or `_SUBJECT`, so it never
reaches ACCEPT_SCORE=3 and is silently dropped — a domain-transfer gap, not a
faithfulness bug.

Fix generalizes the second signal from a finite SWE-verb list to a structural,
domain-agnostic pattern: passive deontic obligation ("must/should/shall (not)
be <past-participle>"). This is a real English grammatical construction, not
another keyword list, so it transfers to any domain's regular verbs (schedule,
allocate, submit, notify, approve, document...) without enumerating them.
Ceiling: only regular -ed/-en participles are recognized (irregular passives
like "must be sent/given/done" are not) — a known residual gap, not solved
here (YAGNI until a real recurrence demands it).

This file is the eval-first gate: baselined RED (DOMAIN cases produced no
claim) before the fix, GREEN after.
"""
from __future__ import annotations

import pytest

from tests.test_conversation_faithfulness import _claims

# ── domain-transfer: no SWE process verb, no team-pronoun subject, but a real
#    passive-deontic institutional rule → must now be extracted ──────────────
DOMAIN = [
    "Every referral must be scheduled within 48 hours of intake.",
    "Beds must be allocated according to triage priority.",
    "Invoices should be submitted within 30 days of delivery.",
    "Patient records must not be shared outside the care team.",
]

# ── regression: epistemic "must be" (idiom, not obligation) must stay rejected
#    even though it now sits next to a widened passive-deontic pattern ───────
EPISTEMIC_MUST_BE = [
    "That must be the reason the build failed yesterday.",
    "This must be a coincidence, nothing more.",
]


@pytest.mark.parametrize("text", DOMAIN)
def test_domain_normative_sentence_yields_a_claim(text):
    assert _claims(text), f"domain-transfer gap: no claim from {text!r}"


@pytest.mark.parametrize("text", DOMAIN)
def test_domain_claim_stays_faithful(text):
    for c in _claims(text):
        assert c.object in text
        assert c.metadata["human_readable"] == c.object


@pytest.mark.parametrize("text", EPISTEMIC_MUST_BE)
def test_epistemic_must_be_still_rejected(text):
    assert _claims(text) == [], f"idiom regression: fired on {text!r}"
