"""Confluence connector — ingest an engineering wiki space (S-K3).

Same two-responsibility split every connector here uses:

  fetch_space(...)   network, one-time, writes raw API JSON to a cache dir.
  ingest(...)        pure, offline, deterministic: cached JSON -> Documents + Chunks.

Why Confluence first among the OAuth-requiring sources: engineering wikis are
where ADR-shaped prose actually lives, which is the shape the extractor is tuned
for. Auth is `oauth_core.ATLASSIAN` (ADR-0011) — this module holds no auth logic
of its own and never sees a client secret; it takes a bearer token.

Permalinks come from what the API returned (`_links.webui` joined onto the site
url the token's own `accessible-resources` reported), **not** from a user-typed
flag. A cache with no recorded site url yields chunks with no url rather than a
fabricated one — the same rule `slack_export` follows.

PRIVACY: every page body is run through `redact()` BEFORE a chunk or document is
constructed, and checksums are over the redacted text — raw PII from a partner's
wiki is never persisted. Bodies arrive in Confluence *storage format* (XHTML with
`ac:` macro elements), converted to prose with stdlib `html.parser`; no
third-party HTML or Confluence SDK (reuse ladder rung 3).

Stays inside ADR-0006: fetch, cache, and compile all happen on the user's
machine, and this module imports nothing from `praxis.cloud`.
"""
from __future__ import annotations

import hashlib
import html.parser
import json
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from praxis.connectors.local_docs import _paragraphs
from praxis.connectors.redact import redact
from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract

LANGUAGE = "conversation"
ATLASSIAN_API = "https://api.atlassian.com"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
_NS = uuid.NAMESPACE_URL

# Blank line after these, so `_paragraphs` sees one prose block per wiki block.
_BLOCK_TAGS = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6",
               "tr", "td", "th", "pre", "blockquote"}
# Macro *parameters* are configuration (a macro name, a column width), not prose.
_SKIP_CONTENT_TAGS = {"ac:parameter", "ri:page", "ri:user"}


class ConfluenceError(Exception):
    """A space that isn't there, a site the token can't reach, an API refusal."""


# ── storage format -> prose ─────────────────────────────────────────────────────


class _StorageToText(html.parser.HTMLParser):
    """Confluence storage format (XHTML + `ac:`/`ri:` macro elements) -> plain text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._out: List[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in _SKIP_CONTENT_TAGS:
            self._skip_depth += 1
        elif tag in _BLOCK_TAGS:
            self._out.append("\n\n")

    def handle_endtag(self, tag):
        if tag in _SKIP_CONTENT_TAGS and self._skip_depth:
            self._skip_depth -= 1
        elif tag in _BLOCK_TAGS:
            self._out.append("\n\n")

    def handle_data(self, data):
        if not self._skip_depth:
            self._out.append(data)

    def text(self) -> str:
        joined = "".join(self._out)
        blocks = [" ".join(b.split()) for b in joined.split("\n\n")]
        return "\n\n".join(b for b in blocks if b)


def storage_to_text(storage: str) -> str:
    """Prose from a storage-format body. Deterministic, stdlib only."""
    parser = _StorageToText()
    parser.feed(storage or "")
    parser.close()
    return parser.text()


# ── ingest (pure, offline, deterministic) ───────────────────────────────────────


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _doc_id(workspace: str, repo: str, path: str) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}"))


def _chunk_id(workspace: str, repo: str, path: str, index: int) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}/{index}"))


def _permalink(site_url: str, page: Dict[str, Any]) -> str:
    """The page's real web URL, or "" when the cache recorded no site."""
    webui = ((page.get("_links") or {}).get("webui") or "").strip()
    if not site_url or not webui:
        return ""
    return f"{site_url.rstrip('/')}/wiki{webui}"


