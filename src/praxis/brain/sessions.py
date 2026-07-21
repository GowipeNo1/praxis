"""sessions.py — session.* tools for the CLI artifact brain MCP server.

Sessions are lightweight in-memory/file-backed conversation contexts that let
Atlas (and any other consumer) maintain chat state across calls.  No SQLite
dependency — sessions are serialised as JSON files inside the brain_dir under
`.sessions/`.  This keeps them local, deterministic, and trivially inspectable.

Session lifecycle: create → add_message* → context / trace → (expires or
deleted).  The cloud Postgres sessions table is for auth sessions (JWT); these
are *conversation* sessions for MCP clients — a different concept.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from praxis.brain.artifact import LoadedBrain

SESSION_EXPIRY_SECONDS = 86_400 * 7  # 7 days


# ---------------------------------------------------------------------------
# Low-level file helpers
# ---------------------------------------------------------------------------


def _sessions_dir(brain: LoadedBrain) -> Path:
    d = brain.brain_dir / ".sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _session_path(brain: LoadedBrain, session_id: str) -> Path:
    return _sessions_dir(brain) / f"{session_id}.json"


def _load_session(brain: LoadedBrain, session_id: str) -> Optional[Dict]:
    p = _session_path(brain, session_id)
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        # Expire stale sessions
        if time.time() - data.get("created_at", 0) > SESSION_EXPIRY_SECONDS:
            p.unlink(missing_ok=True)
            return None
        return data
    except Exception:
        return None


def _save_session(brain: LoadedBrain, session: Dict) -> None:
    p = _session_path(brain, session["id"])
    p.write_text(json.dumps(session, indent=2), encoding="utf-8")


def _list_sessions(brain: LoadedBrain) -> List[Dict]:
    sessions = []
    for path in sorted(_sessions_dir(brain).glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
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
        except Exception:
            continue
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
        "workspace_id": str(brain.brain_dir),
        "messages": [],
        "context_tags": args.get("context_tags", []),
        "created_at": now,
        "updated_at": now,
    }
    _save_session(brain, session)
    return {"session_id": session_id, "title": title, "created_at": now}


def session_list(brain: LoadedBrain, _args: Dict) -> Dict:
    """List all active sessions for this workspace."""
    return {"sessions": _list_sessions(brain), "total": len(_list_sessions(brain))}


def session_get(brain: LoadedBrain, args: Dict) -> Dict:
    """Get metadata for a specific session (without full message history)."""
    session_id = args.get("session_id", "")
    session = _load_session(brain, session_id)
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
    session = _load_session(brain, session_id)
    if not session:
        return {"error": f"Session '{session_id}' not found or expired."}
    msgs = session.get("messages", [])[-limit:]
    return {"session_id": session_id, "messages": msgs, "total": len(session.get("messages", []))}


def session_add_message(brain: LoadedBrain, args: Dict) -> Dict:
    """Append a message to a session's history."""
    session_id = args.get("session_id", "")
    role = args.get("role", "user")  # "user" | "assistant" | "system"
    content = args.get("content", "")

    session = _load_session(brain, session_id)
    if not session:
        return {"error": f"Session '{session_id}' not found or expired."}

    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "timestamp": time.time(),
    }
    session.setdefault("messages", []).append(message)
    session["updated_at"] = time.time()
    _save_session(brain, session)
    return {"message_id": message["id"], "session_id": session_id, "role": role}


def session_context(brain: LoadedBrain, args: Dict) -> Dict:
    """Return ranked context (claims, ADRs, skills) relevant to the current task/question."""
    session_id = args.get("session_id", "")
    task = args.get("task", "")
    limit = int(args.get("limit", 5))

    session = _load_session(brain, session_id) or {}
    terms = [t for t in task.lower().split() if len(t) > 2]

    # Score claims by term overlap with the task description
    scored = []
    for c in brain.claims:
        text = f"{c.subject} {c.predicate} {c.object} {c.metadata.get('human_readable', '')}".lower()
        score = sum(text.count(t) for t in terms) * c.confidence if terms else c.confidence
        if score > 0:
            scored.append(
                (
                    score,
                    {
                        "type": "claim",
                        "statement": c.metadata.get("human_readable", f"{c.subject} {c.predicate} {c.object}"),
                        "confidence": c.confidence,
                        "source": c.metadata.get("source", ""),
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
