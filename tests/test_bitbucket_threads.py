"""Ingest-half tests for the Bitbucket-threads connector (offline, deterministic).

The fetch half is network and smoke-verified only with partner creds, not here —
same honest posture as the GitHub/GitLab/Slack connectors.
"""
from __future__ import annotations

from pathlib import Path

from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.bitbucket_threads import (
    ingest,
    load_thread_files,
    thread_to_chunks,
    thread_to_document,
)

FIXTURE = Path(__file__).parent / "fixtures" / "bitbucket_threads"
WS, REPO = "ws", "team/proj"


def test_ingest_produces_document_and_chunks():
    docs, chunks = ingest(FIXTURE, WS, REPO)
    assert len(docs) == 1
    # PR description + 2 live comments; the deleted comment and the empty one are dropped.
    assert len(chunks) == 3


def test_comment_permalink_shape():
    _, chunks = ingest(FIXTURE, WS, REPO)
    for c in chunks:
        assert c.language == "conversation"
        assert c.metadata["author"]  # non-empty author
    urls = {c.metadata["url"] for c in chunks}
    # the PR description turn points at the bare PR html url
    assert "https://bitbucket.org/team/proj/pull-requests/7" in urls
    # comment turns carry the #comment-<id> anchor — the citable form
    assert "https://bitbucket.org/team/proj/pull-requests/7#comment-101" in urls
    assert "https://bitbucket.org/team/proj/pull-requests/7#comment-104" in urls


def test_deleted_and_empty_comments_dropped():
    thread = load_thread_files(FIXTURE)[0]
    chunks = thread_to_chunks(thread, WS, REPO)
    assert all(c.text.strip() for c in chunks)
    # the deleted comment must never become a turn
    assert not any("was removed" in c.text for c in chunks)


def test_ids_are_deterministic_uuid5_across_two_ingests():
    _, a = ingest(FIXTURE, WS, REPO)
    _, b = ingest(FIXTURE, WS, REPO)
    assert [c.id for c in a] == [c.id for c in b]
    assert len({c.id for c in a}) == 3  # stable, distinct per turn


def test_document_aggregates_thread_text():
    thread = load_thread_files(FIXTURE)[0]
    doc = thread_to_document(thread, WS, REPO)
    assert doc.language == "conversation"
    assert doc.metadata["kind"] == "pr"
    assert "squash" in doc.text.lower()
    assert doc.metadata["url"].endswith("/pull-requests/7")


def test_ingest_is_faithful():
    """Every claim's object is a verbatim substring of its source chunk — ADR-0001,
    held on Bitbucket input exactly as on GitHub/GitLab/Slack."""
    _, chunks = ingest(FIXTURE, WS, REPO)
    compiler = ConversationCompiler()
    total = 0
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, WS)
        for claim in claims:
            assert claim.object in ch.text, f"unfaithful: {claim.object!r} not in chunk"
            total += 1
    assert total >= 1  # the squash-merge convention is claimed from the fixture
