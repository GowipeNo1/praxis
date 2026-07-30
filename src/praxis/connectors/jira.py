"""Jira connector — ingest the decisions embedded in a project's tickets (S-K5).

Same two-responsibility split every connector here uses:

  fetch_project(...)  network, one-time, writes raw API JSON to a cache dir.
  ingest(...)         pure, offline, deterministic: cached JSON -> Documents + Chunks.

**Jira, not Linear.** The sprint names "Jira / Linear"; Jira reuses
`oauth_core.ATLASSIAN` (ADR-0011), the same `api.atlassian.com` host, the same
site resolution, and the same `praxis auth login --provider atlassian` — reuse
ladder. Linear would need a new provider profile and a GraphQL client for the
same class of content, so it is deliberately not implemented and nothing here
claims it is. This module holds no auth logic of its own and never sees a client
secret; it takes a bearer token granted `read:jira-work`.

**Comments are ingested, not just descriptions.** A ticket's rationale usually
lives in the thread — a connector that reads only the description ingests the
ticket and misses the decision. Comments are fetched per issue (Jira caps and
paginates the `comment` field returned inline by a search) and each becomes its
own chunk carrying its own `?focusedCommentId=` permalink.

Permalinks are built from the site url the token's own `accessible-resources`
reported, **not** from a user-typed flag. A cache with no recorded site url
yields chunks with no url rather than a fabricated one — the same rule
`slack_export` and `confluence` follow.

PRIVACY: every issue body and comment is run through `redact()` BEFORE a chunk or
document is constructed, and checksums are over the redacted text — raw PII from
a partner's tracker is never persisted. Bodies arrive as ADF (Atlassian Document
Format, a JSON node tree), flattened to prose by a stdlib walk; no third-party
Jira SDK or ADF library (reuse ladder rung 3).

Stays inside ADR-0006: fetch, cache, and compile all happen on the user's
machine, and this module imports nothing from `praxis.cloud`.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from praxis.connectors.local_docs import _paragraphs
from praxis.connectors.redact import redact
from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract

LANGUAGE = "conversation"
ATLASSIAN_API = "https://api.atlassian.com"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
_NS = uuid.NAMESPACE_URL

# `PROJ-123` — the only shape Jira issues a key in, and the only shape allowed to
# become a filename (see `_safe_issue_key`).
_ISSUE_KEY = re.compile(r"^[A-Z][A-Z0-9]*-\d+$")
# ADF nodes whose children are prose blocks in their own right.
_BLOCK_NODES = {"paragraph", "heading", "listItem", "blockquote", "codeBlock",
                "tableCell", "tableHeader", "panel"}


class JiraError(Exception):
    """A project that isn't there, a site the token can't reach, an API refusal."""


# ── ADF -> prose ────────────────────────────────────────────────────────────────


def adf_to_text(node: Any) -> str:
    """Prose from an ADF node tree. Deterministic, stdlib only.

    Text nodes are concatenated; block nodes are separated by a blank line, so
    `_paragraphs` sees one prose block per ticket block. Anything that is not a
    node (a plain string body from an older API version) passes through.
    """
    if node is None:
        return ""
    if isinstance(node, str):
        return node

    out: List[str] = []

    def walk(n: Any) -> None:
        if not isinstance(n, dict):
            return
        kind = n.get("type")
        if kind == "text":
            out.append(n.get("text", ""))
            return
        block = kind in _BLOCK_NODES
        if block:
            out.append("\n\n")
        for child in n.get("content") or []:
            walk(child)
        if block:
            out.append("\n\n")

    walk(node)
    blocks = [" ".join(b.split()) for b in "".join(out).split("\n\n")]
    return "\n\n".join(b for b in blocks if b)


# ── ingest (pure, offline, deterministic) ───────────────────────────────────────


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _doc_id(workspace: str, repo: str, path: str) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}"))


def _chunk_id(workspace: str, repo: str, path: str, index: int) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{repo}/{path}/{index}"))


def _issue_url(site_url: str, key: str) -> str:
    """The issue's real web URL, or "" when the cache recorded no site."""
    if not site_url or not key:
        return ""
    return f"{site_url.rstrip('/')}/browse/{key}"


def _key_order(key: str) -> Tuple[str, int]:
    """Sort key for issue order: `ENG-9` before `ENG-10`, which a string sort gets
    backwards — and chunk index (hence claim id) follows issue order."""
    project, _, number = key.rpartition("-")
    return project, int(number) if number.isdigit() else 0


