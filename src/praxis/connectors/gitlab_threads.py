"""GitLab-threads connector — MR discussion into the pipeline (S11).

Mirror of github_threads.py, same two responsibilities:

  fetch_threads(...)   network, one-time, writes raw JSON to a cache dir.
  ingest(...)          pure, offline, deterministic: cached JSON -> Documents + Chunks.

Every emitted chunk carries its real GitLab permalink in metadata["url"]
(`<mr web_url>#note_<id>` for notes, the bare `web_url` for the MR description).
Chunks are tagged language="conversation" so the ConversationCompiler claims them,
faithfulness + permalinks free.

Fetch uses stdlib urllib with a PRIVATE-TOKEN from GITLAB_TOKEN. No third-party
deps — `python-gitlab` is LGPL-3.0 and BANNED (CLAUDE.md OSS gate).
"""
from __future__ import annotations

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

GITLAB_API = "https://gitlab.com"
LANGUAGE = "conversation"
HOST = "gitlab"


# ── fetch (network) ──────────────────────────────────────────────────────────

def _get(url: str, token: Optional[str]) -> Any:
    headers = {"User-Agent": "praxis-connector"}
    if token:
        headers["PRIVATE-TOKEN"] = token
    req = urllib.request.Request(url, headers=headers)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 502, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise RuntimeError(f"GitLab API {exc.code} for {url}: {exc.read()[:200]!r}") from exc
    raise RuntimeError(f"GitLab API failed after retries: {url}")


def fetch_threads(
    repo: str,
    cache_dir: Path,
    *,
    api_base: Optional[str] = None,
    max_threads: int = 40,
    min_comments: int = 4,
    token: Optional[str] = None,
) -> Path:
    """Fetch the most-recently-updated MRs (+ their notes) into cache_dir.

    Writes cache_dir/threads/<iid>.json = {"mr": {...}, "notes": [...]} and
    cache_dir/index.json with host="gitlab". Returns cache_dir. Reproducible:
    re-reading the cache never hits the network. `repo` is `group[/subgroup]/project`;
    `api_base` overrides the host for a self-hosted GitLab.
    """
    cache_dir = Path(cache_dir)
    (cache_dir / "threads").mkdir(parents=True, exist_ok=True)
    base = (api_base or GITLAB_API).rstrip("/")
    enc = urllib.parse.quote(repo, safe="")  # group/project -> group%2Fproject

    listing = _get(
        f"{base}/api/v4/projects/{enc}/merge_requests"
        f"?order_by=updated_at&per_page=100",
        token,
    )

    kept: List[Dict[str, Any]] = []
    for mr in listing:
        if mr.get("user_notes_count", 0) < min_comments:
            continue
        iid = mr["iid"]
        notes = _get(
            f"{base}/api/v4/projects/{enc}/merge_requests/{iid}/notes?per_page=100", token
        )
        (cache_dir / "threads" / f"{iid}.json").write_text(
            json.dumps({"mr": mr, "notes": notes}, indent=2), encoding="utf-8"
        )
        human = [n for n in notes if not n.get("system")]
        kept.append({"iid": iid, "title": mr.get("title", ""), "comments": len(human)})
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
    """Load cached thread JSONs, sorted by MR iid for determinism."""
    threads_dir = Path(cache_dir) / "threads"
    files = sorted(threads_dir.glob("*.json"), key=lambda p: int(p.stem))
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def thread_to_document(thread: Dict[str, Any], workspace: str, repo: str) -> DocumentContract:
    mr = thread["mr"]
    iid = mr["iid"]
    path = f"threads/{iid}"
    desc = mr.get("description") or ""
    full_text = "\n\n".join(
        [f"# {mr.get('title', '')}", desc]
        + [(n.get("body") or "") for n in thread["notes"] if not n.get("system")]
    )
    return DocumentContract(
        id=doc_id(workspace, HOST, repo, path),
        workspace=workspace,
        repository=repo,
        path=path,
        language=LANGUAGE,
        mime_type="text/markdown",
        parser="gitlab_threads",
        encoding="utf-8",
        checksum=checksum(full_text),
        size=len(full_text.encode("utf-8")),
        modified_at=mr.get("updated_at") or mr.get("created_at") or "",
        text=full_text,
        metadata={
            "kind": "mr",
            "number": iid,
            "title": mr.get("title", ""),
            "url": mr.get("web_url", ""),
            "state": mr.get("state", ""),
        },
    )


def thread_to_chunks(thread: Dict[str, Any], workspace: str, repo: str) -> List[ChunkContract]:
    """One chunk per authored turn (MR description, then each human note).

    System notes (automated 'changed milestone' etc.) and empty notes are dropped.
    Each chunk carries author + real permalink URL — the seed of a clickable claim.
    """
    mr = thread["mr"]
    iid = mr["iid"]
    path = f"threads/{iid}"
    d_id = doc_id(workspace, HOST, repo, path)
    web_url = mr.get("web_url", "")
    title = mr.get("title", "")

    turns: List[Tuple[str, str, str, str, str]] = []
    # (kind, author, url, created_at, body)
    desc = mr.get("description") or ""
    if desc.strip():
        turns.append((
            "mr",
            (mr.get("author") or {}).get("username", ""),
            web_url,
            mr.get("created_at", ""),
            desc,
        ))
    for n in thread["notes"]:
        if n.get("system"):
            continue
        nbody = n.get("body") or ""
        if not nbody.strip():
            continue
        note_url = f"{web_url}#note_{n['id']}" if web_url else ""
        turns.append((
            "note",
            (n.get("author") or {}).get("username", ""),
            note_url,
            n.get("created_at", ""),
            nbody,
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
                "thread_number": iid,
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
