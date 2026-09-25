"""test_multiplayer.py — Tests for Multiplayer Agent Sessions (ADR-0029)."""
from __future__ import annotations

import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock

from praxis.brain.multiplayer import (
    multiplayer_create,
    multiplayer_join,
    multiplayer_steer,
    multiplayer_approve,
    multiplayer_handoff,
    multiplayer_get,
)
from praxis.brain.sessions import (
    session_create,
    session_get,
    session_messages,
    session_add_message,
    session_steer,
    session_approve,
    session_handoff,
)


@pytest.fixture
def mock_brain(tmp_path: Path):
    brain_dir = tmp_path / "brain"
    brain_dir.mkdir()

    brain = MagicMock()
    brain.brain_dir = brain_dir
    brain.claims = []
    brain.manifest.merkle_root = "test_root"
    brain.manifest.attestation = {"compiledBy": "test_user"}
    return brain


def test_multiplayer_lifecycle(mock_brain):
    # 1. Create session
    create_res = multiplayer_create(mock_brain, {"title": "Multiplayer Test Session", "creator": "prabhakaran"})
    assert "session_id" in create_res
    session_id = create_res["session_id"]
    assert create_res["active_driver"] == "prabhakaran"

    # 2. Join collaborator
    join_res = multiplayer_join(mock_brain, {"session_id": session_id, "actor": "athithya", "role": "collaborator"})
    assert join_res["participants_count"] == 2

    # 3. Steer instruction mid-flight
    steer_res = multiplayer_steer(
        mock_brain,
        {
            "session_id": session_id,
            "actor": "athithya",
            "instruction": "Use WebSockets instead of polling",
        },
    )
    assert "event_hash" in steer_res
    assert steer_res["steered_by"] == "athithya"

    # 4. Live human co-certification
    approve_res = multiplayer_approve(
        mock_brain,
        {
            "session_id": session_id,
            "actor": "prabhakaran",
            "skill_name": "websocket-governance.md",
            "citation_url": "docs/ARCHITECTURE.md#L20",
        },
    )
    assert approve_res["approved_by"] == "prabhakaran"

    # 5. Driver handoff
    handoff_res = multiplayer_handoff(
        mock_brain,
        {
            "session_id": session_id,
            "actor": "prabhakaran",
            "new_driver": "athithya",
        },
    )
    assert handoff_res["old_driver"] == "prabhakaran"
    assert handoff_res["new_driver"] == "athithya"

    # 6. Verify full Merkle event log
    get_res = multiplayer_get(mock_brain, {"session_id": session_id})
    assert get_res["active_driver"] == "athithya"
    assert len(get_res["events"]) == 5  # CREATED, JOINED, STEER, APPROVED, HANDOFF
    assert get_res["events"][-1]["event_type"] == "DRIVER_HANDOFF"


def test_sessions_multiplayer_default_integration(mock_brain):
    # Test session.* default delegation to multiplayer engine
    res = session_create(mock_brain, {"title": "Default Session Test", "actor": "prabhakaran"})
    session_id = res["session_id"]
    assert res.get("multiplayer") is True

    # Add message
    msg_res = session_add_message(
        mock_brain,
        {
            "session_id": session_id,
            "role": "user",
            "content": "Implement multiplayer feature",
            "actor": "prabhakaran",
        },
    )
    assert msg_res["multiplayer"] is True

    # Steer via session namespace
    steer_res = session_steer(
        mock_brain,
        {
            "session_id": session_id,
            "instruction": "Refactor router module",
            "actor": "athithya",
        },
    )
    assert "event_hash" in steer_res

    # Messages/events retrieval
    # actor is required: the session belongs to prabhakaran, and an actor who
    # neither owns nor participates in it must not see it (test_sessions_outside_seal).
    msgs_res = session_messages(mock_brain, {"session_id": session_id, "actor": "prabhakaran"})
    assert msgs_res["multiplayer"] is True
    assert "events" in msgs_res
