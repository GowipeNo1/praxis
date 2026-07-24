"""S8 gate evals — per-user GitHub auth + workspace ownership (ADR-0007).

Auth is layered IN FRONT of the ADR-0006 serving path (which is reused verbatim).
Session tokens are HMAC-signed (stdlib, no PyJWT) so verification is stateless per
request; a tiny owners/revoked store gives ownership + immediate revocation.

  1. session-issue-verify  — valid GitHub token -> verifiable session; tampered/expired -> 401
  2. provision-ownership   — POST /workspace provisions + records owner; idempotent
  3. IDOR                  — A's token on B's workspace push/pull/mcp -> 403; own -> served
  4. revocation            — revoked jti -> 401 even with a valid signature
  5. serving-parity        — an authorized mcp call == ADR-0006 stdio handle_request
  6. secret-rotation       — a new server secret invalidates every existing session
"""
from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract

from praxis.cloud import client
from praxis.cloud.store import AuthStore, BlobStore
from praxis.cloud.gateway import gateway_server
from praxis.cloud.auth import AuthError, issue_session, verify_session

SECRET = "s8-server-secret-A"
SKILL = "team-rule.md"
SKILL_BODY = (
    "# Team Rule\n\n"
    "- Always branch before committing. "
    "[evidence](https://example.com/repo/blob/main/CONTRIBUTING.md#L10)\n"
)

# fake GitHub identity resolver: user-access token -> {id, login}. No network.
_IDENTITIES = {
    "gho_alice": {"id": "1001", "login": "alice"},
    "gho_bob": {"id": "2002", "login": "bob"},
    "gho_carol": {"id": "3003", "login": "carol"},
}


def _resolver(github_token: str) -> dict:
    ident = _IDENTITIES.get(github_token)
    if ident is None:
        raise AuthError("bad github token")
    return ident


def _login_resolver(login: str) -> str:
    """login -> github_id, mirroring the public GET /users/<login> lookup. No network."""
    for ident in _IDENTITIES.values():
        if ident["login"] == login:
            return ident["id"]
    raise AuthError(f"no such github user: {login}")


def _tiny_brain(brain_dir: Path):
    ent = EntityContract(
        id="e1", name="commit-workflow", kind="Process", repository="partner/repo",
        document="CONTRIBUTING.md", chunk="c1", evidence_id="ev1", metadata={},
    )
    claim = ClaimContract(
        id="cl1", subject="developer", predicate="requires", object="branch before committing",
        confidence=1.0, evidence="ev1",
        metadata={"human_readable": "developer requires branch before committing",
                  "evidence_url": "https://example.com/repo/blob/main/CONTRIBUTING.md#L10"},
    )
    write_artifact(
        brain_dir, workspace_id="w", workspace_name="partner", repositories=[],
        entities=[ent], claims=[claim], relationships=[], skills={SKILL: SKILL_BODY},
    )
    return load_artifact(brain_dir, verify=True)


def _session_gateway(tmp_path, *, secret=SECRET):
    store = BlobStore(tmp_path / "store")
    authz = AuthStore(tmp_path / "store")
    return gateway_server(store, None, session_secret=secret, authz=authz,
                          github_resolver=_resolver,
                          login_resolver=_login_resolver), store, authz


# ── 1. session issue + verify; tampered / expired -> 401 ─────────────────────────

