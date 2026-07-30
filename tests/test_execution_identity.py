"""S-M1 gate evals — the audit trail's missing half: who executed.

S-R4 shipped the approver end; `skill_reads.jsonl` recorded `{skill, at}` and
nothing else, so "every certification upgrades every teammate's agent" was
unmeasurable — two members of one workspace produced indistinguishable rows.

  1. actor-stamped      — a served skill read records WHO read it
  2. two members        — A's execution and B's are distinguishable in one log
  3. local identity     — stdio serving falls back to PRAXIS_IDENTITY, else null
  4. four-link chain    — executed-by -> skill -> source line -> approving human,
                          from one command, when A certified and B executed
  5. no network         — the record path opens no socket (ADR-0008 boundary:
                          local file only, never telemetry, nothing outbound)
"""
from __future__ import annotations

import json
import socket
from pathlib import Path

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.commands.skills import approve_skill, execution_chain, skills_store
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract

SKILL = "branching.md"
EVIDENCE = "https://example.com/repo/blob/main/CONTRIBUTING.md#L10"
SKILL_BODY = (
    "---\nname: branching\ndescription: how we branch\n---\n\n"
    "# Branching\n\n"
    "## Rules\n\n"
    "- Always branch before committing.\n"
    f"  — [evidence]({EVIDENCE})\n"
)


def _brain(brain_dir: Path):
    ent = EntityContract(
        id="e1", name="commit-workflow", kind="Process", repository="partner/repo",
        document="CONTRIBUTING.md", chunk="c1", evidence_id="ev1", metadata={},
    )
    claim = ClaimContract(
        id="cl1", subject="developer", predicate="requires",
        object="branch before committing", confidence=1.0, evidence="ev1",
        metadata={"human_readable": "developer requires branch before committing",
                  "evidence_url": EVIDENCE},
    )
    write_artifact(
        brain_dir, workspace_id="w", workspace_name="partner", repositories=[],
        entities=[ent], claims=[claim], relationships=[], skills={SKILL: SKILL_BODY},
    )
    return load_artifact(brain_dir, verify=True)


def _reads(brain_dir: Path):
    meter = brain_dir.parent / "skill_reads.jsonl"
    if not meter.exists():
        return []
    return [json.loads(ln) for ln in meter.read_text(encoding="utf-8").splitlines() if ln.strip()]


# ── 1. a served skill read records who read it ────────────────────────────────

def test_skill_read_records_the_actor(tmp_path, monkeypatch):
    monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
    server = BrainMCPServer(_brain(tmp_path / "brain"))
    server.call_tool("skills", {"name": SKILL}, actor="2002")

    rows = _reads(tmp_path / "brain")
    assert len(rows) == 1
    assert rows[0]["skill"] == SKILL
    assert rows[0]["actor"] == "2002"
    assert rows[0]["at"]  # unchanged: the executions/week meter still works


# ── 2. two members of one workspace are distinguishable ───────────────────────

def test_two_members_are_distinguishable_in_one_log(tmp_path, monkeypatch):
    monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
    server = BrainMCPServer(_brain(tmp_path / "brain"))
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "skills", "arguments": {"name": SKILL}}}
    server.handle_request(req, actor="alice")
    server.handle_request(req, actor="bob")
    server.handle_request(req, actor="alice")

    actors = [r["actor"] for r in _reads(tmp_path / "brain")]
    assert actors == ["alice", "bob", "alice"]


