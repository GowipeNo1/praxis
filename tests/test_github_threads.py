"""Ingest-half tests for the GitHub-threads connector (offline, deterministic).

The fetch half is network and exercised by the real spike run, not here.
"""
from __future__ import annotations

from pathlib import Path

from praxis.connectors.github_threads import (
    ingest,
    load_thread_files,
    thread_to_chunks,
    thread_to_document,
)

FIXTURE = Path(__file__).parent / "fixtures" / "github_threads"
WS, REPO = "ws", "astral-sh/ruff"


def test_ingest_produces_document_and_chunks():
    docs, chunks = ingest(FIXTURE, WS, REPO)
    assert len(docs) == 1
    # 1 issue body + 2 non-empty comments (the empty bot comment is dropped) = 3
    assert len(chunks) == 3


def test_every_chunk_carries_a_real_permalink():
    _, chunks = ingest(FIXTURE, WS, REPO)
    for c in chunks:
        assert c.language == "conversation"
        assert c.metadata["url"].startswith("https://github.com/astral-sh/ruff/")
        assert c.metadata["author"]  # non-empty author
    # the comment permalinks are the anchored ones we must be able to cite
    urls = {c.metadata["url"] for c in chunks}
    assert "https://github.com/astral-sh/ruff/issues/4242#issuecomment-2" in urls


def test_empty_comment_dropped():
    thread = load_thread_files(FIXTURE)[0]
    chunks = thread_to_chunks(thread, WS, REPO)
    assert all(c.text.strip() for c in chunks)


def test_ids_are_deterministic():
    _, a = ingest(FIXTURE, WS, REPO)
    _, b = ingest(FIXTURE, WS, REPO)
    assert [c.id for c in a] == [c.id for c in b]
    # chunk ids are stable uuid5s, distinct per turn
    assert len({c.id for c in a}) == 3


def test_document_aggregates_thread_text():
    thread = load_thread_files(FIXTURE)[0]
    doc = thread_to_document(thread, WS, REPO)
    assert doc.language == "conversation"
    assert doc.metadata["kind"] == "issue"
    assert "release" in doc.text.lower()
    assert doc.metadata["url"].endswith("/issues/4242")
