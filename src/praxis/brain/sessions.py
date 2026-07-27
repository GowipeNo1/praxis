"""sessions.py — session.* tools for the artifact brain MCP server.

Sessions are file-backed conversation contexts that let an MCP client maintain
chat state across calls.  No SQLite dependency — each session is one JSON file.

**Sessions live outside `brain_dir` (ADR-0014).** A sealed artifact is immutable
by definition, so mutable conversation state never belonged inside the hashed
set: writing there made the first `session.create` break the next verifying load,
and `write_artifact`'s stale-file GC deleted every session on rebuild.

Session lifecycle: create → add_message* → context → (expires).  The cloud
sessions table is for auth sessions (JWT); these are *conversation* sessions for
MCP clients — a different concept.
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from praxis.brain.artifact import LoadedBrain

SESSION_EXPIRY_SECONDS = 86_400 * 7  # 7 days

LOCAL_ACTOR = "local"

# Serializes read-modify-write across the threaded gateway's request threads,
# mirroring cloud/store.py:AuthStore rather than hand-rolling a second pattern.
_lock = threading.Lock()


# ---------------------------------------------------------------------------
# Low-level file helpers
# ---------------------------------------------------------------------------


def _actor(args: Dict) -> str:
    """Who is calling. The gateway passes the authenticated session subject; a
    local `praxis mcp` has a single user and passes nothing."""
    return str(args.get("actor") or LOCAL_ACTOR)


def _sessions_dir(brain: LoadedBrain) -> Path:
    # Sibling of the artifact, never inside it — the brain dir holds only what
    # the ADR-0003 hash covers (ADR-0014 §1).
    d = brain.brain_dir.parent / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _session_path(brain: LoadedBrain, session_id: str) -> Path:
    # session_id is caller-supplied; keep it to one path component so a crafted
    # id cannot escape the sessions directory.
    return _sessions_dir(brain) / f"{Path(str(session_id)).name}.json"


def _read(brain: LoadedBrain, session_id: str) -> Optional[Dict]:
    p = _session_path(brain, session_id)
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    if time.time() - data.get("created_at", 0) > SESSION_EXPIRY_SECONDS:
        p.unlink(missing_ok=True)
        return None
    return data


def _load_session(brain: LoadedBrain, session_id: str, actor: str) -> Optional[Dict]:
    """Read a session the actor owns. A session belonging to someone else is
    indistinguishable from one that does not exist — on the gateway all members
    share one unpack dir, so ownership is the only thing separating them."""
    data = _read(brain, session_id)
    if data is None or data.get("actor", LOCAL_ACTOR) != actor:
        return None
    return data


def _save_session(brain: LoadedBrain, session: Dict) -> None:
    """Atomic write: temp sibling then `os.replace` (atomic on POSIX and
    Windows), so a concurrent reader never sees a torn file. Callers hold
    `_lock` across the surrounding read-modify-write."""
    p = _session_path(brain, session["id"])
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(session, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def _list_sessions(brain: LoadedBrain, actor: str) -> List[Dict]:
    sessions = []
    for path in sorted(_sessions_dir(brain).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("actor", LOCAL_ACTOR) != actor:
            continue
        if time.time() - data.get("created_at", 0) <= SESSION_EXPIRY_SECONDS:
            sessions.append(
                {
                    "id": data["id"],
                    "title": data.get("title", "Untitled"),
                    "message_count": len(data.get("messages", [])),
                    "created_at": data.get("created_at"),
                    "updated_at": data.get("updated_at"),
                }
            )
    return sessions


# ---------------------------------------------------------------------------
# Tool handlers
# ---------------------------------------------------------------------------


def session_create(brain: LoadedBrain, args: Dict) -> Dict:
    """Create a new conversation session for this workspace."""
    session_id = str(uuid.uuid4())
    title = args.get("title", "New Session")
    now = time.time()
    session = {
        "id": session_id,
        "title": title,
        "actor": _actor(args),
        "workspace_id": str(brain.brain_dir),
        "messages": [],
        "context_tags": args.get("context_tags", []),
        "created_at": now,
        "updated_at": now,
    }
    with _lock:
        _save_session(brain, session)
    return {"session_id": session_id, "title": title, "created_at": now}


def session_list(brain: LoadedBrain, args: Dict) -> Dict:
    """List the calling actor's active sessions for this workspace."""
    sessions = _list_sessions(brain, _actor(args))
    return {"sessions": sessions, "total": len(sessions)}


