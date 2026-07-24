"""Bitbucket-threads connector — PR discussion into the pipeline (S12).

Mirror of gitlab_threads.py, same two responsibilities:

  fetch_threads(...)   network, one-time, writes raw JSON to a cache dir.
  ingest(...)          pure, offline, deterministic: cached JSON -> Documents + Chunks.

Every emitted chunk carries its real Bitbucket permalink in metadata["url"]
(`<pr html href>#comment-<id>` for comments — see PERMALINK below — the bare PR
`links.html.href` for the description). Chunks are tagged language="conversation"
so the ConversationCompiler claims them, faithfulness + permalinks free.

Fetch uses stdlib urllib with a token from BITBUCKET_TOKEN (Bearer, or Basic when
the token is an `email:api_token` / `user:app_password` pair). No third-party deps —
`atlassian-python-api` (Apache-2.0) is allowed but skipped as unnecessary weight for
plain GETs (reuse-ladder rung 3).
"""
from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from praxis.connectors.thread_common import checksum, chunk_id, doc_id, end_line
from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract

BITBUCKET_API = "https://api.bitbucket.org"
LANGUAGE = "conversation"
HOST = "bitbucket"
# Bitbucket comment anchors are `#comment-<id>` on the PR page.
PERMALINK = "#comment-{id}"


# ── fetch (network) ──────────────────────────────────────────────────────────

def _auth_header(token: Optional[str]) -> Dict[str, str]:
    """Bearer for an API token; Basic for a `user:secret` pair (app password)."""
    if not token:
        return {}
    if ":" in token:
        encoded = base64.b64encode(token.encode("utf-8")).decode("ascii")
        return {"Authorization": f"Basic {encoded}"}
    return {"Authorization": f"Bearer {token}"}


def _get(url: str, token: Optional[str]) -> Any:
    headers = {"User-Agent": "praxis-connector", **_auth_header(token)}
    req = urllib.request.Request(url, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 502, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"Bitbucket API {exc.code} for {url}: {exc.read()[:200]!r}") from exc
    raise RuntimeError(f"Bitbucket API failed after retries: {url}")


def _live(comment: Dict[str, Any]) -> bool:
    """A comment that becomes a turn: not deleted, non-empty body."""
    if comment.get("deleted"):
        return False
    return bool(((comment.get("content") or {}).get("raw") or "").strip())


