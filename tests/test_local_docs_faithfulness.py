"""S-B eval: local-docs ingestion yields faithful, permalinked rule-claims — zero LLM.

The partner path (ADR-0005) must extract a team's conventions from its OWN repo
docs (CONTRIBUTING/ADRs/README) with NO third-party model call. This eval encodes
the S-B gate: every doc-derived claim's `object` is a verbatim substring of its
chunk, carries a resolvable file+line `evidence_url`, and is produced entirely
offline/deterministically. Faithfulness rides for free by reusing the proven
ConversationCompiler over doc prose.
"""
from __future__ import annotations

from praxis.connectors import local_docs
from praxis.compiler.providers.conversation import ConversationCompiler

WS = "ws"
REPO = "local/standin"

DOC = """# Contributing

We always run the formatter before committing.

Every new lint rule must land with a test.

Thanks for reading — open a PR when ready!
"""


def _claims_from(tmp_path):
    (tmp_path / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    out = []
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, WS)
        out.extend((ch, c) for c in claims)
    return out


def test_docs_yield_faithful_permalinked_claims(tmp_path):
    pairs = _claims_from(tmp_path)
    assert pairs, "expected >=1 convention claim from the doc"
    for ch, c in pairs:
        assert c.object in ch.text, f"unfaithful: {c.object!r} not in chunk"
        url = c.metadata["evidence_url"]
        assert url, "claim missing evidence_url (permalink)"
        assert "CONTRIBUTING.md#L" in url, f"expected file+line permalink, got {url!r}"
        assert c.metadata["human_readable"] == c.object


def test_docs_ingestion_offline_deterministic(tmp_path):
    (tmp_path / "README.md").write_text("We never merge with failing CI.\n", encoding="utf-8")
    a = local_docs.ingest(tmp_path, WS, REPO)[1]
    b = local_docs.ingest(tmp_path, WS, REPO)[1]
    assert [c.id for c in a] == [c.id for c in b]
    assert all(c.language == "conversation" for c in a)


def test_docs_distill_to_a_certifiable_skill(tmp_path):
    """docs -> faithful claims -> a certifiable (fully permalinked) SKILL.md, zero LLM."""
    from praxis.distiller.skill_distiller import distill, render_skill, is_certifiable

    (tmp_path / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    claims = [c for ch in chunks for c in compiler.compile_chunk(ch, WS)[1]]
    drafts = distill(claims)
    assert drafts, "expected >=1 skill draft from doc conventions"

    certifiable = [d for d in drafts if is_certifiable(render_skill(d))]
    assert certifiable, "expected >=1 certifiable (fully permalinked) skill"
    md = render_skill(certifiable[0])
    assert "[uncited]" not in md
    assert ".md#L" in md, "skill steps must carry file+line doc permalinks"


def test_prose_without_conventions_yields_nothing(tmp_path):
    (tmp_path / "NOTES.md").write_text(
        "# Notes\n\nThis project is really cool. Thanks everyone!\n", encoding="utf-8"
    )
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    claims = [c for ch in chunks for c in compiler.compile_chunk(ch, WS)[1]]
    assert claims == [], f"hallucinated a convention from non-normative prose: {claims}"
