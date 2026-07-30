"""S-M2 gate evals — membership you can see and revoke (ADR-0007).

`add` was tested four ways in `test_gateway_auth.py`; `list` and `remove` are
tested the same four ways here, against a real gateway (no stubs):

  1. owner lists     — GET /workspace/members returns the owner + every member
  2. revocation bites— a removed member's NEXT /pull and /mcp are 403
  3. non-owner       — a member (and a stranger) can neither list nor remove
  4. by-login + idempotence — remove resolves a handle to the stable id; the
                       second remove reports nothing removed, and the owner
                       cannot remove themselves out of their own workspace
"""
from __future__ import annotations

import pytest

from praxis.cloud import client

from tests.test_gateway_auth import _session_gateway, _tiny_brain

MCP_LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}


def _shared_workspace(tmp_path, base_url):
    """Alice provisions + pushes; Bob is added as a read-only member."""
    sa = client.authenticate(base_url, "gho_alice")["session_token"]
    sb = client.authenticate(base_url, "gho_bob")["session_token"]
    ws = client.provision_workspace(base_url, sa, "shared")
    client.push(tmp_path / "brain", base_url, sa, workspace_id=ws, delete_after=False)
    client.add_member(base_url, sa, ws, github_id="2002")
    return sa, sb, ws


# ── 1. the owner can see who has access ─────────────────────────────────────────

def test_owner_lists_members(tmp_path):
    _tiny_brain(tmp_path / "brain")
    gw, _, _ = _session_gateway(tmp_path)
    with gw as base_url:
        sa, _sb, ws = _shared_workspace(tmp_path, base_url)
        out = client.list_members(base_url, sa, ws)
        assert out["workspace_id"] == ws
        assert out["owner"] == "1001"          # alice, the provisioning identity
        assert out["members"] == ["2002"]      # bob, granted read access

        client.add_member(base_url, sa, ws, login="carol")
        assert sorted(client.list_members(base_url, sa, ws)["members"]) == ["2002", "3003"]


# ── 2. removal takes effect on the very next request ────────────────────────────

def test_removed_member_is_forbidden_on_pull_and_mcp(tmp_path):
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa, sb, ws = _shared_workspace(tmp_path, base_url)
        # bob can read while he is a member
        client.remote_call(base_url, sb, ws, MCP_LIST)
        client.pull(ws, base_url, sb, tmp_path / "bob-pull")

        out = client.remove_member(base_url, sa, ws, github_id="2002")
        assert out["removed"] is True and out["github_id"] == "2002"
        assert not authz.is_member("2002", ws)

        # his session token is still signed and unexpired — authz is what stops him
        for call in (
            lambda: client.remote_call(base_url, sb, ws, MCP_LIST),
            lambda: client.pull(ws, base_url, sb, tmp_path / "bob-pull-2"),
        ):
            with pytest.raises(client.CloudError) as e:
                call()
            assert e.value.status == 403


# ── 3. only the owner may see or change the membership ──────────────────────────

def test_non_owner_can_neither_list_nor_remove(tmp_path):
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa, sb, ws = _shared_workspace(tmp_path, base_url)
        sc = client.authenticate(base_url, "gho_carol")["session_token"]

        # bob is a MEMBER — read access is not administrative access
        for token in (sb, sc):
            with pytest.raises(client.CloudError) as e_list:
                client.list_members(base_url, token, ws)
            assert e_list.value.status == 403
            with pytest.raises(client.CloudError) as e_rm:
                client.remove_member(base_url, token, ws, github_id="2002")
            assert e_rm.value.status == 403

        assert authz.is_member("2002", ws)  # nothing changed
        # and an unauthenticated caller gets 401, not a membership listing
        with pytest.raises(client.CloudError) as e401:
            client.list_members(base_url, "not.a.session", ws)
        assert e401.value.status == 401
        assert sa  # (owner token unused here beyond setup)


# ── 4. by-login, idempotence, and the owner is not removable ────────────────────

def test_remove_by_login_is_idempotent_and_spares_the_owner(tmp_path):
    _tiny_brain(tmp_path / "brain")
    gw, _, authz = _session_gateway(tmp_path)
    with gw as base_url:
        sa, _sb, ws = _shared_workspace(tmp_path, base_url)

        assert client.remove_member(base_url, sa, ws, login="bob")["removed"] is True
        assert client.remove_member(base_url, sa, ws, login="bob")["removed"] is False

        # removing the owner is a no-op, and the owner still owns the workspace
        assert client.remove_member(base_url, sa, ws, github_id="1001")["removed"] is False
        assert authz.owns("1001", ws)
        client.remote_call(base_url, sa, ws, MCP_LIST)
        assert client.list_members(base_url, sa, ws)["members"] == []
