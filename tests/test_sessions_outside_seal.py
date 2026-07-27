"""Session state must not live inside the sealed artifact (ADR-0014).

Two failures follow mechanically from `.sessions/` being written inside
`brain_dir` while the brain hash covers everything except `manifest.json` and
`.git/`: the first `session.create` makes the next `praxis mcp` start raise
`BrainError`, and `write_artifact`'s stale-file GC deletes every session on
`praxis build`. Both are confirmed by direct read, and both are baselined here
before the fix.
"""
import pytest

from praxis.brain import sessions
from praxis.brain.artifact import load_artifact, write_artifact
from praxis.contracts.claim_contract import ClaimContract


def _write(brain_dir):
    write_artifact(
        brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
        entities=[],
        claims=[ClaimContract(id="c1", subject="s", predicate="p", object="o",
                              confidence=0.9, evidence="ev", metadata={})],
        relationships=[], skills={}, decisions={},
    )


@pytest.fixture
def brain(tmp_path):
    brain_dir = tmp_path / "brain"
    _write(brain_dir)
    return load_artifact(brain_dir)


def test_a_session_does_not_break_the_seal(brain):
    """`session.create` then a verifying reload — what `praxis mcp` does on start."""
    sessions.session_create(brain, {"title": "t"})
    load_artifact(brain.brain_dir, verify=True)  # raises BrainError today


def test_a_session_survives_a_rebuild(brain):
    """`write_artifact`'s stale-file GC unlinks anything not in the new file set."""
    created = sessions.session_create(brain, {"title": "t"})
    _write(brain.brain_dir)

    reloaded = load_artifact(brain.brain_dir, verify=True)
    assert sessions.session_get(reloaded, {"session_id": created["session_id"]}).get("title") == "t"


def test_sessions_are_partitioned_by_actor(brain):
    """On the gateway every member shares one unpack dir, so an unpartitioned
    store returns every member's conversations to every member."""
    mine = sessions.session_create(brain, {"title": "mine", "actor": "alice"})
    sessions.session_create(brain, {"title": "theirs", "actor": "bob"})

    listed = sessions.session_list(brain, {"actor": "alice"})["sessions"]
    assert [s["title"] for s in listed] == ["mine"]

    assert "error" in sessions.session_get(brain, {"session_id": mine["session_id"], "actor": "bob"})
    assert "error" in sessions.session_messages(brain, {"session_id": mine["session_id"], "actor": "bob"})
    assert "error" in sessions.session_add_message(
        brain, {"session_id": mine["session_id"], "actor": "bob", "role": "user", "content": "x"}
    )


def test_a_message_write_is_atomic(brain):
    """Concurrent appends under the threaded gateway must not lose messages."""
    import threading

    created = sessions.session_create(brain, {"title": "t", "actor": "alice"})
    sid = created["session_id"]

    def append(i):
        sessions.session_add_message(
            brain, {"session_id": sid, "actor": "alice", "role": "user", "content": f"m{i}"}
        )

    threads = [threading.Thread(target=append, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    msgs = sessions.session_messages(brain, {"session_id": sid, "actor": "alice"})["messages"]
    assert len(msgs) == 20
