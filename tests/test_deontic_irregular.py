"""Deontic recall: irregular passive participles (Problem D).

`_PASSIVE_DEONTIC` recognized "must/should/shall (not) be <participle>" but only
for REGULAR -ed/-en participles. Irregular passives ("must be sent/done/kept")
missed — and worse, `_IDIOM`'s lookahead (which also gated on \\w+(?:ed|en)) hard-
rejected them to 0 at the top of `_score` before the deontic branch could run.

A curated transitive-action irregular-participle closed set, referenced by BOTH
regexes, closes the hole. Probes below are GENERAL (a real convention phrased with
an irregular passive), not fitted to any labeled ruff holdout span — the ruff
holdout stays the regression guard (see test_conversation_precision.py).
"""
from __future__ import annotations

from praxis.compiler.providers.conversation import _score, ACCEPT_SCORE

# Each: modal + "be" + an irregular past participle ending in neither -ed nor -en.
# Without the fix these all score 0 (idiom hard-reject); with it they score >= 3.
IRREGULAR_POSITIVES = [
    "The migration must be done inside a transaction.",
    "Release notes must be sent to the mailing list beforehand.",
    "Any exception must be caught before it propagates.",
    "The lockfile must be kept in the repo.",
    "Each invoice must be paid before the deadline.",
]

# Epistemic "must be X" (not a passive obligation) must stay rejected (score 0).
# "gone" is deliberately EXCLUDED from the participle set so it stays an idiom.
EPISTEMIC_NEGATIVES = [
    "That must be the reason the build failed.",
    "The file must be gone by now.",
]


def test_irregular_passive_deontic_now_scores():
    for s in IRREGULAR_POSITIVES:
        assert _score(s) >= ACCEPT_SCORE, f"missed irregular passive-deontic: {s!r}"


def test_epistemic_must_be_still_rejected():
    for s in EPISTEMIC_NEGATIVES:
        assert _score(s) == 0, f"epistemic 'must be' leaked as a convention: {s!r}"