def session_get(brain: LoadedBrain, args: Dict) -> Dict:
    """Get metadata for a specific session (without full message history)."""
    session_id = args.get("session_id", "")
    session = _load_session(brain, session_id, _actor(args))
    if not session:
        return {"error": f"Session '{session_id}' not found or expired."}
    return {
        "id": session["id"],
        "title": session.get("title"),
        "message_count": len(session.get("messages", [])),
        "created_at": session.get("created_at"),
        "updated_at": session.get("updated_at"),
        "context_tags": session.get("context_tags", []),
    }


def session_messages(brain: LoadedBrain, args: Dict) -> Dict:
    """Return the full message history for a session."""
    session_id = args.get("session_id", "")
    limit = int(args.get("limit", 50))
    session = _load_session(brain, session_id, _actor(args))
    if not session:
        return {"error": f"Session '{session_id}' not found or expired."}
    msgs = session.get("messages", [])[-limit:]
    return {"session_id": session_id, "messages": msgs, "total": len(session.get("messages", []))}


def session_add_message(brain: LoadedBrain, args: Dict) -> Dict:
    """Append a message to a session's history."""
    session_id = args.get("session_id", "")
    role = args.get("role", "user")  # "user" | "assistant" | "system"
    content = args.get("content", "")
    actor = _actor(args)

    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "timestamp": time.time(),
    }
    # The whole read-modify-write is under the lock: two concurrent appends that
    # each read before the other wrote would otherwise keep only the last one.
    with _lock:
        session = _load_session(brain, session_id, actor)
        if not session:
            return {"error": f"Session '{session_id}' not found or expired."}
        session.setdefault("messages", []).append(message)
        session["updated_at"] = time.time()
        _save_session(brain, session)
    return {"message_id": message["id"], "session_id": session_id, "role": role}


def session_context(brain: LoadedBrain, args: Dict) -> Dict:
    """Return ranked context (claims, ADRs, skills) relevant to the current task/question."""
    from praxis.brain.mcp_server import BrainMCPServer

    session_id = args.get("session_id", "")
    task = args.get("task", "")
    limit = int(args.get("limit", 5))

    session = _load_session(brain, session_id, _actor(args)) or {}

    # Same ranking rule as `search` — a second surface over the same brain must
    # not manufacture a match `search` would refuse (ADR-0010 §5).
    texts = [
        (c, f"{c.subject} {c.predicate} {c.object} {c.metadata.get('human_readable', '')}".lower())
        for c in brain.claims
    ]
    terms = BrainMCPServer.discriminating_terms(BrainMCPServer.query_terms(task), texts)

    scored = []
    for c, text in texts:
        score = sum(text.count(t) for t in terms) * c.confidence if terms else 0.0
        if score > 0:
            scored.append(
                (
                    score,
                    {
                        "type": "claim",
                        "statement": c.metadata.get("human_readable", f"{c.subject} {c.predicate} {c.object}"),
                        "confidence": c.confidence,
                        "source": c.metadata.get("source", ""),
                        "evidence_url": c.metadata.get("evidence_url", ""),
                    },
                )
            )
    scored.sort(key=lambda x: -x[0])
    top_claims = [item for _, item in scored[:limit]]

    # Recent session messages as context
    recent_msgs = (session.get("messages") or [])[-3:]

    return {
        "session_id": session_id or None,
        "task": task,
        "relevant_claims": top_claims,
        "recent_messages": recent_msgs,
        "skills_dir_exists": (brain.brain_dir / "skills").exists(),
    }
