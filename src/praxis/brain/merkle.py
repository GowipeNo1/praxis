"""Merkle seal over the artifact's files (S-X1).

Augments — never replaces — the ADR-0003 single-hash seal. `brainHash` proves
the *whole* artifact is intact and needs the whole artifact to check it. The
Merkle root proves ONE file belongs to that artifact from a log-size proof, so
a fileless consumer (S-F `connect --remote`) can verify a served skill holding
nothing but the root.

Tree shape follows RFC 6962: leaves and internal nodes are domain-separated by
a prefix byte, and an odd node is *promoted* rather than duplicated (duplicating
lets two different file sets share a root — CVE-2012-2459). The file's path is
bound into its leaf, so real bytes with a real proof cannot be replayed under a
different, more privileged skill name.

Stdlib `hashlib` only.
"""
from __future__ import annotations

import hashlib
from typing import Dict, List, Optional

LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"


def leaf_hash(path: str, content: bytes) -> str:
    h = hashlib.sha256(LEAF_PREFIX)
    h.update(path.encode("utf-8"))
    h.update(b"\x00")
    h.update(content)
    return h.hexdigest()


def _node_hash(left: str, right: str) -> str:
    h = hashlib.sha256(NODE_PREFIX)
    h.update(bytes.fromhex(left))
    h.update(bytes.fromhex(right))
    return h.hexdigest()


def _levels(leaves: List[str]) -> List[List[str]]:
    """Bottom-up levels; level 0 is the leaves, the last level is the root."""
    levels = [leaves]
    while len(levels[-1]) > 1:
        cur = levels[-1]
        nxt = [_node_hash(cur[i], cur[i + 1]) for i in range(0, len(cur) - 1, 2)]
        if len(cur) % 2:
            nxt.append(cur[-1])  # promoted, not duplicated
        levels.append(nxt)
    return levels


def _leaves(files: Dict[str, bytes]) -> List[str]:
    return [leaf_hash(p, files[p]) for p in sorted(files)]


def merkle_root(files: Dict[str, bytes]) -> str:
    """Root over {relpath: bytes}, ordered by path so it is build-independent."""
    leaves = _leaves(files)
    if not leaves:
        return hashlib.sha256(b"").hexdigest()
    return _levels(leaves)[-1][0]


def inclusion_proof(files: Dict[str, bytes], path: str) -> List[Dict[str, str]]:
    """Sibling hashes from `path`'s leaf up to the root, each tagged with the
    side it sits on. Raises KeyError if `path` is not in `files`."""
    order = sorted(files)
    idx = order.index(path) if path in files else None
    if idx is None:
        raise KeyError(path)
    proof: List[Dict[str, str]] = []
    for level in _levels(_leaves(files))[:-1]:
        sibling = idx ^ 1
        if sibling < len(level):  # otherwise this node was promoted — no sibling
            proof.append({"side": "left" if sibling < idx else "right", "hash": level[sibling]})
        idx //= 2
    return proof


def verify_inclusion(
    path: str, content: bytes, proof: List[Dict[str, str]], root: Optional[str]
) -> bool:
    """True iff `content` at `path` is in the tree rooted at `root`. Never
    raises on a malformed proof — a forgery is a False, not a traceback."""
    if not root:
        return False
    try:
        current = leaf_hash(path, content)
        for step in proof:
            sibling = step["hash"]
            if step["side"] == "left":
                current = _node_hash(sibling, current)
            elif step["side"] == "right":
                current = _node_hash(current, sibling)
            else:
                return False
    except (KeyError, TypeError, ValueError):
        return False
    return current == root
