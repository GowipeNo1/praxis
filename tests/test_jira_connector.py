"""S-K5 gate evals — a Jira project -> certified-skill-eligible claims.

The Gate (S-K5's own section ships a *Why* but no Gate line; this is the S-K
track's standing gate, taken verbatim from S-K3 and adapted to this source):
"a real Jira-or-Linear project round-trips to certified-skill-eligible claims
with working permalinks; redaction verified before persistence (same bar as
`slack_export.py`'s PII gate)."

What is mechanized here and what is not, stated rather than implied:

  * **Round-trip** is driven end to end — cached project -> chunks -> claims ->
    drafted skill -> `is_certifiable` -> every step citing a real issue URL.
  * **The fetch half** runs against a local stdlib fake serving Jira Cloud's
    documented v3 response shapes (accessible-resources, project search,
    `search/jql`, issue comments). It proves the client reads the documented
    payload layout; it does **not** prove a registered Atlassian app accepts our
    OAuth registration — that needs a public client id and a human at a consent
    screen, carried as the same founder open item S-K2/S-K3 carried.
  * **Jira, not Linear.** The sprint names "Jira / Linear"; Jira reuses
    `oauth_core.ATLASSIAN`, the same host, and the same `praxis auth` entry
    (reuse ladder), where Linear needs a new provider profile and a GraphQL
    client. Linear is not implemented and nothing here claims it is.
  * **Redaction before persistence** is met outright: PII never reaches a chunk,
    a document, or a checksum.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from praxis.connectors import jira

SITE = "https://acme.atlassian.net"
CLOUD_ID = "11111111-2222-3333-4444-555555555555"


def _doc(*paragraphs: str) -> dict:
    """An ADF document — the shape the v3 API returns for description/comment."""
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": p}]}
            for p in paragraphs
        ],
    }


_DESCRIPTION = {
    "type": "doc",
    "version": 1,
    "content": [
        {"type": "heading", "attrs": {"level": 2},
         "content": [{"type": "text", "text": "Deployment"}]},
        {"type": "paragraph", "content": [
            {"type": "text", "text": "Every service must be deployed behind a "
                                     "feature flag before release."}]},
        {"type": "bulletList", "content": [
            {"type": "listItem", "content": [
                {"type": "paragraph", "content": [
                    {"type": "text",
                     "text": "Reviewers should always squash-merge after approval."}]}]}]},
        {"type": "codeBlock", "attrs": {"language": "bash"},
         "content": [{"type": "text", "text": "kubectl rollout undo deploy/api"}]},
        {"type": "paragraph", "content": [
            {"type": "text", "text": "Ping ops at ops@acme.example or (415) 555-0132 "
                                     "for a rollback."}]},
    ],
}

_ISSUES = [
    {
        "id": "10101",
        "key": "ENG-42",
        "fields": {
            "summary": "Deployment conventions",
            "description": _DESCRIPTION,
            "created": "2026-05-04T11:02:00.000+0000",
        },
    },
]

_COMMENTS = {
    "ENG-42": [
        {
            "id": "20201",
            "created": "2026-05-05T09:00:00.000+0000",
            "author": {"displayName": "Dana"},
            "body": _doc("Rollbacks must be announced in #incidents before they start."),
        },
    ],
}


def _cache(tmp_path: Path, *, site_url: str = SITE, issues=None, comments=None) -> Path:
    """A fetched-project cache, written the way `fetch_project` writes one."""
    cache = tmp_path / "jira"
    (cache / "issues").mkdir(parents=True, exist_ok=True)
    issues = _ISSUES if issues is None else issues
    comments = _COMMENTS if comments is None else comments
    for issue in issues:
        record = dict(issue)
        record["comments"] = comments.get(issue["key"], [])
        (cache / "issues" / f"{issue['key']}.json").write_text(
            json.dumps(record), encoding="utf-8")
    (cache / "index.json").write_text(json.dumps({
        "provider": "jira", "project": "ENG", "site_url": site_url,
        "issue_count": len(issues),
    }), encoding="utf-8")
    return cache


# ── ingest: shape, permalinks, faithfulness ─────────────────────────────────────


def test_ingest_yields_one_document_per_issue_and_prose_chunks(tmp_path):
    documents, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    assert len(documents) == 1
    assert documents[0].language == "conversation"
    assert documents[0].parser == "jira"
    assert len(chunks) >= 3, [c.text for c in chunks]
    assert all(c.document_id == documents[0].id for c in chunks)


def test_adf_nodes_become_prose_not_json(tmp_path):
    """Descriptions arrive as an ADF node tree; claims must be made over prose,
    not over `{"type": "paragraph"}` serialized into text."""
    _, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    joined = "\n".join(c.text for c in chunks)
    assert '"type"' not in joined and "paragraph" not in joined, joined
    assert "squash-merge after approval" in joined
    assert "Every service must be deployed behind a feature flag" in joined


def test_comments_are_ingested_as_their_own_chunks(tmp_path):
    """The decision usually lives in the thread, not the description — a
    connector that drops comments ingests the ticket and misses the point."""
    _, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    comment_chunks = [c for c in chunks if c.metadata["kind"] == "jira_comment"]
    assert comment_chunks, [c.metadata["kind"] for c in chunks]
    assert any("announced in #incidents" in c.text for c in comment_chunks)
    assert comment_chunks[0].metadata["author"] == "Dana"


def test_every_chunk_carries_a_working_issue_permalink(tmp_path):
    _, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    assert chunks
    for chunk in chunks:
        assert chunk.metadata["url"].startswith(f"{SITE}/browse/ENG-42"), chunk.metadata
    comment = next(c for c in chunks if c.metadata["kind"] == "jira_comment")
    assert comment.metadata["url"] == f"{SITE}/browse/ENG-42?focusedCommentId=20201"


def test_no_permalink_is_invented_when_the_site_url_is_unknown(tmp_path):
    """Same honesty rule as `slack_export`/`confluence`: no url beats a fake one."""
    _, chunks = jira.ingest(_cache(tmp_path, site_url=""), "ws", "acme/eng")
    assert chunks
    assert all(c.metadata["url"] == "" for c in chunks)


def test_claims_are_verbatim_substrings_of_their_chunk(tmp_path):
    """ADR-0001 rides the shared ConversationCompiler — assert it, don't assume it."""
    from praxis.compiler.providers.conversation import ConversationCompiler

    _, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    compiler = ConversationCompiler()
    seen = 0
    for chunk in chunks:
        _, claims, _ = compiler.compile_chunk(chunk, "ws")
        for claim in claims:
            assert claim.object in chunk.text, (claim.object, chunk.text)
            assert claim.metadata["evidence_url"] == chunk.metadata["url"]
            seen += 1
    assert seen, "the corpus produced no claims — the round-trip gate is vacuous"


