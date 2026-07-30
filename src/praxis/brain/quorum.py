"""Quorum certification — m-of-n approval (ADR-0024, S-X5).

ADR-0009 makes certification attributable: one named human approves and the name
is sealed into the artifact. For a rule whose failure is expensive, one signature
is a thinner control than the blast radius deserves. A draft may therefore
declare its own threshold in frontmatter:

    quorum: 2
    certifiers: alice, bob, carol

and then it does not seal until two of those three have approved.

No new state: an approval is an ADR-0023 transparency-log event, and the count is
a projection over the log. Each `approve` entry carries the draft's contentHash,
so an edit between approvals resets the count rather than letting the second
approver ratify text the first never saw.

Honest ceiling (ADR-0024): this raises the number of *identities* required, not
the strength of any one of them — one operator holding the store can approve as
each name in turn. It becomes a real m-of-n control only when each approval
carries an ADR-0018 hardware assertion from a distinct registered key.

Stdlib only.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from praxis.brain.transparency import read_verified

APPROVAL_PREFIX = "  - "
_QUORUM_RE = re.compile(r"^quorum:\s*(\d+)\s*$", re.MULTILINE)
_CERTIFIERS_RE = re.compile(r"^certifiers:\s*(.+)$", re.MULTILINE)
_APPROVALS_RE = re.compile(r"^approvals:\s*$", re.MULTILINE)


def split_frontmatter(md: str) -> Tuple[int, int]:
    """`(open, close)` line indices of the frontmatter block, or `(-1, -1)`."""
    lines = md.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return -1, -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return 0, i
    return -1, -1


def _frontmatter(md: str) -> str:
    open_i, close_i = split_frontmatter(md)
    if close_i < 0:
        return ""
    return "".join(md.splitlines(keepends=True)[open_i + 1 : close_i])


def required(md: str) -> int:
    """The declared threshold, or 1 — the ADR-0009 single-certifier default."""
    match = _QUORUM_RE.search(_frontmatter(md))
    return max(1, int(match.group(1))) if match else 1


def named_certifiers(md: str) -> Optional[List[str]]:
    """The declared certifier set, or None when the draft names no set."""
    match = _CERTIFIERS_RE.search(_frontmatter(md))
    if not match:
        return None
    return [name.strip() for name in match.group(1).split(",") if name.strip()]


def approvals_in(md: str) -> List[str]:
    """The approvers stamped into a certified skill, in approval order."""
    body = _frontmatter(md)
    if not _APPROVALS_RE.search(body):
        return []
    out: List[str] = []
    for line in body.splitlines():
        if line.startswith(APPROVAL_PREFIX):
            out.append(line[len(APPROVAL_PREFIX):].split(" @ ")[0].strip())
        elif out:
            break  # the block ended
    return out


def content_hash(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def standing_approvals(store: Path, skill: str, digest: str) -> List[Dict]:
    """The `approve` events that still count for `skill` at content `digest`.

    Counting rules, in one place: only approvals of these exact bytes, only since
    the skill's last certify/revoke, and only one per certifier (the first).
    Reads the log fail-closed — a tampered chain must not be counted from.
    """
    entries = [e for e in read_verified(store) if e.get("skill") == skill]
    for i in range(len(entries) - 1, -1, -1):
        if entries[i].get("event") in ("certify", "revoke"):
            entries = entries[i + 1:]
            break
    seen, out = set(), []
    for e in entries:
        who = e.get("certifier")
        if e.get("event") != "approve" or e.get("contentHash") != digest or who in seen:
            continue
        seen.add(who)
        out.append(e)
    return out


def status(skill: str, store: Path) -> Tuple[int, int, List[Dict]]:
    """`(have, need, approvals)` for a pending draft — what `skills list` shows."""
    from praxis.commands.skills import draft_path  # local: avoids a CLI import cycle

    path = draft_path(skill, store)
    if not path.exists():
        return 0, 0, []
    md = path.read_text(encoding="utf-8")
    standing = standing_approvals(store, path.name, content_hash(path.read_bytes()))
    return len(standing), required(md), standing


def stamp_approvals(md: str, approvals: List[Dict]) -> str:
    """Write the approvals into the frontmatter, so the ADR-0003 seal covers them.

    Sits alongside ADR-0009's `approved_by` and ADR-0018's `hw_*` stamp: the
    accountability travels with the file into the brain's `skills/` namespace
    rather than in a sidecar that could be dropped.
    """
    open_i, close_i = split_frontmatter(md)
    if close_i < 0:
        raise ValueError("no frontmatter to stamp — a certified skill always has one")
    block = "approvals:\n" + "".join(
        f"{APPROVAL_PREFIX}{a.get('certifier')} @ {a.get('at')}\n" for a in approvals
    )
    block += f"certified_at: {datetime.now(timezone.utc).isoformat()}\n"
    lines = md.splitlines(keepends=True)
    return "".join(lines[:close_i]) + block + "".join(lines[close_i:])
