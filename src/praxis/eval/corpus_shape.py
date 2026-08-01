"""Corpus-shape pre-check — is this corpus the shape the extractor handles? (S-ICP1)

ADR-0025 narrowed the ICP to corpora whose governance knowledge is written as
structured normative rationale (ADR / RFC / CONTRIBUTING / handbook *shape*),
irrespective of which connector it arrives through. A narrowing recorded only in
positioning is a slogan: a partner whose conventions exist as casual discussion
still receives the measured 0.058 precision and nothing tells them. This module is
the mechanism that makes the narrowing true — it *warns*, it never refuses
(ADR-0025 §4).

THE SIGNAL — normative-rationale density. The fraction of authored turns holding at
least one sentence that carries both a deontic marker and a rationale connective.
The register the extractor handles is a standing rule joined to the reason for it:
a rule with no reason is a bare assertion, a reason with no rule is narration.
Casual discussion has both ingredients separately and abundantly — which is exactly
why span-level lexical rules cannot separate the registers (S-R11 / A2) — so the
measurement here is the *conjunction*, an axis `providers/conversation.py` does not
score at all. It reads chunk text only: no claims, no judge, no LLM, no network, so
it is computable before extraction runs.

WHAT THIS IS NOT. Three labeled corpora are the whole validation set. A signal that
separates three points is a **hypothesis, not a proven predictor**, and no figure
here may be quoted as an accuracy. See tests/test_corpus_shape.py for the
pre-registration and docs/SPRINTS.md S-ICP1 for the gate.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Sequence

# Deliberate reuse of the extractor's own deontic vocabulary and markdown/sentence
# handling — one definition of "what counts as a marker", not a second copy that
# drifts. The new axis is the rationale conjunction below, not the marker list.
from praxis.compiler.providers.conversation import _MARKER, _SENT_SPLIT, _strip_md

# Rationale connectives: general English constructions that join a rule to its
# justification (causal, purposive, contrastive-choice, consequential). Authored
# from the definition of the register, frozen before the signal was computed on any
# corpus. Ambiguous manner forms ("that way", "this means") are deliberately out —
# they read as justification only in context, and a connective that needs context
# is not a connective this check can trust.
_RATIONALE = re.compile(
    r"\b(because|"
    r"so\s+that|in\s+order\s+to|to\s+avoid|to\s+prevent|to\s+ensure|"
    r"rather\s+than|instead\s+of|as\s+opposed\s+to|"
    r"otherwise|therefore|hence|thus|"
    r"which\s+is\s+why|that['’]?s\s+why|the\s+reason)\b",
    re.IGNORECASE,
)

# Reference points, MEASURED — not a fitted threshold. `ruff` is the only corpus
# whose extraction precision was directly measured at a usable level (0.750); flask
# (0.058) and express (0.0) are the two measured-unusable ones. A corpus scoring
# below the ruff reference is outside the only region where we have evidence the
# extractor works, so it is warned about. Erring toward "we do not know that this
# will work for you" is the honest direction when the evidence is three points.
#
# The boundary is ruff's own measured density, not a midpoint between ruff and the
# next corpus: a midpoint would be a threshold fitted to three points, whereas "at
# or above the one corpus we measured to work" is a reference point. Knife-edge by
# construction, and that is the safe direction — the cost of a warning is a
# sentence a partner reads, and ADR-0025 §4 forbids refusing anyone.
#
# LIMIT 1, measured and not smoothed over: this signal separates in-ICP from
# out-of-ICP, but it does NOT order the two out-of-ICP corpora by their precision —
# express scores above flask while its measured precision is lower. Density is not
# a proxy for precision and no material may present it as one.
#
# LIMIT 2 — THE SIGNAL IS THREAD-SPECIFIC. Measured, and it corrects an earlier
# guess in this same comment that said the opposite.
#
# The guess was that coarser-chunking connectors would *inflate* density and cause
# missed warnings, fixable by re-baselining references per connector. Both halves
# are wrong. There is nothing to re-baseline against — no connector but `cache` has
# a corpus with *measured* extraction precision, and a reference without a measured
# anchor is an invention. And probing the one corpus that is in-ICP a priori rather
# than by measurement found the signal does not shift scale, it INVERTS: praxis's
# own `docs/adr` — 26 ADRs, the literal shape ADR-0025 names — scores 0.0119,
# BELOW flask (0.0345) and express (0.0533). Not a granularity artifact either: the
# ADR corpus is finer-chunked than ruff (217 vs 361 median chars), not coarser.
#
# Why: this measures rule-and-reason coupling *within one sentence*, and an ADR
# separates them across sections (`## Decision` vs `## Context`) that `--docs`
# chunks apart. The format that best embodies rule-plus-reason is the one that
# destroys the within-sentence coupling. So the property is conversational
# normative prose, not normative prose as such.
#
# Consequence, and it is a narrowing rather than a fix: the check applies only to
# the connector it was baselined on. Warning elsewhere would tell a partner with a
# perfect ADR corpus that it reads as casual discussion — a false alarm on the best
# possible input, which teaches them the warning means nothing. A real per-connector
# baseline needs a labelled holdout per connector; that is a labelling effort, not a
# computation, and it is the upgrade path. The signal itself stays frozen —
# re-normalising it now to make ADRs score higher would be fitting to the corpus
# that just surprised us.
CALIBRATED_SOURCES = frozenset({"cache"})  # praxis.connectors.sources names
MEASURED_REFERENCE = {
    "astral-sh/ruff": (80 / 992, 0.750),
    "pallets/flask": (9 / 261, 0.058),
    "expressjs/express": (94 / 1762, 0.0),
}
IN_REGION_AT = 80 / 992  # ruff's own measured density, exactly


@dataclass(frozen=True)
class Assessment:
    """What the pre-check found. `density` is the signal; the rest is provenance."""

    turns: int
    coupled: int
    density: float
    in_measured_good_region: bool


def _sentences(text: str) -> list[str]:
    """Split a turn into sentences. Newlines first — a markdown bullet list is a
    list of sentences whether or not anybody typed a full stop."""
    out: list[str] = []
    for line in _strip_md(text).splitlines():
        out.extend(s for s in _SENT_SPLIT.split(line) if s.strip())
    return out


def assess(chunks: Sequence[Any]) -> Assessment:
    """Score a corpus. Accepts ChunkContracts or plain strings (one per turn)."""
    turns = [c if isinstance(c, str) else c.text for c in chunks]
    coupled = sum(
        any(_MARKER.search(s) and _RATIONALE.search(s) for s in _sentences(t))
        for t in turns
    )
    density = coupled / len(turns) if turns else 0.0
    return Assessment(
        turns=len(turns),
        coupled=coupled,
        density=density,
        in_measured_good_region=density >= IN_REGION_AT,
    )


def render(a: Assessment) -> str:
    """The onboarding message. Warns; never refuses (ADR-0025 §4)."""
    refs = "\n".join(
        f"    {repo:<20} {d:.3f}   (measured extraction precision {p:.3f})"
        for repo, (d, p) in MEASURED_REFERENCE.items()
    )
    head = (
        f"Corpus shape: normative-rationale density {a.density:.3f} "
        f"({a.coupled} of {a.turns} turns carry a rule joined to its reason)\n\n"
        f"  Reference corpora:\n{refs}\n"
    )
    if a.in_measured_good_region:
        verdict = (
            "\n  ✓ At or above the one corpus whose extraction precision we measured\n"
            "    at a usable level. Nothing to warn about on this signal.\n"
        )
    else:
        verdict = (
            "\n  ⚠ WARNING — below the reference corpus. This corpus reads as casual\n"
            "    discussion rather than structured normative rationale, the shape the\n"
            "    extractor is measured to handle (ADR-0025). Expect low extraction\n"
            "    precision: a certifier will reject most drafted claims. You may\n"
            "    proceed knowingly — this is a warning, not a refusal.\n"
        )
    return head + verdict + (
        "\n  How much to trust this: three labelled corpora are the whole evidence\n"
        "  base. This is a hypothesis about corpus shape, not a proven predictor,\n"
        "  and the separation above is not a measure of how often it is right.\n"
    )
