"""Git-diff-scoped incremental compilation (S-G3).

`praxis build` re-extracted every chunk on every run, including a run where
nothing had changed. This module answers one question — *which repo-relative
paths can a prior compilation's rows be reused for?* — from `git` itself:

    reusable = cached_paths ∩ tracked_paths − changed_since(cached_commit)

Stdlib only (`subprocess`, `json`, `hashlib`): parsing `git`'s own porcelain-
stable plumbing output, no libgit2 / GitPython (reuse ladder rung 3).

**The bias is toward doing the work.** Every uncertainty — not a git worktree,
an unreachable cached commit, a corrupt cache, a `git` that fails or hangs —
resolves to "reuse nothing", because a wrongly-reused row ships a stale claim
under a seal that says it is current, and that is far worse than a slow build.
Two consequences of that rule are load-bearing rather than incidental:

  * a path git does not **track** is never reusable. `git diff` is silent about
    untracked and ignored files, so "absent from the diff" cannot be read as
    "unchanged" for them — and the default `praxis build` corpus
    (`data/cache/…`) is exactly such an ignored path.
  * the diff runs against the **working tree** (`git diff <commit>`, no second
    revision), so a commit made since the cache and an uncommitted edit are
    both seen. A cache written over a dirty tree simply re-does those files
    every run — slower, never wrong.

The cache stores per-path extraction *output* (entity + claim rows), which is
sound only because extraction is per-chunk pure: `compile_chunk` sees one chunk
and no cross-file state, so one file's rows can be recomputed without touching
another's.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

from praxis.paths import get_incremental_dir

CACHE_VERSION = 1
# A git call that does not answer promptly is treated as "cannot scope" rather
# than waited on — an unbounded git subprocess inside `build` is precisely the
# hang that `.git/hooks/pre-push` cost two sessions to diagnose.
GIT_TIMEOUT_S = 30

Rows = Dict[str, Dict[str, List[dict]]]  # {relpath: {"entities": [...], "claims": [...]}}


def _git(root: Path, *args: str) -> Optional[str]:
    """`git <args>` stdout in `root`, or None if git could not answer."""
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT_S,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _nul_paths(out: Optional[str]) -> Optional[Set[str]]:
    return None if out is None else {p for p in out.split("\0") if p}


def head_commit(root: Path) -> Optional[str]:
    """HEAD's sha, or None when `root` is not a git worktree (or has no commit)."""
    out = _git(root, "rev-parse", "HEAD")
    return out.strip() if out else None


def tracked_paths(root: Path) -> Optional[Set[str]]:
    """Every path git tracks, repo-relative and forward-slashed — matching
    `ChunkContract.path`. Untracked and ignored files are deliberately absent."""
    return _nul_paths(_git(root, "ls-files", "-z"))


def changed_since(root: Path, commit: str) -> Optional[Set[str]]:
    """Paths differing between `commit` and the working tree, or None if
    `commit` is unreachable (rebased away, shallow clone, wrong repo).

    `--no-renames` on purpose: a detected rename reports only the new path, and
    the old one would then read as unchanged.
    """
    return _nul_paths(_git(root, "diff", "--name-only", "--no-renames", "-z", commit, "--"))


def cache_key(source: str, path: Path, label: str) -> str:
    """Identity of one compilation. All three parts matter: two connectors mine
    the same checkout differently, and the label becomes the claims' repository
    field, so it reaches their ids."""
    raw = "\0".join((source, Path(path).resolve().as_posix(), label))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Reuse:
    """What a prior compilation lets this one skip, and where to record this one.

    `key is None` means this source is not cachable at all (no git worktree), so
    nothing is reused and nothing is written.
    """

    paths: Set[str] = field(default_factory=set)
    rows: Rows = field(default_factory=dict)
    commit: Optional[str] = None
    key: Optional[str] = None


def _cache_path(key: str) -> Path:
    return get_incremental_dir() / f"{key}.json"


def _load(key: str) -> Optional[dict]:
    try:
        payload = json.loads(_cache_path(key).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict) or payload.get("version") != CACHE_VERSION:
        return None
    return payload


def plan(source: str, path: Path, label: str) -> Reuse:
    """Decide which paths a prior compilation covers for this (source, repo, label)."""
    root = Path(path)
    commit = head_commit(root)
    if commit is None:
        return Reuse()  # not a git worktree — full compile, and nothing to cache

    key = cache_key(source, root, label)
    cached = _load(key)
    cached_commit = (cached or {}).get("commit")
    if not isinstance(cached_commit, str):
        return Reuse(commit=commit, key=key)

    tracked = tracked_paths(root)
    changed = changed_since(root, cached_commit)
    if tracked is None or changed is None:
        return Reuse(commit=commit, key=key)

    rows = cached.get("files")
    if not isinstance(rows, dict):
        return Reuse(commit=commit, key=key)

    reusable = (set(rows) & tracked) - changed
    return Reuse(
        paths=reusable,
        rows={p: rows[p] for p in reusable},
        commit=commit,
        key=key,
    )


def save(reuse: Reuse, rows: Rows) -> None:
    """Record this compilation's per-path rows against HEAD. Best-effort: a
    cache that cannot be written costs the next build time, never correctness."""
    if reuse.key is None or reuse.commit is None:
        return
    payload = {
        "version": CACHE_VERSION,
        "commit": reuse.commit,
        "files": rows,
    }
    target = _cache_path(reuse.key)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(payload, sort_keys=True, separators=(",", ":")), encoding="utf-8"
        )
    except OSError:
        return