def fetch_threads(
    repo: str,
    cache_dir: Path,
    *,
    api_base: Optional[str] = None,
    max_threads: int = 40,
    min_comments: int = 4,
    token: Optional[str] = None,
) -> Path:
    """Fetch the most-recently-updated PRs (+ their comments) into cache_dir.

    Writes cache_dir/threads/<id>.json = {"pr": {...}, "comments": [...]} and
    cache_dir/index.json with host="bitbucket". Returns cache_dir. Reproducible:
    re-reading the cache never hits the network. `repo` is `workspace/repo_slug`.
    """
    cache_dir = Path(cache_dir)
    (cache_dir / "threads").mkdir(parents=True, exist_ok=True)
    base = (api_base or BITBUCKET_API).rstrip("/")
    # default listing returns only OPEN PRs; ask for the states where conventions land.
    query = urllib.parse.urlencode(
        [("pagelen", 50), ("state", "MERGED"), ("state", "OPEN"), ("state", "DECLINED")]
    )
    listing = _get(f"{base}/2.0/repositories/{repo}/pullrequests?{query}", token)

    kept: List[Dict[str, Any]] = []
    for pr in listing.get("values", []):  # ponytail: first page only (pagelen=50), same cap as gitlab
        if pr.get("comment_count", 0) < min_comments:
            continue
        pr_id = pr["id"]
        comments = _get(
            f"{base}/2.0/repositories/{repo}/pullrequests/{pr_id}/comments?pagelen=100", token
        ).get("values", [])
        (cache_dir / "threads" / f"{pr_id}.json").write_text(
            json.dumps({"pr": pr, "comments": comments}, indent=2), encoding="utf-8"
        )
        live = [c for c in comments if _live(c)]
        kept.append({"id": pr_id, "title": pr.get("title", ""), "comments": len(live)})
        if len(kept) >= max_threads:
            break

    index = {
        "repo": repo,
        "host": HOST,
        "api_base": base,
        "thread_count": len(kept),
        "threads": kept,
    }
    (cache_dir / "index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    return cache_dir


# ── ingest (pure, offline, deterministic) ────────────────────────────────────

def load_thread_files(cache_dir: Path) -> List[Dict[str, Any]]:
    """Load cached thread JSONs, sorted by PR id for determinism."""
    threads_dir = Path(cache_dir) / "threads"
    files = sorted(threads_dir.glob("*.json"), key=lambda p: int(p.stem))
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _author(actor: Optional[Dict[str, Any]]) -> str:
    actor = actor or {}
    return actor.get("display_name") or actor.get("nickname") or ""


def _pr_html(pr: Dict[str, Any]) -> str:
    return ((pr.get("links") or {}).get("html") or {}).get("href", "")


def thread_to_document(thread: Dict[str, Any], workspace: str, repo: str) -> DocumentContract:
    pr = thread["pr"]
    pr_id = pr["id"]
    path = f"threads/{pr_id}"
    desc = pr.get("description") or ""
    full_text = "\n\n".join(
        [f"# {pr.get('title', '')}", desc]
        + [((c.get("content") or {}).get("raw") or "") for c in thread["comments"] if _live(c)]
    )
    return DocumentContract(
        id=doc_id(workspace, HOST, repo, path),
        workspace=workspace,
        repository=repo,
        path=path,
        language=LANGUAGE,
        mime_type="text/markdown",
        parser="bitbucket_threads",
        encoding="utf-8",
        checksum=checksum(full_text),
        size=len(full_text.encode("utf-8")),
        modified_at=pr.get("updated_on") or pr.get("created_on") or "",
        text=full_text,
        metadata={
            "kind": "pr",
            "number": pr_id,
            "title": pr.get("title", ""),
            "url": _pr_html(pr),
            "state": pr.get("state", ""),
        },
    )


def thread_to_chunks(thread: Dict[str, Any], workspace: str, repo: str) -> List[ChunkContract]:
    """One chunk per authored turn (PR description, then each live comment).

    Deleted comments and empty comments are dropped. Each chunk carries author +
    real permalink URL — the seed of a clickable claim.
    """
    pr = thread["pr"]
    pr_id = pr["id"]
    path = f"threads/{pr_id}"
    d_id = doc_id(workspace, HOST, repo, path)
    pr_html = _pr_html(pr)
    title = pr.get("title", "")

    turns: List[Tuple[str, str, str, str, str]] = []
    # (kind, author, url, created_at, body)
    desc = pr.get("description") or ""
    if desc.strip():
        turns.append((
            "pr",
            _author(pr.get("author")),
            pr_html,
            pr.get("created_on", ""),
            desc,
        ))
    for c in thread["comments"]:
        if not _live(c):
            continue
        cbody = (c.get("content") or {}).get("raw") or ""
        comment_url = f"{pr_html}#comment-{c['id']}" if pr_html else ""
        turns.append((
            "comment",
            _author(c.get("user")),
            comment_url,
            c.get("created_on", ""),
            cbody,
        ))

    chunks: List[ChunkContract] = []
    for index, (kind, author, url, created_at, text) in enumerate(turns):
        chunks.append(ChunkContract(
            id=chunk_id(workspace, HOST, repo, path, index),
            document_id=d_id,
            workspace=workspace,
            repository=repo,
            path=path,
            language=LANGUAGE,
            index=index,
            start_line=1,
            end_line=end_line(text),
            checksum=checksum(text),
            text=text,
            metadata={
                "kind": kind,
                "author": author,
                "url": url,
                "created_at": created_at,
                "thread_number": pr_id,
                "thread_title": title,
            },
        ))
    return chunks


def ingest(
    cache_dir: Path, workspace: str, repo: str
) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Cached JSON -> (documents, chunks). Pure, offline, deterministic."""
    documents: List[DocumentContract] = []
    chunks: List[ChunkContract] = []
    for thread in load_thread_files(cache_dir):
        documents.append(thread_to_document(thread, workspace, repo))
        chunks.extend(thread_to_chunks(thread, workspace, repo))
    return documents, chunks
