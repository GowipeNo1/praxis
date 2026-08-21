"""multiplayer.py — Real-time Multiplayer Agent Sessions for Praxis (ADR-0023).

Extends the single-player conversation model (ADR-0014) into a collaborative,
multi-actor live agent environment. Multiple team members can join the same
agent session to watch live tool execution, inject mid-flight steering
prompts, hand off active control, and co-certify rules in real time.

All multiplayer actions (prompts, redirects, approvals, handoffs) are recorded
in a hash-chained Merkle audit log per session.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from praxis.brain.artifact import LoadedBrain
from praxis.brain.sessions import _sessions_dir

_multiplayer_lock = threading.Lock()


def _multiplayer_dir(brain: LoadedBrain) -> Path:
    d = brain.brain_dir.parent / "multiplayer_sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _multiplayer_path(brain: LoadedBrain, session_id: str) -> Path:
    return _multiplayer_dir(brain) / f"{Path(str(session_id)).name}.json"


def _read_multiplayer(brain: LoadedBrain, session_id: str) -> Optional[Dict]:
    p = _multiplayer_path(brain, session_id)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def _save_multiplayer(brain: LoadedBrain, data: Dict) -> None:
    p = _multiplayer_path(brain, data["id"])
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def _compute_event_hash(prev_hash: str, event_type: str, actor: str, payload: Dict, timestamp: float) -> str:
    """Hash-chained event log entry SHA-256."""
    raw = f"{prev_hash}:{event_type}:{actor}:{json.dumps(payload, sort_keys=True)}:{timestamp}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ── Core Handlers ─────────────────────────────────────────────────────────────


def multiplayer_create(brain: LoadedBrain, args: Dict) -> Dict:
    """Create a multiplayer agent session.
    
    args:
        title: Title of the session
        creator: Actor ID/email of the session creator
        workspace_id: Workspace identifier
    """
    session_id = str(uuid.uuid4())
    creator = str(args.get("creator") or args.get("actor") or "local")
    title = args.get("title", "Multiplayer Agent Session")
    now = time.time()

    initial_event = {
        "event_id": str(uuid.uuid4()),
        "event_type": "SESSION_CREATED",
        "actor": creator,
        "payload": {"title": title, "workspace": str(brain.brain_dir)},
        "timestamp": now,
        "prev_hash": "0" * 64,
    }
    initial_event["event_hash"] = _compute_event_hash(
        initial_event["prev_hash"],
        initial_event["event_type"],
        initial_event["actor"],
        initial_event["payload"],
        now,
    )

    session = {
        "id": session_id,
        "title": title,
        "created_by": creator,
        "active_driver": creator,
        "participants": [
            {
                "actor": creator,
                "role": "owner",
                "joined_at": now,
                "last_seen": now,
            }
        ],
        "state": "ACTIVE",  # ACTIVE | PAUSED | COMPLETED | HANDOFF_REQUESTED
        "last_event_hash": initial_event["event_hash"],
        "events": [initial_event],
        "created_at": now,
        "updated_at": now,
    }

    with _multiplayer_lock:
        _save_multiplayer(brain, session)

    return {
        "session_id": session_id,
        "title": title,
        "creator": creator,
        "active_driver": creator,
        "created_at": now,
    }


def multiplayer_join(brain: LoadedBrain, args: Dict) -> Dict:
    """Join an active multiplayer agent session.
    
    args:
        session_id: Target session ID
        actor: Authenticated participant identity
        role: "observer" | "collaborator" | "approver"
    """
    session_id = str(args.get("session_id", ""))
    actor = str(args.get("actor", "guest"))
    role = str(args.get("role", "collaborator"))
    now = time.time()

    with _multiplayer_lock:
        session = _read_multiplayer(brain, session_id)
        if not session:
            return {"error": f"Multiplayer session '{session_id}' not found."}

        # Update or add participant
        existing = next((p for p in session["participants"] if p["actor"] == actor), None)
        if existing:
            existing["last_seen"] = now
            existing["role"] = role
        else:
            session["participants"].append({
                "actor": actor,
                "role": role,
                "joined_at": now,
                "last_seen": now,
            })

        join_event = {
            "event_id": str(uuid.uuid4()),
            "event_type": "PARTICIPANT_JOINED",
            "actor": actor,
            "payload": {"role": role},
            "timestamp": now,
            "prev_hash": session["last_event_hash"],
        }
        join_event["event_hash"] = _compute_event_hash(
            join_event["prev_hash"],
            join_event["event_type"],
            actor,
            join_event["payload"],
            now,
        )

        session["last_event_hash"] = join_event["event_hash"]
        session["events"].append(join_event)
        session["updated_at"] = now
        _save_multiplayer(brain, session)

    return {
        "session_id": session_id,
        "actor": actor,
        "role": role,
        "participants_count": len(session["participants"]),
        "active_driver": session["active_driver"],
    }


def multiplayer_steer(brain: LoadedBrain, args: Dict) -> Dict:
    """Inject a live mid-flight steering prompt to redirect the active AI agent.
    
    args:
        session_id: Target session ID
        actor: Authenticated participant steering the agent
        instruction: Steering instruction text (e.g. "Use WebSockets instead of polling")
    """
    session_id = str(args.get("session_id", ""))
    actor = str(args.get("actor", "guest"))
    instruction = str(args.get("instruction", ""))
    now = time.time()

    if not instruction.strip():
        return {"error": "Steering instruction cannot be empty."}

    with _multiplayer_lock:
        session = _read_multiplayer(brain, session_id)
        if not session:
            return {"error": f"Multiplayer session '{session_id}' not found."}

        steer_event = {
            "event_id": str(uuid.uuid4()),
            "event_type": "STEER_INSTRUCTION",
            "actor": actor,
            "payload": {"instruction": instruction},
            "timestamp": now,
            "prev_hash": session["last_event_hash"],
        }
        steer_event["event_hash"] = _compute_event_hash(
            steer_event["prev_hash"],
            steer_event["event_type"],
            actor,
            steer_event["payload"],
            now,
        )

        session["last_event_hash"] = steer_event["event_hash"]
        session["events"].append(steer_event)
        session["updated_at"] = now
        _save_multiplayer(brain, session)

    return {
        "session_id": session_id,
        "event_id": steer_event["event_id"],
        "steered_by": actor,
        "instruction": instruction,
        "event_hash": steer_event["event_hash"],
    }


def multiplayer_approve(brain: LoadedBrain, args: Dict) -> Dict:
    """Live human co-certification of a proposed rule or code action.
    
    args:
        session_id: Target session ID
        actor: Approving engineer identity (stamped via ADR-0009)
        skill_name: Name of the certified skill or claim
        citation_url: Verbatim source citation permalink
    """
    session_id = str(args.get("session_id", ""))
    actor = str(args.get("actor", "guest"))
    skill_name = str(args.get("skill_name", ""))
    citation_url = str(args.get("citation_url", ""))
    now = time.time()

    with _multiplayer_lock:
        session = _read_multiplayer(brain, session_id)
        if not session:
            return {"error": f"Multiplayer session '{session_id}' not found."}

        approve_event = {
            "event_id": str(uuid.uuid4()),
            "event_type": "LIVE_CERTIFICATION_APPROVED",
            "actor": actor,
            "payload": {
                "skill_name": skill_name,
                "citation_url": citation_url,
                "approved_by": actor,
                "approved_at": now,
            },
            "timestamp": now,
            "prev_hash": session["last_event_hash"],
        }
        approve_event["event_hash"] = _compute_event_hash(
            approve_event["prev_hash"],
            approve_event["event_type"],
            actor,
            approve_event["payload"],
            now,
        )

        session["last_event_hash"] = approve_event["event_hash"]
        session["events"].append(approve_event)
        session["updated_at"] = now
        _save_multiplayer(brain, session)

    return {
        "session_id": session_id,
        "approved_by": actor,
        "skill_name": skill_name,
        "event_hash": approve_event["event_hash"],
    }


def multiplayer_handoff(brain: LoadedBrain, args: Dict) -> Dict:
    """Transfer primary driver control of the agent to another participant.
    
    args:
        session_id: Target session ID
        actor: Current driver initiating handoff
        new_driver: Target participant actor ID
    """
    session_id = str(args.get("session_id", ""))
    actor = str(args.get("actor", "guest"))
    new_driver = str(args.get("new_driver", ""))
    now = time.time()

    with _multiplayer_lock:
        session = _read_multiplayer(brain, session_id)
        if not session:
            return {"error": f"Multiplayer session '{session_id}' not found."}

        # Ensure new_driver is a participant
        participant_ids = [p["actor"] for p in session["participants"]]
        if new_driver not in participant_ids:
            return {"error": f"Target driver '{new_driver}' is not a participant in this session."}

        old_driver = session["active_driver"]
        session["active_driver"] = new_driver

        handoff_event = {
            "event_id": str(uuid.uuid4()),
            "event_type": "DRIVER_HANDOFF",
            "actor": actor,
            "payload": {"old_driver": old_driver, "new_driver": new_driver},
            "timestamp": now,
            "prev_hash": session["last_event_hash"],
        }
        handoff_event["event_hash"] = _compute_event_hash(
            handoff_event["prev_hash"],
            handoff_event["event_type"],
            actor,
            handoff_event["payload"],
            now,
        )

        session["last_event_hash"] = handoff_event["event_hash"]
        session["events"].append(handoff_event)
        session["updated_at"] = now
        _save_multiplayer(brain, session)

    return {
        "session_id": session_id,
        "old_driver": old_driver,
        "new_driver": new_driver,
        "event_hash": handoff_event["event_hash"],
    }


def multiplayer_get(brain: LoadedBrain, args: Dict) -> Dict:
    """Get the full state and Merkle event timeline of a multiplayer session.
    
    args:
        session_id: Target session ID
    """
    session_id = str(args.get("session_id", ""))
    session = _read_multiplayer(brain, session_id)
    if not session:
        return {"error": f"Multiplayer session '{session_id}' not found."}

    return {
        "id": session["id"],
        "title": session["title"],
        "created_by": session["created_by"],
        "active_driver": session["active_driver"],
        "state": session["state"],
        "participants": session["participants"],
        "event_count": len(session["events"]),
        "events": session["events"],
        "last_event_hash": session["last_event_hash"],
        "created_at": session["created_at"],
        "updated_at": session["updated_at"],
    }