def test_two_members_over_the_gateway(tmp_path):
    """The real two-member surface: two authenticated sessions on one workspace."""
    from praxis.cloud import client
    from praxis.cloud.auth import AuthError
    from praxis.cloud.gateway import gateway_server
    from praxis.cloud.store import AuthStore, BlobStore

    ids = {"gho_alice": {"id": "1001", "login": "alice"},
           "gho_bob": {"id": "2002", "login": "bob"}}

    def resolver(tok):
        if tok not in ids:
            raise AuthError("bad github token")
        return ids[tok]

    def login_resolver(login):
        for i in ids.values():
            if i["login"] == login:
                return i["id"]
        raise AuthError("no such user")

    store = BlobStore(tmp_path / "store")
    authz = AuthStore(tmp_path / "store")
    _brain(tmp_path / "brain")
    gw = gateway_server(store, None, session_secret="secret", authz=authz,
                        github_resolver=resolver, login_resolver=login_resolver)
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
            "params": {"name": "skills", "arguments": {"name": SKILL}}}
    with gw as base_url:
        a = client.authenticate(base_url, "gho_alice")["session_token"]
        b = client.authenticate(base_url, "gho_bob")["session_token"]
        ws = client.provision_workspace(base_url, a)
        client.push(tmp_path / "brain", base_url, a, workspace_id=ws)
        client.add_member(base_url, a, ws, login="bob")
        client.remote_call(base_url, a, ws, call)
        client.remote_call(base_url, b, ws, call)

    logs = sorted((tmp_path / "store").rglob("skill_reads.jsonl"))
    assert logs, "no execution log written on the gateway path"
    rows = [json.loads(ln) for p in logs
            for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert {r["actor"] for r in rows} == {"1001", "2002"}


# ── 3. local (stdio) identity, and honest null ────────────────────────────────

def test_local_actor_comes_from_praxis_identity(tmp_path, monkeypatch):
    monkeypatch.setenv("PRAXIS_IDENTITY", "prabhakaran")
    server = BrainMCPServer(_brain(tmp_path / "brain"))
    server.call_tool("skills", {"name": SKILL})
    assert _reads(tmp_path / "brain")[0]["actor"] == "prabhakaran"


def test_unknown_actor_is_null_not_invented(tmp_path, monkeypatch):
    monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
    server = BrainMCPServer(_brain(tmp_path / "brain"))
    server.call_tool("skills", {"name": SKILL})
    assert _reads(tmp_path / "brain")[0]["actor"] is None


# ── 4. the four-link chain, from one command ──────────────────────────────────

def test_four_link_chain_certified_by_a_executed_by_b(tmp_path, monkeypatch):
    store = tmp_path / "skills"
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(store))
    assert skills_store() == store
    (store / "drafts").mkdir(parents=True)
    (store / "drafts" / SKILL).write_text(SKILL_BODY, encoding="utf-8")
    approve_skill(SKILL, store, certifier="alice")           # link 4: approving human

    brain_dir = tmp_path / "brain"
    BrainMCPServer(_brain(brain_dir)).call_tool("skills", {"name": SKILL}, actor="bob")

    chain = execution_chain(store, brain_dir)
    assert len(chain) == 1
    link = chain[0]
    assert link["actor"] == "bob"                              # 1. who executed
    assert link["skill"] == SKILL                              # 2. certified skill
    assert link["sources"] == [EVIDENCE]                       # 3. source line
    assert link["approvers"] == ["alice"]                      # 4. approving human
    assert link["at"]


def test_chain_filters_by_skill_and_reports_unknown_approver(tmp_path, monkeypatch):
    """An execution of a skill with no recorded certification is shown, not hidden:
    a missing approver is an audit finding, not a row to drop."""
    monkeypatch.delenv("PRAXIS_IDENTITY", raising=False)
    store = tmp_path / "skills"
    brain_dir = tmp_path / "brain"
    server = BrainMCPServer(_brain(brain_dir))
    server.call_tool("skills", {"name": SKILL}, actor="bob")

    chain = execution_chain(store, brain_dir, skill=SKILL)
    assert [c["approvers"] for c in chain] == [[]]
    assert execution_chain(store, brain_dir, skill="other.md") == []


# ── 5. ADR-0008: local file only, nothing outbound ────────────────────────────

def test_recording_an_execution_opens_no_socket(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("the execution log must never open a socket (ADR-0008)")

    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    server = BrainMCPServer(_brain(tmp_path / "brain"))
    server.call_tool("skills", {"name": SKILL}, actor="bob")
    assert _reads(tmp_path / "brain")[0]["actor"] == "bob"
