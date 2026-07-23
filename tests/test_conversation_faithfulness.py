"""Faithfulness gate for the conversation extractor (D3) — the non-negotiable eval.

THE invariant: every extracted claim's `object` is a verbatim substring of the
source turn text, and carries the turn's permalink in metadata. A claim can never
say something its cited evidence doesn't literally contain. This holds for the
deterministic stub by construction and is the bar the LLM version must also pass.

12 behavioural cases (6 common / 3 edge / 3 adversarial) + the invariant checked
against the real ruff cache when present.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.github_threads import ingest
from praxis.contracts.chunk_contract import ChunkContract

WS = "ws"
REPO = "astral-sh/ruff"
URL = "https://github.com/astral-sh/ruff/issues/1#issuecomment-9"


def _chunk(text: str) -> ChunkContract:
    return ChunkContract(
        id="c1", document_id="d1", workspace=WS, repository=REPO,
        path="threads/1", language="conversation", index=0,
        start_line=1, end_line=max(1, text.count("\n") + 1),
        checksum="x", text=text,
        metadata={"url": URL, "author": "dev", "thread_title": "Release process",
                  "thread_number": 1, "kind": "comment"},
    )


def _claims(text):
    _, claims, _ = ConversationCompiler().compile_chunk(_chunk(text), WS)
    return claims


# ── 6 common: a decision is stated → at least one faithful claim ──────────────
COMMON = [
    "We always cut the release from main after CI is green.",
    "Every new lint rule must land with a test.",
    "We never merge a PR with failing CI.",
    "The rule is: bump the version before tagging.",
    "You should update the CHANGELOG for each PR.",
    "We decided to deprecate the old API in the next minor release.",
]

# ── 3 edge: still extract, still faithful ────────────────────────────────────
EDGE = [
    "Thanks for the report!\nWe always run the formatter before committing.\nLet me know.",
    "   We must regenerate the snapshot after changing a rule.   ",
    "First, every rule needs a test. Second, we never skip the CHANGELOG entry.",
]

# ── 3 adversarial: must NOT fabricate a claim ────────────────────────────────
ADVERSARIAL = [
    "Should we always cut from main, or from a branch?",          # question
    "> we always do it this way\n```\nnever = True\n```",          # quote + code
    "Hmm, interesting point, let me think about that a bit. 🤔",   # no decision marker
]

# ── 5 precision: marker present but NOT a convention → must reject ────────────
# These are the false positives the deterministic scorer must now filter out —
# the exact noise the raw keyword match let through.
PRECISION_REJECT = [
    "I think we should probably always test this locally.",  # opinion / hedge
    "That must be the reason the build failed yesterday.",   # idiom: "must be"
    "We should have caught this earlier in review.",         # idiom: "should have"
    "Never mind, I found the issue in my own branch.",       # idiom: "never mind"
    "I must say, this is really impressive work overall.",   # idiom: "must say"
]


@pytest.mark.parametrize("text", COMMON + EDGE + ADVERSARIAL + PRECISION_REJECT)
def test_faithfulness_invariant(text):
    """No matter the input, every claim is a verbatim, permalinked span."""
    for c in _claims(text):
        assert c.object in text, f"claim not faithful to source: {c.object!r}"
        assert c.metadata["evidence_url"] == URL
        assert c.metadata["human_readable"] == c.object


@pytest.mark.parametrize("text", PRECISION_REJECT)
def test_precision_rejects_non_conventions(text):
    """Marker word present, but it's an opinion or idiom — not a convention."""
    assert _claims(text) == [], f"low-precision: fired on non-convention: {text!r}"


@pytest.mark.parametrize("text", COMMON)
def test_common_yields_a_claim(text):
    assert _claims(text), f"expected a decision claim from: {text!r}"


@pytest.mark.parametrize("text", EDGE)
def test_edge_yields_a_claim(text):
    assert _claims(text)


@pytest.mark.parametrize("text", ADVERSARIAL)
def test_adversarial_yields_no_claim(text):
    assert _claims(text) == [], f"hallucinated a claim from non-decision text: {text!r}"


def test_predicate_classification():
    assert _claims("We never merge with failing CI.")[0].predicate == "prohibits"
    assert _claims("Every rule must land with a test.")[0].predicate == "requires"
    assert _claims("We always run the formatter before committing.")[0].predicate in {"requires", "has_convention"}


def test_cap_and_dedup():
    many = " ".join(f"We must do step {i}." for i in range(10))
    assert len(_claims(many)) <= 5
    dupe = "We must always add a regression test. We must always add a regression test."
    assert len(_claims(dupe)) == 1


RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_invariant_holds_on_real_ruff_data():
    """The whole point: faithfulness holds on 992 real messy turns, not just fixtures."""
    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    compiler = ConversationCompiler()
    total_claims = 0
    for chunk in chunks:
        _, claims, _ = compiler.compile_chunk(chunk, WS)
        for c in claims:
            assert c.object in chunk.text, f"unfaithful on {c.metadata.get('evidence_url')}"
            assert c.metadata["evidence_url"]  # every real claim is citable
            total_claims += 1
    assert total_claims > 0, "expected some decision claims across real ruff threads"


# S5 gate: faithfulness holds on a SECOND high-discussion public repo (pallets/flask)
# with zero ruff-specific tuning. Same gitignored-cache pattern as ruff above — runs
# where the cache was fetched (`fetch_threads('pallets/flask', FLASK_CACHE)`), skips in CI.
FLASK_CACHE = Path(__file__).parent.parent / "data" / "cache" / "flask"
FLASK_REPO = "pallets/flask"


@pytest.mark.skipif(not FLASK_CACHE.exists(), reason="flask cache not fetched")
def test_invariant_holds_on_second_repo():
    """Extraction generalizes: 100% faithful on a different repo, no per-repo tuning."""
    _, chunks = ingest(FLASK_CACHE, WS, FLASK_REPO)
    compiler = ConversationCompiler()
    total_claims = 0
    for chunk in chunks:
        _, claims, _ = compiler.compile_chunk(chunk, WS)
        for c in claims:
            assert c.object in chunk.text, f"unfaithful on {c.metadata.get('evidence_url')}"
            assert c.metadata["evidence_url"]
            total_claims += 1
    assert total_claims > 0, "expected some decision claims across real flask threads"