def test_project_round_trips_to_a_certifiable_skill_with_cited_steps(tmp_path):
    """The Gate's round-trip clause, offline: project -> claims -> skill a human
    may certify, every step citing a real Jira issue URL."""
    from praxis.commands.skills import compile_source
    from praxis.connectors.sources import SOURCES
    from praxis.distiller.skill_distiller import distill, is_certifiable, render_skill

    _, claims = compile_source(SOURCES["jira"], _cache(tmp_path), "acme/eng")
    drafts = distill(claims)
    assert drafts, "no skill drafted from the project"
    for draft in drafts:
        markdown = render_skill(draft)
        assert is_certifiable(markdown), markdown
        for step in draft.steps:
            assert step.evidence_url.startswith(f"{SITE}/browse/"), step


# ── redaction before persistence (the S7 PII bar) ───────────────────────────────


def test_pii_is_redacted_before_anything_is_persisted(tmp_path):
    import hashlib

    documents, chunks = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    for text in [d.text for d in documents] + [c.text for c in chunks]:
        assert "ops@acme.example" not in text
        assert "555-0132" not in text
    for chunk in chunks:
        assert chunk.checksum == hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()
    assert any("[EMAIL]" in c.text or "[PHONE]" in c.text for c in chunks)


# ── determinism ─────────────────────────────────────────────────────────────────


def test_ingest_is_deterministic(tmp_path):
    first = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    second = jira.ingest(_cache(tmp_path), "ws", "acme/eng")
    assert [c.id for c in first[1]] == [c.id for c in second[1]]
    assert [c.checksum for c in first[1]] == [c.checksum for c in second[1]]


def test_issue_order_follows_the_key_number_not_the_filename(tmp_path):
    """Chunk index (hence claim id) follows issue order, and `ENG-9` sorts after
    `ENG-10` as a string — the same newest-first trap S-K4 pinned for Slack."""
    issues = [
        {"id": "1", "key": "ENG-9", "fields": {"summary": "Nine", "description": None}},
        {"id": "2", "key": "ENG-10", "fields": {"summary": "Ten", "description": None}},
    ]
    documents, _ = jira.ingest(_cache(tmp_path, issues=issues, comments={}), "ws", "acme/eng")
    assert [d.metadata["issue_key"] for d in documents] == ["ENG-9", "ENG-10"]


# ── fetch half, against a local fake speaking the documented v3 shapes ──────────


