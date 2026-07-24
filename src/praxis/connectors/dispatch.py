"""Multi-forge thread dispatcher (S11) — route MR/PR ingest by the repo's host.

`parse_repo` turns a URL or bare slug into `(host, slug)`; `fetch_threads` and
`ingest` route to the per-forge connector. GitHub stays the default so every
existing ruff/flask/express cache (no `host` in its index.json) keeps working
unchanged. Adding a forge is a one-line entry in the two tables below (Bitbucket
lands in S12).
"""
from __future__ import annotations

import json
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from praxis.connectors import bitbucket_threads, github_threads, gitlab_threads
from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract

DEFAULT_HOST = "github"
# netloc substring -> host. Order-independent; first hit wins.
_HOST_BY_NETLOC = {"gitlab": "gitlab", "bitbucket": "bitbucket", "github": "github"}


def parse_repo(url_or_slug: str, host: Optional[str] = None) -> Tuple[str, str]:
    """`(host, slug)` from a forge URL or a bare `owner/repo`.

    Full URLs for the three public forges are auto-detected from the domain; a
    bare slug defaults to GitHub. `host=` overrides detection — the only way to
    reach a self-hosted GitLab on a private domain.
    """
    s = url_or_slug.strip()
    first = s.split("/", 1)[0]
    if "://" not in s and "." not in first:
        # bare slug like owner/repo (first segment is not a domain)
        return (host or DEFAULT_HOST), s.strip("/")

    parsed = urllib.parse.urlparse(s if "://" in s else "https://" + s)
    netloc = parsed.netloc.lower()
    path = parsed.path.strip("/")

    detected = host
    if detected is None:
        detected = DEFAULT_HOST
        for needle, h in _HOST_BY_NETLOC.items():
            if needle in netloc:
                detected = h
                break

    if detected == "gitlab":
        # gitlab paths use /-/ separators and may nest groups: keep everything
        # before the first /-/ segment as the (possibly nested) project slug.
        slug = path.split("/-/")[0].strip("/")
    else:
        parts = path.split("/")
        slug = "/".join(parts[:2])
    return detected, slug


def _host_of(cache_dir: Path) -> str:
    """The forge a cache was fetched from — `index.json["host"]`, default github
    (legacy caches predate the field)."""
    index = Path(cache_dir) / "index.json"
    if not index.exists():
        return DEFAULT_HOST
    try:
        return json.loads(index.read_text(encoding="utf-8")).get("host", DEFAULT_HOST)
    except (ValueError, OSError):
        return DEFAULT_HOST


def fetch_threads(
    url_or_slug: str,
    cache_dir: Path,
    *,
    host: Optional[str] = None,
    api_base: Optional[str] = None,
    **kw: Any,
) -> Path:
    """Route a network fetch to the right forge connector, then tag the cache with
    its host so `ingest` can route offline later."""
    host, slug = parse_repo(url_or_slug, host)
    if host == "gitlab":
        gitlab_threads.fetch_threads(slug, cache_dir, api_base=api_base, **kw)
    elif host == "bitbucket":
        bitbucket_threads.fetch_threads(slug, cache_dir, api_base=api_base, **kw)
    elif host == "github":
        github_threads.fetch_threads(slug, cache_dir, **kw)
    else:
        raise ValueError(f"Unsupported forge host: {host!r}")
    _tag_host(cache_dir, host)
    return Path(cache_dir)


def _tag_host(cache_dir: Path, host: str) -> None:
    """Ensure index.json records the host (github writes none of its own)."""
    index = Path(cache_dir) / "index.json"
    data: Dict[str, Any] = {}
    if index.exists():
        try:
            data = json.loads(index.read_text(encoding="utf-8"))
        except ValueError:
            data = {}
    if data.get("host") != host:
        data["host"] = host
        index.write_text(json.dumps(data, indent=2), encoding="utf-8")


def ingest(
    cache_dir: Path, workspace: str, repo: str
) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Cached JSON -> (documents, chunks), routed by the cache's recorded host."""
    host = _host_of(cache_dir)
    if host == "gitlab":
        return gitlab_threads.ingest(cache_dir, workspace, repo)
    if host == "bitbucket":
        return bitbucket_threads.ingest(cache_dir, workspace, repo)
    return github_threads.ingest(cache_dir, workspace, repo)
