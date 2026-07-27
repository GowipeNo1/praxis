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