class _FakeJira:
    """Serves the four endpoints `fetch_project` calls, with the real shapes."""

    def __init__(self):
        self.bearer_tokens = []
        self.paths = []
        outer = self
        api = f"/ex/jira/{CLOUD_ID}/rest/api/3"

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.bearer_tokens.append(self.headers.get("Authorization"))
                outer.paths.append(self.path)
                path = self.path.split("?")[0]
                if path == "/oauth/token/accessible-resources":
                    return self._json([{"id": CLOUD_ID, "url": SITE, "name": "acme"}])
                if path == f"{api}/project/search":
                    return self._json({"values": [{"id": "10001", "key": "ENG",
                                                   "name": "Engineering"}]})
                if path == f"{api}/search/jql":
                    return self._json({"issues": _ISSUES, "isLast": True})
                if path.startswith(f"{api}/issue/") and path.endswith("/comment"):
                    key = path.split("/issue/")[1].split("/comment")[0]
                    comments = _COMMENTS.get(key, [])
                    return self._json({"comments": comments, "startAt": 0,
                                       "maxResults": 100, "total": len(comments)})
                self.send_response(404)
                self.end_headers()

            def _json(self, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @property
    def api_base(self) -> str:
        host, port = self.httpd.server_address[0], self.httpd.server_address[1]
        return f"http://{host}:{port}"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def fake_api():
    api = _FakeJira()
    yield api
    api.close()


def test_fetch_project_writes_a_cache_that_ingests_offline(tmp_path, fake_api):
    cache = jira.fetch_project(
        "ENG", tmp_path / "cache", token="ACCESS-TOKEN", api_base=fake_api.api_base)
    index = json.loads((cache / "index.json").read_text(encoding="utf-8"))
    assert index["site_url"] == SITE, index
    assert index["project"] == "ENG"
    assert index["issue_count"] == len(_ISSUES)
    assert fake_api.bearer_tokens and all(
        t == "Bearer ACCESS-TOKEN" for t in fake_api.bearer_tokens)

    documents, chunks = jira.ingest(cache, "ws", "acme/eng")
    assert documents and chunks
    assert chunks[0].metadata["url"].startswith(f"{SITE}/browse/")
    assert any(c.metadata["kind"] == "jira_comment" for c in chunks), \
        "the fetch half dropped comments the ingest half expects"


def test_fetch_project_refuses_a_project_the_site_does_not_have(tmp_path, fake_api):
    with pytest.raises(jira.JiraError):
        jira.fetch_project("NOPE", tmp_path / "cache", token="ACCESS-TOKEN",
                           api_base=fake_api.api_base)


def test_build_jira_seals_a_brain_and_recomputes(tmp_path, monkeypatch):
    """Shipped means reachable (S-P2's bar, applied to the new source): the flag
    reaches a sealed artifact and `verify --recompute` reproduces it."""
    from typer.testing import CliRunner

    from praxis.app import app

    cache = _cache(tmp_path)
    brain = tmp_path / "brain"
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "skills"))

    built = CliRunner().invoke(app, ["build", "--jira", str(cache)])
    assert built.exit_code == 0, f"{built.output}\n{built.exception}"
    attested = json.loads((brain / "manifest.json").read_text(encoding="utf-8"))["attestation"]
    assert attested["source"]["kind"] == "jira"
    assert attested["inputDigests"], "jira attested no inputs"

    recheck = CliRunner().invoke(app, ["verify", "--recompute"])
    assert recheck.exit_code == 0, recheck.output


# ── security regressions, carried forward from the S-K3 review pass ─────────────


def test_a_traversing_issue_key_is_refused_not_written(tmp_path):
    """The issue key becomes a filename and `Path / str` does not sandbox `..`,
    so a rogue instance or a MITM'd response could write outside the cache."""
    with pytest.raises(jira.JiraError):
        jira._safe_issue_key({"key": "../../../../evil"})
    with pytest.raises(jira.JiraError):
        jira._safe_issue_key({"key": "C:\\Windows\\evil"})
    assert jira._safe_issue_key({"key": "ENG-42"}) == "ENG-42"


def test_an_oversized_response_is_refused_rather_than_buffered(tmp_path, monkeypatch):
    """`timeout` caps latency, not payload size."""
    monkeypatch.setattr(jira, "MAX_RESPONSE_BYTES", 16)

    class _Resp:
        def read(self, size=-1):
            return b"x" * 64

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(jira.urllib.request, "urlopen", lambda *a, **k: _Resp())
    with pytest.raises(jira.JiraError, match="exceeds"):
        jira._get("https://example.invalid/x", "TOKEN")


# ── ADR-0006 boundary ───────────────────────────────────────────────────────────


def test_connector_never_imports_the_cloud():
    """Structural guard: partner ticket content and the Atlassian token have no
    path to the gateway."""
    import ast

    tree = ast.parse(Path(jira.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not [m for m in imported if m.startswith("praxis.cloud")], imported