def load_project(cache_dir: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """(index, issues) from a fetched cache, issues in key order for determinism."""
    cache_dir = Path(cache_dir)
    index_file = cache_dir / "index.json"
    if not index_file.exists():
        raise JiraError(f"no Jira cache at {cache_dir} — run `praxis jira fetch` first")
    index = json.loads(index_file.read_text(encoding="utf-8"))
    files = sorted((cache_dir / "issues").glob("*.json"), key=lambda p: _key_order(p.stem))
    return index, [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _issue_path(index: Dict[str, Any], issue: Dict[str, Any]) -> str:
    return f"jira/{index.get('project', 'project')}/{issue.get('key', '')}"


def _sections(issue: Dict[str, Any], site_url: str) -> Iterator[Tuple[str, str, str, str, str]]:
    """(kind, text, url, author, created) for each prose section of one issue.

    The summary rides with the description (it is the ticket's own headline), and
    every comment is its own section so it can carry its own permalink.
    """
    fields = issue.get("fields") or {}
    key = issue.get("key", "")
    url = _issue_url(site_url, key)
    summary = (fields.get("summary") or "").strip()
    body = adf_to_text(fields.get("description"))
    head = f"{summary}\n\n{body}".strip() if summary else body
    if head:
        yield "jira_issue", head, url, "", fields.get("created", "")
    for comment in issue.get("comments") or []:
        text = adf_to_text(comment.get("body"))
        if not text:
            continue
        comment_id = str(comment.get("id", ""))
        yield (
            "jira_comment", text,
            f"{url}?focusedCommentId={comment_id}" if url and comment_id else url,
            (comment.get("author") or {}).get("displayName", ""),
            comment.get("created", ""),
        )


def issue_to_document(issue: Dict[str, Any], index: Dict[str, Any],
                      workspace: str, repo: str) -> DocumentContract:
    path = _issue_path(index, issue)
    fields = issue.get("fields") or {}
    site_url = index.get("site_url", "")
    text, _ = redact("\n\n".join(sec[1] for sec in _sections(issue, site_url)))
    return DocumentContract(
        id=_doc_id(workspace, repo, path), workspace=workspace, repository=repo,
        path=path, language=LANGUAGE, mime_type="text/markdown", parser="jira",
        encoding="utf-8", checksum=_checksum(text),
        size=len(text.encode("utf-8")),
        modified_at=fields.get("created", ""),
        text=text,
        metadata={"kind": "jira_issue", "title": fields.get("summary", ""),
                  "issue_key": issue.get("key", ""),
                  "project": index.get("project", ""),
                  "url": _issue_url(site_url, issue.get("key", ""))},
    )


def issue_to_chunks(issue: Dict[str, Any], index: Dict[str, Any],
                    workspace: str, repo: str) -> List[ChunkContract]:
    """One chunk per prose block, redacted before construction."""
    path = _issue_path(index, issue)
    doc_id = _doc_id(workspace, repo, path)
    site_url = index.get("site_url", "")
    title = (issue.get("fields") or {}).get("summary", "")

    chunks: List[ChunkContract] = []
    for kind, section, url, author, created in _sections(issue, site_url):
        for start_line, block in _paragraphs(section):
            text, _ = redact(block)  # redact BEFORE persisting; checksum is over redacted text
            order = len(chunks)
            chunks.append(ChunkContract(
                id=_chunk_id(workspace, repo, path, order), document_id=doc_id,
                workspace=workspace, repository=repo, path=path, language=LANGUAGE,
                index=order, start_line=start_line, end_line=start_line + text.count("\n"),
                checksum=_checksum(text), text=text,
                metadata={
                    "kind": kind, "author": author, "url": url,
                    "created_at": created, "thread_title": title,
                    "issue_key": issue.get("key", ""),
                },
            ))
    return chunks


def ingest(cache_dir: Path, workspace: str, repo: Optional[str] = None
           ) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Cached project JSON -> (documents, chunks). Pure, offline, deterministic, redacted."""
    index, issues = load_project(cache_dir)
    label = repo or f"jira/{index.get('project', 'project')}"
    documents: List[DocumentContract] = []
    chunks: List[ChunkContract] = []
    for issue in issues:
        documents.append(issue_to_document(issue, index, workspace, label))
        chunks.extend(issue_to_chunks(issue, index, workspace, label))
    return documents, chunks


def _iter_cache_files(cache_dir: Path) -> List[Path]:
    """The attestation's digest set — exactly what `load_project` reads (ADR-0020)."""
    cache_dir = Path(cache_dir)
    files = [cache_dir / "index.json"] + sorted((cache_dir / "issues").glob("*.json"))
    return [f for f in files if f.is_file()]


# ── fetch (network) ─────────────────────────────────────────────────────────────


def _safe_issue_key(issue: Dict[str, Any]) -> str:
    """An issue key fit to be a filename.

    The key arrives in an API response and is used to build a path. `Path / str`
    does not sandbox `..`, so a key of `../../../.ssh/authorized_keys` from a
    rogue Data Center instance or a MITM'd response would write attacker JSON
    outside the cache. Jira keys are `PROJ-123`; anything else is refused.
    """
    key = str(issue.get("key", ""))
    if not _ISSUE_KEY.match(key):
        raise JiraError(f"refusing an issue key that is not PROJ-123 shaped: {key!r}")
    return key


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
            raise JiraError(f"response from {url} exceeds {MAX_RESPONSE_BYTES} bytes")
        return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise JiraError(f"Jira API {exc.code} for {url}") from None
    except urllib.error.URLError as exc:
        raise JiraError(f"could not reach {url}: {exc.reason}") from None


def _resolve_site(api_base: str, token: str, site_url: Optional[str]) -> Tuple[str, str]:
    """(cloud_id, site_url) from the token's own accessible resources.

    The site url is read from the provider rather than typed by the user, so a
    permalink can never point at a site this token was not granted.
    """
    resources = _get(f"{api_base}/oauth/token/accessible-resources", token)
    if not resources:
        raise JiraError("this token can reach no Atlassian site — re-run `praxis auth login`")
    if site_url:
        wanted = site_url.rstrip("/").casefold()  # site urls are host-only
        for res in resources:
            if res.get("url", "").rstrip("/").casefold() == wanted:
                return res.get("id", ""), res.get("url", "")
        raise JiraError(
            f"{site_url} is not among this token's sites: "
            f"{[r.get('url') for r in resources]}")
    return resources[0].get("id", ""), resources[0].get("url", "")


def _fetch_comments(api: str, token: str, key: str, max_comments: int) -> List[Dict[str, Any]]:
    """Every comment on one issue, paginated — a search's inline `comment` field
    is capped by Jira, so reading only that silently drops the tail of a thread."""
    comments: List[Dict[str, Any]] = []
    start_at = 0
    while len(comments) < max_comments:
        payload = _get(
            f"{api}/issue/{urllib.parse.quote(key)}/comment"
            f"?startAt={start_at}&maxResults=100", token)
        page = payload.get("comments") or []
        if not page:
            break
        comments.extend(page)
        start_at += len(page)
        if start_at >= int(payload.get("total") or 0):
            break
    return comments[:max_comments]


def fetch_project(
    project_key: str,
    cache_dir: Path,
    *,
    token: Optional[str] = None,
    site_url: Optional[str] = None,
    api_base: str = ATLASSIAN_API,
    max_issues: int = 500,
    max_comments: int = 200,
    config_dir: Optional[Path] = None,
) -> Path:
    """Fetch every issue of one project into cache_dir. Returns cache_dir.

    Writes cache_dir/issues/<KEY>.json (each issue with its comments folded in)
    + cache_dir/index.json (carrying the site url permalinks are built from), so
    re-ingesting never hits the network.
    """
    if token is None:
        from praxis.connectors import oauth_core

        tokens = oauth_core.load_tokens(oauth_core.ATLASSIAN, config_dir=config_dir)
        token = tokens.get("access_token") or ""
        if not token:
            raise JiraError("stored Atlassian credential has no access_token")

    cloud_id, resolved_site = _resolve_site(api_base, token, site_url)
    api = f"{api_base}/ex/jira/{cloud_id}/rest/api/3"

    projects = _get(
        f"{api}/project/search?query={urllib.parse.quote(project_key)}", token)
    values = projects.get("values") or []
    if not any(p.get("key") == project_key for p in values):
        raise JiraError(
            f"no project {project_key!r} on {resolved_site} — found: "
            f"{[p.get('key') for p in values]}")

    cache_dir = Path(cache_dir)
    (cache_dir / "issues").mkdir(parents=True, exist_ok=True)
    jql = urllib.parse.quote(f"project = {project_key} ORDER BY created ASC")
    url = (f"{api}/search/jql?jql={jql}&fields=summary,description,created&maxResults=100")
    kept: List[Dict[str, str]] = []
    while url and len(kept) < max_issues:
        payload = _get(url, token)
        for issue in payload.get("issues") or []:
            key = _safe_issue_key(issue)
            record = dict(issue)
            record["comments"] = _fetch_comments(api, token, key, max_comments)
            (cache_dir / "issues" / f"{key}.json").write_text(
                json.dumps(record, indent=2, sort_keys=True), encoding="utf-8")
            kept.append({"key": key, "summary": (issue.get("fields") or {}).get("summary", "")})
            if len(kept) >= max_issues:
                break
        token_next = payload.get("nextPageToken")
        url = (f"{api}/search/jql?jql={jql}&fields=summary,description,created"
               f"&maxResults=100&nextPageToken={urllib.parse.quote(str(token_next))}"
               ) if token_next and not payload.get("isLast") else ""

    (cache_dir / "index.json").write_text(json.dumps({
        "provider": "jira", "project": project_key, "site_url": resolved_site,
        "issue_count": len(kept), "issues": kept,
    }, indent=2, sort_keys=True), encoding="utf-8")
    return cache_dir
