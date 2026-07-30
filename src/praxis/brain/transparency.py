"""Certification transparency log (ADR-0023, S-X3).

Certification is the governance act: a named human promotes a draft to
`certified/`. Until now the only record of that act was a file appearing in a
directory — so an approval could be quietly undone, or a history back-dated,
and the result looked identical to one where it never happened.

This module is the record: an append-only JSONL log where each entry carries the
hash of the one before it (certificate-transparency shape, applied to governance
events). Deleting, reordering, or editing any historical entry breaks every hash
from that point forward.

Three event types: `certify`, `revoke`, and — under ADR-0024 quorum — `approve`,
one entry per approver of a not-yet-sealed draft. The counting rules over those
`approve` entries live in `brain/quorum.py`; this module stays a dumb chain.

Honest scope: the chain proves *self-consistency*, not authorship. Whoever can
write the file can rewrite it from entry 0 and the result verifies — what this
defeats is a selective history edit, not a wholesale forge. Signing the head with
an ADR-0018 hardware key is the upgrade path. `praxis build` folds the log into
the sealed artifact, which does raise the bar for a *served* brain: a rewritten
log changes `brain_hash`.

Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

LOG_FILE = "transparency.log"
EVENTS = ("certify", "revoke", "approve")

# Everything an entry commits to. `hash` is excluded — it is the commitment.
_SIGNED_FIELDS = ("seq", "event", "skill", "contentHash", "certifier", "at", "prev")


def log_path(store: Path) -> Path:
    return Path(store) / LOG_FILE


def entry_hash(entry: Dict) -> str:
    payload = json.dumps(
        {k: entry.get(k) for k in _SIGNED_FIELDS}, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_log(store: Path) -> List[Dict]:
    path = log_path(store)
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def append_event(
    store: Path,
    *,
    event: str,
    skill: str,
    content: bytes,
    certifier: Optional[str] = None,
) -> Dict:
    """Append one governance event and return it.

    `certifier` is the ADR-0009 identity and is never invented: the caller passes
    it, or `PRAXIS_IDENTITY` supplies it, or it stays null.
    """
    if event not in EVENTS:
        raise ValueError(f"unknown governance event: {event!r}")
    entries = read_log(store)
    entry = {
        "seq": len(entries),
        "event": event,
        "skill": skill,
        "contentHash": hashlib.sha256(content).hexdigest(),
        "certifier": certifier or os.environ.get("PRAXIS_IDENTITY") or None,
        "at": datetime.now(timezone.utc).isoformat(),
        "prev": entries[-1]["hash"] if entries else "",
    }
    entry["hash"] = entry_hash(entry)
    path = log_path(store)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, sort_keys=True, separators=(",", ":")) + "\n")
    return entry


def verify_log(entries: List[Dict]) -> List[str]:
    """Problems found in the chain — empty means it verifies.

    Note what this cannot see: a chain whose *tail* was cut off is internally
    consistent. Catching that needs a pinned head (the sealed artifact's
    `brain_hash`), not the chain itself.
    """
    problems: List[str] = []
    prev = ""
    for i, entry in enumerate(entries):
        if entry.get("seq") != i:
            problems.append(f"entry {i}: seq is {entry.get('seq')!r}, expected {i}")
        if entry.get("prev") != prev:
            problems.append(f"entry {i}: prev does not match the previous entry's hash")
        if entry.get("hash") != entry_hash(entry):
            problems.append(f"entry {i}: content does not match its own hash")
        prev = entry.get("hash")
    return problems


def sealed_bytes(store: Path) -> Optional[bytes]:
    """The log's bytes for folding into the artifact, or None if there is no log.

    Fail-closed: a broken chain raises rather than getting sealed as if it were
    a history — sealing a tampered log would launder it behind `brain_hash`.
    """
    read_verified(store)
    path = log_path(store)
    return path.read_bytes() if path.exists() else None


def read_verified(store: Path) -> List[Dict]:
    """The log, or raise on a broken chain. Fail-closed reader for callers that
    must not act on a tampered history."""
    entries = read_log(store)
    problems = verify_log(entries)
    if problems:
        raise ValueError(
            f"certification transparency log at {log_path(store)} is broken: "
            + "; ".join(problems)
        )
    return entries
