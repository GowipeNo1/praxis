"""S-K3 gate evals — Confluence space -> certified-skill-eligible claims.

The Gate, verbatim: "a real Confluence-or-Notion space round-trips to
certified-skill-eligible claims with working permalinks; redaction verified
before persistence (same bar as `slack_export.py`'s PII gate)."

What is mechanized here and what is not, stated rather than implied:

  * **Round-trip** is driven end to end — cached space -> chunks -> claims ->
    drafted skill -> `is_certifiable` -> every step citing a real page URL.
  * **The fetch half** runs against a local stdlib fake serving Atlassian's
    documented v2 response shapes (accessible-resources, spaces, pages). It
    proves the client reads the real payload layout; it does **not** prove a
    registered Atlassian app accepts our OAuth registration — that needs a
    public client id and a human at a consent screen, and is carried as a
    founder open item exactly as S-K2 carried it.
  * **Redaction before persistence** is met outright: PII never reaches a
    chunk, a document, or a checksum.
"""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from praxis.connectors import confluence

SITE = "https://acme.atlassian.net"
CLOUD_ID = "11111111-2222-3333-4444-555555555555"

# One page's storage-format body, the shape the v2 API returns: XHTML with
# Confluence macro elements around ordinary prose.
_BODY = (
    "<h2>Deployment</h2>"
    "<p>Every service must be deployed behind a feature flag before release.</p>"
    "<ac:structured-macro ac:name=\"info\"><ac:rich-text-body>"
    "<p>Reviewers should always squash-merge after approval.</p>"
    "</ac:rich-text-body></ac:structured-macro>"
    "<p>Ping ops at ops@acme.example or (415) 555-0132 for a rollback.</p>"
)

_PAGES = [
    {
        "id": "65601",
        "title": "Deployment conventions",
        "spaceId": "9001",
        "version": {"createdAt": "2026-05-04T11:02:00.000Z", "authorId": "557058:abc"},
        "body": {"storage": {"value": _BODY, "representation": "storage"}},
        "_links": {"webui": "/spaces/ENG/pages/65601/Deployment+conventions"},
    },
]


def _cache(tmp_path: Path, *, site_url: str = SITE, pages=None) -> Path:
    """A fetched-space cache, written the way `fetch_space` writes one."""
    cache = tmp_path / "confluence"
    (cache / "pages").mkdir(parents=True, exist_ok=True)
    for page in pages if pages is not None else _PAGES:
        (cache / "pages" / f"{page['id']}.json").write_text(
            json.dumps(page), encoding="utf-8")
    index = {"provider": "confluence", "space": "ENG", "site_url": site_url,
             "page_count": len(pages if pages is not None else _PAGES)}
    (cache / "index.json").write_text(json.dumps(index), encoding="utf-8")
    return cache


# ── ingest: shape, permalinks, faithfulness ─────────────────────────────────────


def test_ingest_yields_one_document_per_page_and_prose_chunks(tmp_path):
    documents, chunks = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    assert len(documents) == 1
    assert documents[0].language == "conversation"
    assert documents[0].parser == "confluence"
    assert len(chunks) >= 2, [c.text for c in chunks]
    assert all(c.document_id == documents[0].id for c in chunks)


def test_storage_format_markup_never_reaches_a_chunk(tmp_path):
    """Confluence bodies are XHTML with macro elements; claims must be made over
    prose, not over `<ac:structured-macro>` tag soup."""
    _, chunks = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    joined = "\n".join(c.text for c in chunks)
    assert "<" not in joined and "ac:" not in joined, joined
    assert "squash-merge after approval" in joined


def test_every_chunk_carries_a_working_page_permalink(tmp_path):
    _, chunks = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    expected = f"{SITE}/wiki/spaces/ENG/pages/65601/Deployment+conventions"
    assert chunks, "no chunks to check"
    for chunk in chunks:
        assert chunk.metadata["url"] == expected, chunk.metadata


def test_no_permalink_is_invented_when_the_site_url_is_unknown(tmp_path):
    """Same honesty rule as `slack_export`: no url beats a fabricated one."""
    _, chunks = confluence.ingest(_cache(tmp_path, site_url=""), "ws", "acme/eng")
    assert chunks
    assert all(c.metadata["url"] == "" for c in chunks)


def test_claims_are_verbatim_substrings_of_their_chunk(tmp_path):
    """ADR-0001 rides the shared ConversationCompiler — assert it, don't assume it."""
    from praxis.compiler.providers.conversation import ConversationCompiler

    _, chunks = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    compiler = ConversationCompiler()
    seen = 0
    for chunk in chunks:
        _, claims, _ = compiler.compile_chunk(chunk, "ws")
        for claim in claims:
            assert claim.object in chunk.text, (claim.object, chunk.text)
            assert claim.metadata["evidence_url"] == chunk.metadata["url"]
            seen += 1
    assert seen, "the corpus produced no claims — the round-trip gate is vacuous"


def test_space_round_trips_to_a_certifiable_skill_with_cited_steps(tmp_path):
    """The Gate's round-trip clause, offline: space -> claims -> skill a human
    may certify, every step citing a real Confluence page URL."""
    from praxis.commands.skills import compile_source
    from praxis.connectors.sources import SOURCES
    from praxis.distiller.skill_distiller import distill, is_certifiable, render_skill

    _, claims = compile_source(SOURCES["confluence"], _cache(tmp_path), "acme/eng")
    drafts = distill(claims)
    assert drafts, "no skill drafted from the space"
    for draft in drafts:
        markdown = render_skill(draft)
        assert is_certifiable(markdown), markdown
        for step in draft.steps:
            assert step.evidence_url.startswith(f"{SITE}/wiki/"), step


