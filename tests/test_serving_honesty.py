"""The kernel's served brain must refuse rather than manufacture an answer.

These assertions exist in praxis-cli (`test_ask_from_brain.py`) and passed there
while the *kernel* — the copy the cloud gateway actually serves — failed every
one of them. That divergence is the recorded 2026-07-26 demo blocker: `ask`
answered instead of refusing, rendering a marketing line under predicate
`prohibits`. Ported here as the acceptance criterion for the S-P1 merge
(ADR-0013 §3): green means the kernel inherited ADR-0010's fixes rather than
the CLI losing them.
"""
import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract

RULE = "Services must use the shared auth client."


def _claim(i, subject, obj, url):
    return ClaimContract(
        id=f"c{i}", subject=subject, predicate="requires", object=obj,
        confidence=0.9, evidence=f"ev{i}",
        metadata={"human_readable": obj, "evidence_url": url, "source": "compiler"},
    )


@pytest.fixture
def brain(tmp_path):
    """Three claims. Every one carries "must"; only one carries "reviewed"."""
    brain_dir = tmp_path / "brain"
    claims = [
        _claim(1, "docs/handbook.md", RULE, "docs/handbook.md#L3-L3"),
        _claim(2, "docs/handbook.md", "Deploys must be approved by a second engineer.",
               "docs/handbook.md#L9-L9"),
        _claim(3, "docs/handbook.md", "Database migrations must be reviewed before merge.",
               "docs/handbook.md#L15-L15"),
    ]
    write_artifact(
        brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
        entities=[], claims=claims, relationships=[], skills={}, decisions={},
    )
    return load_artifact(brain_dir)


def test_absent_topic_returns_nothing(brain):
    """An absent topic must return nothing, not a page of function-word matches."""
    server = BrainMCPServer(brain)
    assert server.call_tool("search", {"query": "what is the kubernetes ingress policy"})["results"] == []


def test_ubiquitous_deontic_word_alone_does_not_manufacture_a_match(brain):
    """Caught live, not by fixture: asking about auth returned a *migrations* claim,
    matched only on "must". A hardcoded stopword list cannot fix this — "must" is
    the most load-bearing word in a governance corpus and has to stay searchable
    where it is rare. The corpus decides: a term carried by most claims
    distinguishes none of them."""
    server = BrainMCPServer(brain)
    results = server.call_tool("search", {"query": "what must the kubernetes ingress do"})["results"]
    assert results == [], "matched on a word every claim contains"


def test_a_rare_deontic_word_still_searches(brain):
    """The converse: the fix must be corpus-derived, not a bigger banned-word list."""
    server = BrainMCPServer(brain)
    hits = server.call_tool("search", {"query": "reviewed"})["results"]
    assert len(hits) == 1
    assert "migrations" in hits[0]["object"]


def test_a_one_claim_brain_is_still_searchable(tmp_path):
    """Found by regression, not by design: a majority cut-off drops *every* term
    of a one-claim corpus, so the only claim in the brain became unfindable.
    Discrimination needs something to discriminate between."""
    brain_dir = tmp_path / "brain"
    write_artifact(
        brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
        entities=[], claims=[_claim(1, "refund.py", "RefundService handles refund approval", "r.py#L1-L1")],
        relationships=[], skills={}, decisions={},
    )
    server = BrainMCPServer(load_artifact(brain_dir))
    assert server.call_tool("search", {"query": "refund"})["results"]
    # ...and an absent topic still refuses.
    assert server.call_tool("search", {"query": "kubernetes ingress"})["results"] == []


def test_ask_refuses_an_absent_topic(brain):
    """`ask` joins statements into an answer. If search manufactures matches,
    `ask` renders them as prose — which is exactly how a marketing line got
    served under predicate `prohibits`."""
    server = BrainMCPServer(brain)
    out = server.call_tool("ask", {"question": "what must the kubernetes ingress do"})
    assert out["evidence"] == []
    assert "no claims" in out["answer"].lower()


