"""Ingest-half tests for the GitLab-threads connector (offline, deterministic).

The fetch half is network and smoke-verified only with partner creds, not here —
same honest posture as the GitHub/Slack connectors.
"""
from __future__ import annotations

from pathlib import Path

from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.gitlab_threads import (
    ingest,
    load_thread_files,
    thread_to_chunks,
    thread_to_document,
)

FIXTURE = Path(__file__).parent / "fixtures" / "gitlab_threads"
WS, REPO = "ws", "acme/widgets"


def test_ingest_produces_document_and_chunks():
    docs, chunks = ingest(FIXTURE, WS, REPO)
    assert len(docs) == 1
    # MR description + 2 human notes; the system note and the empty note are dropped.
    assert len(chunks) == 3


def test_note_permalink_shape():
    _, chunks = ingest(FIXTURE, WS, REPO)
    for c in chunks:
        assert c.language == "conversation"
        assert c.metadata["author"]  # non-empty author
    urls = {c.metadata["url"] for c in chunks}
    # the MR description turn points at the bare MR web_url
    assert "https://gitlab.com/acme/widgets/-/merge_requests/7" in urls
    # note turns carry the #note_<id> anchor — the citable form
    assert "https://gitlab.com/acme/widgets/-/merge_requests/7#note_101" in urls
    assert "https://gitlab.com/acme/widgets/-/merge_requests/7#note_104" in urls


def test_system_and_empty_notes_dropped():
    thread = load_thread_files(FIXTURE)[0]
    chunks = thread_to_chunks(thread, WS, REPO)
    assert all(c.text.strip() for c in chunks)
    # the "changed milestone" system note must never become a turn
    assert not any("changed milestone" in c.text for c in chunks)


def test_ids_are_deterministic_uuid5_across_two_ingests():
    _, a = ingest(FIXTURE, WS, REPO)
    _, b = ingest(FIXTURE, WS, REPO)
    assert [c.id for c in a] == [c.id for c in b]
    assert len({c.id for c in a}) == 3  # stable, distinct per turn


def test_document_aggregates_thread_text():
    thread = load_thread_files(FIXTURE)[0]
    doc = thread_to_document(thread, WS, REPO)
    assert doc.language == "conversation"
    assert doc.metadata["kind"] == "mr"
    assert "squash" in doc.text.lower()
    assert doc.metadata["url"].endswith("/merge_requests/7")


def test_ingest_is_faithful():
    """Every claim's object is a verbatim substring of its source chunk — ADR-0001,
    held on GitLab input exactly as on GitHub/Slack."""
    _, chunks = ingest(FIXTURE, WS, REPO)
    compiler = ConversationCompiler()
    total = 0
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, WS)
        for claim in claims:
            assert claim.object in ch.text, f"unfaithful: {claim.object!r} not in chunk"
            total += 1
    assert total >= 1  # the squash-merge convention is claimed from the fixture