# ── redaction before persistence (the S7 PII bar) ───────────────────────────────


def test_pii_is_redacted_before_anything_is_persisted(tmp_path):
    import hashlib

    documents, chunks = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    for text in [d.text for d in documents] + [c.text for c in chunks]:
        assert "ops@acme.example" not in text
        assert "555-0132" not in text
    for chunk in chunks:
        assert chunk.checksum == hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()
    assert any("[EMAIL]" in c.text or "[PHONE]" in c.text for c in chunks)


# ── determinism ─────────────────────────────────────────────────────────────────


def test_ingest_is_deterministic(tmp_path):
    first = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    second = confluence.ingest(_cache(tmp_path), "ws", "acme/eng")
    assert [c.id for c in first[1]] == [c.id for c in second[1]]
    assert [c.checksum for c in first[1]] == [c.checksum for c in second[1]]


# ── fetch half, against a local fake speaking the documented v2 shapes ──────────


class _FakeAtlassian:
    """Serves the three endpoints `fetch_space` calls, with the real payload shapes."""

    def __init__(self):
        self.bearer_tokens = []

        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.bearer_tokens.append(self.headers.get("Authorization"))
                path = self.path.split("?")[0]
                if path == "/oauth/token/accessible-resources":
                    return self._json([{"id": CLOUD_ID, "url": SITE, "name": "acme"}])
                if path == f"/ex/confluence/{CLOUD_ID}/wiki/api/v2/spaces":
                    return self._json({"results": [{"id": "9001", "key": "ENG"}]})
                if path == f"/ex/confluence/{CLOUD_ID}/wiki/api/v2/spaces/9001/pages":
                    return self._json({"results": _PAGES, "_links": {}})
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
    api = _FakeAtlassian()
    yield api
    api.close()


def test_fetch_space_writes_a_cache_that_ingests_offline(tmp_path, fake_api):
    cache = confluence.fetch_space(
        "ENG", tmp_path / "cache", token="ACCESS-TOKEN", api_base=fake_api.api_base)
    index = json.loads((cache / "index.json").read_text(encoding="utf-8"))
    assert index["site_url"] == SITE, index
    assert index["space"] == "ENG"
    assert index["page_count"] == len(_PAGES)
    assert fake_api.bearer_tokens and all(
        t == "Bearer ACCESS-TOKEN" for t in fake_api.bearer_tokens)

    documents, chunks = confluence.ingest(cache, "ws", "acme/eng")
    assert documents and chunks
    assert chunks[0].metadata["url"].startswith(f"{SITE}/wiki/")


def test_fetch_space_refuses_a_space_the_site_does_not_have(tmp_path, fake_api):
    with pytest.raises(confluence.ConfluenceError):
        confluence.fetch_space("NOPE", tmp_path / "cache", token="ACCESS-TOKEN",
                               api_base=fake_api.api_base)


def test_build_confluence_seals_a_brain_and_recomputes(tmp_path, monkeypatch):
    """Shipped means reachable (S-P2's bar, applied to the new source): the flag
    reaches a sealed artifact and `verify --recompute` reproduces it."""
    from typer.testing import CliRunner

    from praxis.app import app

    cache = _cache(tmp_path)
    brain = tmp_path / "brain"
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "skills"))

    built = CliRunner().invoke(app, ["build", "--confluence", str(cache)])
    assert built.exit_code == 0, f"{built.output}\n{built.exception}"
    attested = json.loads((brain / "manifest.json").read_text(encoding="utf-8"))["attestation"]
    assert attested["source"]["kind"] == "confluence"
    assert attested["inputDigests"], "confluence attested no inputs"

    recheck = CliRunner().invoke(app, ["verify", "--recompute"])
    assert recheck.exit_code == 0, recheck.output


# ── security-review regressions (S-K3 pass, all fixed before merge) ─────────────


def test_a_traversing_page_id_is_refused_not_written(tmp_path):
    """HIGH: the page id becomes a filename and `Path / str` does not sandbox
    `..`, so a rogue instance or a MITM'd response could write outside the cache."""
    with pytest.raises(confluence.ConfluenceError):
        confluence._safe_page_id({"id": "../../../../evil"})
    with pytest.raises(confluence.ConfluenceError):
        confluence._safe_page_id({"id": "C:\\Windows\\evil"})
    assert confluence._safe_page_id({"id": "65601"}) == "65601"


def test_an_oversized_response_is_refused_rather_than_buffered(tmp_path, monkeypatch):
    """MEDIUM: `timeout` caps latency, not payload size."""
    monkeypatch.setattr(confluence, "MAX_RESPONSE_BYTES", 16)

    class _Resp:
        def read(self, size=-1):
            return b"x" * 64
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    monkeypatch.setattr(confluence.urllib.request, "urlopen", lambda *a, **k: _Resp())
    with pytest.raises(confluence.ConfluenceError, match="exceeds"):
        confluence._get("https://example.invalid/x", "TOKEN")


def test_site_selection_is_case_insensitive(tmp_path, fake_api):
    """LOW: a host differing only in case is the same site, not a missing one."""
    cache = confluence.fetch_space(
        "ENG", tmp_path / "cache", token="ACCESS-TOKEN",
        site_url=SITE.upper(), api_base=fake_api.api_base)
    index = json.loads((cache / "index.json").read_text(encoding="utf-8"))
    assert index["site_url"] == SITE


# ── ADR-0006 boundary ───────────────────────────────────────────────────────────


def test_connector_never_imports_the_cloud(tmp_path):
    """Structural guard, same shape as `oauth_core`'s: partner wiki content and
    the Atlassian token have no path to the gateway."""
    import ast

    tree = ast.parse(Path(confluence.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not [m for m in imported if m.startswith("praxis.cloud")], imported