def load_space(cache_dir: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """(index, pages) from a fetched cache, pages ordered by id for determinism."""
    cache_dir = Path(cache_dir)
    index_file = cache_dir / "index.json"
    if not index_file.exists():
        raise ConfluenceError(f"no Confluence cache at {cache_dir} — run `praxis fetch` first")
    index = json.loads(index_file.read_text(encoding="utf-8"))
    files = sorted((cache_dir / "pages").glob("*.json"), key=lambda p: p.stem)
    return index, [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _page_path(index: Dict[str, Any], page: Dict[str, Any]) -> str:
    return f"confluence/{index.get('space', 'space')}/{page.get('id', '')}"


def page_to_document(page: Dict[str, Any], index: Dict[str, Any],
                     workspace: str, repo: str) -> DocumentContract:
    path = _page_path(index, page)
    title = page.get("title", "")
    body = storage_to_text(((page.get("body") or {}).get("storage") or {}).get("value", ""))
    text, _ = redact(f"{title}\n\n{body}" if title else body)
    return DocumentContract(
        id=_doc_id(workspace, repo, path), workspace=workspace, repository=repo,
        path=path, language=LANGUAGE, mime_type="text/markdown", parser="confluence",
        encoding="utf-8", checksum=_checksum(text),
        size=len(text.encode("utf-8")),
        modified_at=(page.get("version") or {}).get("createdAt", ""),
        text=text,
        metadata={"kind": "confluence_page", "title": title, "page_id": page.get("id", ""),
                  "space": index.get("space", ""),
                  "url": _permalink(index.get("site_url", ""), page)},
    )


def page_to_chunks(page: Dict[str, Any], index: Dict[str, Any],
                   workspace: str, repo: str) -> List[ChunkContract]:
    """One chunk per prose block, redacted before construction."""
    path = _page_path(index, page)
    doc_id = _doc_id(workspace, repo, path)
    title = page.get("title", "")
    url = _permalink(index.get("site_url", ""), page)
    body = storage_to_text(((page.get("body") or {}).get("storage") or {}).get("value", ""))

    chunks: List[ChunkContract] = []
    for order, (start_line, block) in enumerate(_paragraphs(body)):
        text, _ = redact(block)  # redact BEFORE persisting; checksum is over redacted text
        chunks.append(ChunkContract(
            id=_chunk_id(workspace, repo, path, order), document_id=doc_id,
            workspace=workspace, repository=repo, path=path, language=LANGUAGE,
            index=order, start_line=start_line, end_line=start_line + text.count("\n"),
            checksum=_checksum(text), text=text,
            metadata={
                "kind": "confluence_page", "author": "", "url": url,
                "created_at": (page.get("version") or {}).get("createdAt", ""),
                "thread_title": title, "page_id": page.get("id", ""),
            },
        ))
    return chunks


def ingest(cache_dir: Path, workspace: str, repo: Optional[str] = None
           ) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Cached space JSON -> (documents, chunks). Pure, offline, deterministic, redacted."""
    index, pages = load_space(cache_dir)
    label = repo or f"confluence/{index.get('space', 'space')}"
    documents: List[DocumentContract] = []
    chunks: List[ChunkContract] = []
    for page in pages:
        documents.append(page_to_document(page, index, workspace, label))
        chunks.extend(page_to_chunks(page, index, workspace, label))
    return documents, chunks


def _iter_cache_files(cache_dir: Path) -> List[Path]:
    """The attestation's digest set — exactly what `load_space` reads (ADR-0020)."""
    cache_dir = Path(cache_dir)
    files = [cache_dir / "index.json"] + sorted((cache_dir / "pages").glob("*.json"))
    return [f for f in files if f.is_file()]


# ── fetch (network) ─────────────────────────────────────────────────────────────


def _safe_page_id(page: Dict[str, Any]) -> str:
    """A page id fit to be a filename.

    The id arrives in an API response and is used to build a path. `Path / str`
    does not sandbox `..`, so an id of `../../../.ssh/authorized_keys` from a
    rogue Data Center instance or a MITM'd response would write attacker JSON
    outside the cache. Confluence ids are numeric; anything else is refused.
    """
    page_id = str(page.get("id", ""))
    if not page_id.isdigit():
        raise ConfluenceError(f"refusing a page id that is not numeric: {page_id!r}")
    return page_id


def _get(url: str, token: str) -> Any:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": "praxis-connector",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            # Bounded read: `timeout` caps latency, not payload size, and a
            # compromised or mis-resolved endpoint could otherwise stream until
            # memory ran out.
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ConfluenceError(f"response from {url} exceeds {MAX_RESPONSE_BYTES} bytes")
        return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ConfluenceError(f"Confluence API {exc.code} for {url}") from None
    except urllib.error.URLError as exc:
        raise ConfluenceError(f"could not reach {url}: {exc.reason}") from None


def _resolve_site(api_base: str, token: str, site_url: Optional[str]) -> Tuple[str, str]:
    """(cloud_id, site_url) from the token's own accessible resources.

    The site url is read from the provider rather than typed by the user, so a
    permalink can never point at a site this token was not granted.
    """
    resources = _get(f"{api_base}/oauth/token/accessible-resources", token)
    if not resources:
        raise ConfluenceError("this token can reach no Atlassian site — re-run `praxis auth login`")
    if site_url:
        wanted = site_url.rstrip("/").casefold()  # site urls are host-only
        for res in resources:
            if res.get("url", "").rstrip("/").casefold() == wanted:
                return res.get("id", ""), res.get("url", "")
        raise ConfluenceError(
            f"{site_url} is not among this token's sites: "
            f"{[r.get('url') for r in resources]}")
    return resources[0].get("id", ""), resources[0].get("url", "")


def fetch_space(
    space_key: str,
    cache_dir: Path,
    *,
    token: Optional[str] = None,
    site_url: Optional[str] = None,
    api_base: str = ATLASSIAN_API,
    max_pages: int = 500,
    config_dir: Optional[Path] = None,
) -> Path:
    """Fetch every page of one space into cache_dir. Returns cache_dir.

    Writes cache_dir/pages/<page-id>.json + cache_dir/index.json (carrying the
    site url permalinks are built from), so re-ingesting never hits the network.
    """
    if token is None:
        from praxis.connectors import oauth_core

        tokens = oauth_core.load_tokens(oauth_core.ATLASSIAN, config_dir=config_dir)
        token = tokens.get("access_token") or ""
        if not token:
            raise ConfluenceError("stored Atlassian credential has no access_token")

    cloud_id, resolved_site = _resolve_site(api_base, token, site_url)
    wiki = f"{api_base}/ex/confluence/{cloud_id}/wiki/api/v2"

    spaces = _get(f"{wiki}/spaces?keys={urllib.parse.quote(space_key)}", token)
    results = spaces.get("results") or []
    match = next((s for s in results if s.get("key") == space_key and s.get("id")), None)
    if match is None:
        raise ConfluenceError(
            f"no space {space_key!r} on {resolved_site} — found: "
            f"{[s.get('key') for s in results]}")

    cache_dir = Path(cache_dir)
    (cache_dir / "pages").mkdir(parents=True, exist_ok=True)
    url = f"{wiki}/spaces/{match['id']}/pages?body-format=storage&limit=100"
    kept: List[Dict[str, Any]] = []
    while url and len(kept) < max_pages:
        payload = _get(url, token)
        for page in payload.get("results") or []:
            page_id = _safe_page_id(page)
            (cache_dir / "pages" / f"{page_id}.json").write_text(
                json.dumps(page, indent=2, sort_keys=True), encoding="utf-8")
            kept.append({"id": page_id, "title": page.get("title", "")})
            if len(kept) >= max_pages:
                break
        nxt = (payload.get("_links") or {}).get("next")
        url = f"{api_base}{nxt}" if nxt else ""

    (cache_dir / "index.json").write_text(json.dumps({
        "provider": "confluence", "space": space_key, "site_url": resolved_site,
        "page_count": len(kept), "pages": kept,
    }, indent=2, sort_keys=True), encoding="utf-8")
    return cache_dir