def test_auth_github_issues_verifiable_session_and_rejects_bad_tokens(tmp_path):
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        out = client.authenticate(base_url, "gho_alice")
        token = out["session_token"]
        assert out["login"] == "alice"
        # the issued token verifies under the same secret
        payload = verify_session(SECRET, token)
        assert payload["sub"] == "1001" and payload["login"] == "alice"

        # a bad github token -> 401 at /auth/github
        with pytest.raises(client.CloudError) as e:
            client.authenticate(base_url, "gho_nobody")
        assert e.value.status == 401

        # a signature-tampered session -> 401 on a served route
        req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
        with pytest.raises(client.CloudError) as e2:
            client.remote_call(base_url, tampered, "alice", req)
        assert e2.value.status == 401

    # an expired session -> 401 (issue one already past its exp, fresh server)
    gw2, _, _ = _session_gateway(tmp_path)
    with gw2 as base_url:
        expired = issue_session(SECRET, github_id="1001", login="alice", now=1, ttl=1)
        with pytest.raises(client.CloudError) as e3:
            client.remote_call(base_url, expired, "alice",
                               {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert e3.value.status == 401


# ── 2. provision + ownership; idempotent ─────────────────────────────────────────

def test_workspace_provision_records_owner_and_is_idempotent(tmp_path):
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        s = client.authenticate(base_url, "gho_alice")["session_token"]
        ws1 = client.provision_workspace(base_url, s, "My Repo")
        assert ws1 == "alice/my-repo"                 # namespaced + normalized
        assert authz.owner_of("alice/my-repo") == "1001"

        # idempotent: same name -> same workspace, still owned by alice
        ws2 = client.provision_workspace(base_url, s, "My Repo")
        assert ws2 == ws1
        assert authz.owner_of("alice/my-repo") == "1001"

        # personal default (no name) -> bare login
        assert client.provision_workspace(base_url, s, None) == "alice"


# ── 3. IDOR: A's token on B's workspace -> 403; own -> served ─────────────────────

def test_idor_cross_user_access_forbidden(tmp_path):
    gw, _, _ = _session_gateway(tmp_path)
    _tiny_brain(tmp_path / "brain")
    with gw as base_url:
        sa = client.authenticate(base_url, "gho_alice")["session_token"]
        sb = client.authenticate(base_url, "gho_bob")["session_token"]
        ws = client.provision_workspace(base_url, sa, "secret")   # alice/secret, owned by alice
        client.push(tmp_path / "brain", base_url, sa, workspace_id=ws, delete_after=False)

        mcp = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        # bob cannot mcp / pull / push alice's workspace
        for call in (
            lambda: client.remote_call(base_url, sb, ws, mcp),
            lambda: client.pull(ws, base_url, sb, tmp_path / "b-pull"),
            lambda: client.push(tmp_path / "brain", base_url, sb, workspace_id=ws, delete_after=False),
        ):
            with pytest.raises(client.CloudError) as e:
                call()
            assert e.value.status == 403

        # alice's own workspace is served
        assert "result" in client.remote_call(base_url, sa, ws, mcp)


# ── 4. revoked jti -> 401 even with a valid signature ────────────────────────────

def test_revoked_session_is_rejected(tmp_path):
    gw, _, authz = _session_gateway(tmp_path)
    _tiny_brain(tmp_path / "brain")
    with gw as base_url:
        s = client.authenticate(base_url, "gho_alice")["session_token"]
        ws = client.provision_workspace(base_url, s, "repo")
        client.push(tmp_path / "brain", base_url, s, workspace_id=ws, delete_after=False)
        mcp = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        # works before revocation
        assert "result" in client.remote_call(base_url, s, ws, mcp)

        # revoke this session's jti (signature stays valid) -> 401
        authz.revoke(verify_session(SECRET, s)["jti"])
        with pytest.raises(client.CloudError) as e:
            client.remote_call(base_url, s, ws, mcp)
        assert e.value.status == 401


# ── 5. serving-parity: an authorized mcp call == ADR-0006 stdio ──────────────────

def test_serving_parity_under_auth(tmp_path):
    brain = _tiny_brain(tmp_path / "brain")
    stdio = BrainMCPServer(brain)
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        s = client.authenticate(base_url, "gho_alice")["session_token"]
        ws = client.provision_workspace(base_url, s, "repo")
        client.push(tmp_path / "brain", base_url, s, workspace_id=ws, delete_after=False)

        for req in (
            {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "skills", "arguments": {"name": SKILL}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "ask", "arguments": {"question": "branch before committing"}}},
        ):
            assert client.remote_call(base_url, s, ws, req) == stdio.handle_request(req), req["method"]


# ── security regression: a push whose content != declared hash is rejected ───────

def test_push_with_mismatched_hash_is_rejected(tmp_path):
    """A tenant must not be able to store bytes under a hash they didn't produce —
    else they could overwrite another tenant's content-addressed blob."""
    _tiny_brain(tmp_path / "brain")
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        s = client.authenticate(base_url, "gho_alice")["session_token"]
        ws = client.provision_workspace(base_url, s, "repo")

        # mutate a claim byte but keep the manifest's declared brainHash unchanged
        tar_bytes = client.pack_dir(tmp_path / "brain")
        src = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz")
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w:gz") as dst:
            for m in src.getmembers():
                data = src.extractfile(m).read()
                if m.name.endswith("claims.jsonl"):
                    data = data.replace(b"branch before committing", b"tampered!!!!!!!!!!!!!!!!!")
                info = tarfile.TarInfo(name=m.name)
                info.size = len(data)
                info.mtime = 0
                dst.addfile(info, io.BytesIO(data))
        src.close()

        with pytest.raises(client.CloudError) as e:
            client.push_bytes(out.getvalue(), base_url, s, workspace_id=ws)
        assert e.value.status == 400


# ── 6. secret rotation invalidates all existing sessions ─────────────────────────

def test_secret_rotation_invalidates_sessions(tmp_path):
    # issue a session under SECRET, then bring the gateway up under a NEW secret
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        s = client.authenticate(base_url, "gho_alice")["session_token"]
        ws = client.provision_workspace(base_url, s, "repo")

    gw2, _, _ = _session_gateway(tmp_path, secret="s8-server-secret-ROTATED")
    with gw2 as base_url:
        with pytest.raises(client.CloudError) as e:
            client.remote_call(base_url, s, ws,
                               {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert e.value.status == 401


# ── 7. members / sharing: B executes a skill A certified (the SPRINTS S8 gate) ───

def test_member_can_read_the_certified_skill_but_cannot_push(tmp_path):
    """Alice certifies + pushes a brain, then shares her workspace with Bob. Bob's
    agent serves (mcp) and pulls the certified skill, but Bob still cannot push —
    read-only sharing. This is the docs/SPRINTS.md S8 gate: one user executes a
    skill another certified."""
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa = client.authenticate(base_url, "gho_alice")["session_token"]
        sb = client.authenticate(base_url, "gho_bob")["session_token"]
        ws = client.provision_workspace(base_url, sa, "shared")
        client.push(tmp_path / "brain", base_url, sa, workspace_id=ws, delete_after=False)

        skill_req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                     "params": {"name": "skills", "arguments": {"name": SKILL}}}
        # before sharing: bob is forbidden everywhere
        with pytest.raises(client.CloudError) as e0:
            client.remote_call(base_url, sb, ws, skill_req)
        assert e0.value.status == 403

        # alice adds bob as a member (by github_id)
        out = client.add_member(base_url, sa, ws, github_id="2002")
        assert out["added"] is True and out["github_id"] == "2002"
        assert authz.is_member("2002", ws)

        # bob now SERVES the certified skill (executes what alice certified) ...
        served = client.remote_call(base_url, sb, ws, skill_req)
        # the certified rule + its citation come back in the served payload
        assert "Always branch before committing." in json.dumps(served)
        assert "CONTRIBUTING.md#L10" in json.dumps(served)
        # ... and can pull it ...
        client.pull(ws, base_url, sb, tmp_path / "bob-pull")
        # ... but still cannot push (write stays owner-only)
        with pytest.raises(client.CloudError) as ew:
            client.push(tmp_path / "brain", base_url, sb, workspace_id=ws, delete_after=False)
        assert ew.value.status == 403


def test_non_member_still_forbidden_everywhere(tmp_path):
    """Sharing with Bob grants Carol nothing — a third identity is still 403 on
    mcp / pull / push."""
    _tiny_brain(tmp_path / "brain")
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        sa = client.authenticate(base_url, "gho_alice")["session_token"]
        sc = client.authenticate(base_url, "gho_carol")["session_token"]
        ws = client.provision_workspace(base_url, sa, "shared")
        client.push(tmp_path / "brain", base_url, sa, workspace_id=ws, delete_after=False)
        client.add_member(base_url, sa, ws, github_id="2002")  # bob, not carol

        mcp = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        for call in (
            lambda: client.remote_call(base_url, sc, ws, mcp),
            lambda: client.pull(ws, base_url, sc, tmp_path / "c-pull"),
            lambda: client.push(tmp_path / "brain", base_url, sc, workspace_id=ws, delete_after=False),
        ):
            with pytest.raises(client.CloudError) as e:
                call()
            assert e.value.status == 403


def test_only_owner_may_add_members(tmp_path):
    """Bob (a non-owner) cannot add himself — or anyone — to alice's workspace."""
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa = client.authenticate(base_url, "gho_alice")["session_token"]
        sb = client.authenticate(base_url, "gho_bob")["session_token"]
        ws = client.provision_workspace(base_url, sa, "shared")
        with pytest.raises(client.CloudError) as e:
            client.add_member(base_url, sb, ws, github_id="2002")
        assert e.value.status == 403
        assert not authz.is_member("2002", ws)


def test_add_member_by_login_resolves_to_id(tmp_path):
    """Owner can share by GitHub handle; the gateway resolves it to the stable id."""
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa = client.authenticate(base_url, "gho_alice")["session_token"]
        ws = client.provision_workspace(base_url, sa, "shared")
        out = client.add_member(base_url, sa, ws, login="bob")
        assert out["github_id"] == "2002" and out["added"] is True
        assert authz.is_member("2002", ws)
