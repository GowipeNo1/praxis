"""Shared, host-agnostic helpers for the multi-forge thread connectors (S11).

Deterministic id + checksum + line-count primitives, factored out so the GitLab
(and later Bitbucket) connectors compute them identically. github_threads.py is
left untouched (working + tested) and keeps its own copies; only the new
host-namespaced connectors import from here.

The ids fold the forge `host` into the uuid5 name so the same `owner/repo` slug
on two different forges never collides.
"""
from __future__ import annotations

import hashlib
import uuid

_NS = uuid.NAMESPACE_URL


def doc_id(workspace: str, host: str, repo: str, path: str) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{host}/{repo}/{path}"))


def chunk_id(workspace: str, host: str, repo: str, path: str, index: int) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/{host}/{repo}/{path}/{index}"))


def checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def end_line(text: str) -> int:
    return max(1, text.count("\n") + 1)