@pytest.fixture
def wide_brain(tmp_path):
    """A corpus big enough that a peripheral term is genuinely *discriminating*.

    The 3-claim fixture above cannot reproduce the live failure: there, an absent
    topic shares no term at all, so search returns [] and `ask` refuses for free.
    On a real corpus the dangerous case is the opposite — the question's *one*
    incidental word ("policy") is rare enough to survive the DF filter and pull a
    claim, while every word that carries the question's actual meaning is absent.
    """
    brain_dir = tmp_path / "brain"
    claims = [
        _claim(i, "docs/eng.md", obj, f"docs/eng.md#L{i}-L{i}")
        for i, obj in enumerate(
            [
                "Services must use the shared auth client.",
                "Deploys must be approved by a second engineer.",
                "Database migrations must be reviewed before merge.",
                "Our general policy of unioning un-annotated attribute types applies.",
                "Formatter output must be stable across runs.",
                "Lint rules must not regress performance on large repositories.",
                "Release tags must be signed before publication.",
                "Test fixtures must not reach the network.",
            ],
            start=1,
        )
    ]
    write_artifact(
        brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
        entities=[], claims=claims, relationships=[], skills={}, decisions={},
    )
    return load_artifact(brain_dir)


def test_ask_refuses_when_one_incidental_term_is_all_that_matched(wide_brain):
    """Caught live against the deployed gateway on the ruff corpus, 2026-07-31.

    Asked "what is our refund policy for enterprise customers" — a topic the brain
    knows nothing about — `ask` returned a paragraph of unrelated linting
    discussion. Nothing was fabricated: every sentence was a real cited claim. But
    stitching real claims into a response to a question they do not address is the
    same failure as inventing one, from the reader's side.

    Search behaved correctly — "policy" occurs, so returning it is a defensible
    *search* result. The defect is that `ask` treats any non-empty search hit as an
    answer. Retrieval relevance is not answer-worthiness: an answer has to cover
    the question, not merely intersect it.
    """
    server = BrainMCPServer(wide_brain)
    out = server.call_tool(
        "ask", {"question": "what is our refund policy for enterprise customers"}
    )
    assert out["evidence"] == [], (
        "ask answered a question whose subject is absent from the brain, on the "
        f"strength of one incidental term: {[e['object'] for e in out['evidence']]}"
    )
    assert "no claims" in out["answer"].lower()


def test_ask_still_answers_when_the_question_is_actually_covered(wide_brain):
    """The converse, so the floor cannot be satisfied by refusing everything."""
    server = BrainMCPServer(wide_brain)
    out = server.call_tool("ask", {"question": "how are database migrations reviewed"})
    assert out["evidence"], "refused a question the brain genuinely answers"
    assert "migrations" in out["answer"].lower()


def test_coverage_alone_is_not_enough_grounding_is_the_gate(wide_brain):
    """The first fix shipped a coverage floor alone and the live bug survived it.

    Measured on the real ruff brain (228 claims): "our refund policy for
    enterprise customers" and "how should the formatter handle a trailing comma"
    both score coverage **0.60**. One is answerable and one is not, so no
    coverage threshold can separate them.

    What does separate them is grounding — the fraction of question terms the
    corpus does not contain anywhere. Unanswerable questions measured 0.40/0.50/
    0.75; answerable ones 0.00/0.00/0.17. A term with corpus DF=0 is direct
    evidence the brain holds nothing on that aspect of the question.

    This question is built so the *coverage* gate passes (half its terms are
    served) and only grounding refuses it — so a regression that drops the
    grounding check fails here rather than silently reverting to the live bug.
    """
    server = BrainMCPServer(wide_brain)
    out = server.call_tool(
        "ask", {"question": "are refunds and chargebacks reviewed before merge"}
    )
    assert out["evidence"] == [], (
        "answered on 'reviewed'/'merge' while the subject of the question — "
        "refunds, chargebacks — appears nowhere in the corpus"
    )


def test_search_is_unchanged_by_the_ask_floor(wide_brain):
    """The floor belongs to `ask`, not to retrieval — `search` must still surface a
    real occurrence of a rare term, which is what a human searching would want."""
    server = BrainMCPServer(wide_brain)
    assert server.call_tool("search", {"query": "policy"})["results"], (
        "the ask-side floor leaked into search and suppressed a real hit"
    )


def test_served_claims_carry_their_permalink(brain):
    """An agent over MCP received claims with no evidence_url — an uncited citation."""
    server = BrainMCPServer(brain)
    results = server.call_tool("search", {"query": "auth client"})["results"]
    assert results
    assert results[0]["evidence_url"] == "docs/handbook.md#L3-L3"


def test_session_context_applies_the_same_filter(brain):
    """`session.context` has its own scoring loop and does not inherit the filter
    from `_search` unless pointed at the same helper — a second surface serving
    the same brain must not be honest by accident."""
    from praxis.brain import sessions

    out = sessions.session_context(brain, {"task": "what must the kubernetes ingress do"})
    assert out["relevant_claims"] == []
