"""Multi-forge dispatcher — host routing for parse_repo + ingest (S11)."""
from __future__ import annotations

import json
from pathlib import Path

from praxis.connectors.dispatch import ingest, parse_repo

FIX = Path(__file__).parent / "fixtures"


def test_parse_repo_public_urls():
    assert parse_repo("https://github.com/astral-sh/ruff") == ("github", "astral-sh/ruff")
    # gitlab URLs use /-/ separators and may nest groups
    assert parse_repo("https://gitlab.com/acme/widgets/-/merge_requests/7") == (
        "gitlab",
        "acme/widgets",
    )
    assert parse_repo("https://bitbucket.org/team/proj") == ("bitbucket", "team/proj")


def test_parse_repo_bare_slug_defaults_github():
    assert parse_repo("astral-sh/ruff") == ("github", "astral-sh/ruff")


def test_parse_repo_self_hosted_override():
    # a self-hosted GitLab on a private domain can't be detected from the host —
    # the explicit host= override wins and the slug is taken before /-/.
    assert parse_repo("https://git.acme.internal/team/repo", host="gitlab") == (
        "gitlab",
        "team/repo",
    )
    assert parse_repo("team/repo", host="gitlab") == ("gitlab", "team/repo")


def test_ingest_routes_gitlab_by_index_host():
    docs, chunks = ingest(FIX / "gitlab_threads", "ws", "acme/widgets")
    assert len(docs) == 1 and len(chunks) == 3
    # a gitlab-routed chunk carries the gitlab note permalink shape
    assert any("/-/merge_requests/7#note_" in c.metadata["url"] for c in chunks)


def test_ingest_routes_bitbucket_by_index_host():
    docs, chunks = ingest(FIX / "bitbucket_threads", "ws", "team/proj")
    assert len(docs) == 1 and len(chunks) == 3
    # a bitbucket-routed chunk carries the bitbucket comment permalink shape
    assert any("/pull-requests/7#comment-" in c.metadata["url"] for c in chunks)


def test_ingest_legacy_cache_without_host_routes_github():
    # the github fixture predates the host field — it must still route to github.
    docs, chunks = ingest(FIX / "github_threads", "ws", "astral-sh/ruff")
    assert len(docs) == 1 and len(chunks) == 3
    assert all(c.metadata["url"].startswith("https://github.com/") for c in chunks)


def test_ingest_explicit_github_host(tmp_path):
    # an index.json that names github routes to the github connector.
    (tmp_path / "threads").mkdir()
    src = FIX / "github_threads" / "threads"
    for p in src.glob("*.json"):
        (tmp_path / "threads" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "index.json").write_text(json.dumps({"host": "github"}), encoding="utf-8")
    docs, chunks = ingest(tmp_path, "ws", "astral-sh/ruff")
    assert len(docs) == 1 and len(chunks) == 3
