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


def _load_multiplayer(brain: LoadedBrain, session_id: str, actor: str) -> Optional[Dict]:
    """Read the multiplayer record for a session the actor takes part in.

    Same rule as `_load_session`: someone else's session is invisible, not
    merely forbidden. Without this the ADR-0029 multiplayer branch handed every
    session to every caller, which on the shared gateway (one unpack dir for all
    members) is a cross-member leak."""
    from praxis.brain.multiplayer import multiplayer_get

    mp = multiplayer_get(brain, {"session_id": session_id})
    if mp.get("error"):
        return None
    if actor == mp.get("created_by"):
        return mp
    if any(p.get("actor") == actor for p in mp.get("participants", [])):
        return mp
    return None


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
# Tool handlers — Multiplayer-by-Default (ADR-0029)
# ---------------------------------------------------------------------------


def session_create(brain: LoadedBrain, args: Dict) -> Dict:
    """Create a new session for this workspace. Defaults to Multiplayer Agent Session (ADR-0029)."""
    from praxis.brain.multiplayer import multiplayer_create
    args_copy = dict(args)
    args_copy.setdefault("creator", _actor(args))
    mp_res = multiplayer_create(brain, args_copy)

    # Maintain single-player file compatibility alongside multiplayer store
    session_id = mp_res["session_id"]
    title = mp_res["title"]
    now = mp_res["created_at"]
    session = {
        "id": session_id,
        "title": title,
        "actor": _actor(args),
        "workspace_id": str(brain.brain_dir),
        "messages": [],
        "context_tags": args.get("context_tags", []),
        "multiplayer": True,
        "created_at": now,
        "updated_at": now,
    }
    with _lock:
        _save_session(brain, session)
    return {
        "session_id": session_id,
        "title": title,
        "multiplayer": True,
        "active_driver": mp_res["active_driver"],
        "created_at": now,
    }


def session_list(brain: LoadedBrain, args: Dict) -> Dict:
    """List the calling actor's active sessions for this workspace."""
    sessions = _list_sessions(brain, _actor(args))
    return {"sessions": sessions, "total": len(sessions)}


def session_get(brain: LoadedBrain, args: Dict) -> Dict:
    """Get metadata and presence details for a specific session."""
    session_id = args.get("session_id", "")
    actor = _actor(args)
    mp_data = _load_multiplayer(brain, session_id, actor)
    if mp_data:
        return mp_data

    session = _load_session(brain, session_id, actor)
    if not session:
        return {"error": f"Session '{session_id}' not found or expired."}
    return {
        "id": session["id"],
        "title": session.get("title"),
        "message_count": len(session.get("messages", [])),
        "multiplayer": session.get("multiplayer", True),
        "created_at": session.get("created_at"),
        "updated_at": session.get("updated_at"),
        "context_tags": session.get("context_tags", []),
    }


def session_messages(brain: LoadedBrain, args: Dict) -> Dict:
    """Return the full event and message history for a session."""
    session_id = args.get("session_id", "")
    limit = int(args.get("limit", 50))
    actor = _actor(args)
    session = _load_session(brain, session_id, actor)
    mp_data = _load_multiplayer(brain, session_id, actor)
    if session is None and mp_data is None:
        return {"error": f"Session '{session_id}' not found or expired."}

    # `messages`/`total` are the contract; multiplayer events are added
    # alongside them, never instead of them.
    msgs = (session or {}).get("messages", [])
    result = {"session_id": session_id, "messages": msgs[-limit:], "total": len(msgs)}
    if mp_data:
        result.update(
            {
                "multiplayer": True,
                "events": mp_data.get("events", [])[-limit:],
                "total_events": mp_data.get("event_count", 0),
                "last_event_hash": mp_data.get("last_event_hash"),
            }
        )
    return result


def session_add_message(brain: LoadedBrain, args: Dict) -> Dict:
    """Append a message to a session's history and Merkle event log."""
    from praxis.brain.multiplayer import multiplayer_steer
    session_id = args.get("session_id", "")
    role = args.get("role", "user")
    content = args.get("content", "")
    actor = _actor(args)

    # Scope before writing anything: an actor who neither owns the session nor
    # participates in it must not append a message *or* a Merkle event.
    mp_data = _load_multiplayer(brain, session_id, actor)
    if mp_data is None and _load_session(brain, session_id, actor) is None:
        return {"error": f"Session '{session_id}' not found or expired."}

    # Hash-chain into multiplayer Merkle event stream if multiplayer session exists
    if role in ("user", "steer"):
        multiplayer_steer(brain, {
            "session_id": session_id,
            "actor": actor,
            "instruction": content,
        })

    message = {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "timestamp": time.time(),
    }
    with _lock:
        session = _load_session(brain, session_id, actor)
        if session:
            session.setdefault("messages", []).append(message)
            session["updated_at"] = time.time()
            _save_session(brain, session)
    return {"message_id": message["id"], "session_id": session_id, "role": role, "multiplayer": True}


def session_steer(brain: LoadedBrain, args: Dict) -> Dict:
    """Inject a live steering prompt to redirect an active agent mid-flight (ADR-0029)."""
    from praxis.brain.multiplayer import multiplayer_steer
    args_copy = dict(args)
    args_copy.setdefault("actor", _actor(args))
    return multiplayer_steer(brain, args_copy)


def session_approve(brain: LoadedBrain, args: Dict) -> Dict:
    """Live human co-certification of a rule/skill during a session (ADR-0009/ADR-0029)."""
    from praxis.brain.multiplayer import multiplayer_approve
    args_copy = dict(args)
    args_copy.setdefault("actor", _actor(args))
    return multiplayer_approve(brain, args_copy)


def session_handoff(brain: LoadedBrain, args: Dict) -> Dict:
    """Transfer primary driver control of the agent session (ADR-0029)."""
    from praxis.brain.multiplayer import multiplayer_handoff
    args_copy = dict(args)
    args_copy.setdefault("actor", _actor(args))
    return multiplayer_handoff(brain, args_copy)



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
