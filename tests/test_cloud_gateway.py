"""S-F gate evals — cloud serving gateway (ADR-0006, docs/SPRINTS.md S-F).

Six gates for: local compile -> push sealed brain -> stateless serve, where the
raw repo never crosses, our cloud runs no inference, and the ADR-0003 seal holds
across the network (served <=> certified <=> hashed).

  1. round-trip hash-verify   — package -> push -> pull -> verify() ok; tampered blob fails closed
  2. serving-parity           — HTTP gateway == stdio handle_request for initialize/tools list/skills/ask
  3. auth                     — missing/invalid bearer -> 401; valid -> served
  4. privacy-boundary         — push payload is ONLY artifact files (no raw repo paths, no escapes)
  5. post-push-delete         — after push(delete_after=True) the local brain dir is gone
  6. remote-serve-is-fileless — connect --remote returns the certified skill while zero local files exist
"""
from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from praxis.brain.artifact import (
    load_artifact,
    package_artifact_in_memory,
    write_artifact,
    MANIFEST_FILE,
)
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract
from praxis.errors import BrainError

from praxis.cloud.store import BlobStore
from praxis.cloud.gateway import gateway_server
from praxis.cloud import client

WS = "ws-partner"
TOKEN = "sealed-brain-token"
SKILL = "team-rule.md"
SKILL_BODY = (
    "# Team Rule\n\n"
    "- Always branch before committing. "
    "[evidence](https://example.com/repo/blob/main/CONTRIBUTING.md#L10)\n"
)


def _tiny_brain(brain_dir: Path):
    """A minimal but real sealed brain: one entity, one claim, one certified skill."""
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
        brain_dir, workspace_id=WS, workspace_name="partner", repositories=[],
        entities=[ent], claims=[claim], relationships=[], skills={SKILL: SKILL_BODY},
    )
    return load_artifact(brain_dir, verify=True)


def _package_bytes():
    """package_artifact_in_memory -> (brain_hash, tar_bytes) — the transport unit."""
    ent = EntityContract(
        id="e1", name="commit-workflow", kind="Process", repository="partner/repo",
        document="CONTRIBUTING.md", chunk="c1", evidence_id="ev1", metadata={},
    )
    claim = ClaimContract(
        id="cl1", subject="developer", predicate="requires", object="branch before committing",
        confidence=1.0, evidence="ev1",
        metadata={"human_readable": "developer requires branch before committing"},
    )
    manifest, tar_bytes = package_artifact_in_memory(
        workspace_id=WS, workspace_name="partner", repositories=[],
        entities=[ent], claims=[claim], relationships=[], skills={SKILL: SKILL_BODY},
    )
    return manifest.brain_hash, tar_bytes


def _tamper_tar_content(tar_bytes: bytes) -> bytes:
    """Extract, mutate a claim byte, re-pack — content changes but manifest.brain_hash does not."""
    src = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz")
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as dst:
        for m in src.getmembers():
            data = src.extractfile(m).read()
            if m.name.endswith("claims.jsonl"):
                data = data.replace(b"branch before committing", b"tampered by an attacker!")
            info = tarfile.TarInfo(name=m.name)
            info.size = len(data)
            info.mtime = 0
            dst.addfile(info, io.BytesIO(data))
    src.close()
    return out.getvalue()


# ── 1. round-trip hash-verify (extends ADR-0003 across the network) ──────────────

def test_round_trip_hash_verify_and_tamper_fails_closed(tmp_path):
    store = BlobStore(tmp_path / "store")
    brain_hash, tar_bytes = _package_bytes()

    with gateway_server(store, TOKEN) as base_url:
        client.push_bytes(tar_bytes, base_url, TOKEN, workspace_id=WS)

        # clean round-trip: pull -> verify() succeeds and brain_hash matches
        pulled = client.pull(WS, base_url, TOKEN, tmp_path / "pulled")
        assert pulled.manifest.brain_hash == brain_hash

        # tampered blob fails closed: the seal is checked on the consumer side
        store.put(brain_hash, _tamper_tar_content(tar_bytes))
        with pytest.raises(BrainError):
            client.pull(WS, base_url, TOKEN, tmp_path / "pulled2")


# ── 2. serving-parity: HTTP gateway == stdio handle_request ──────────────────────

def test_serving_parity_http_matches_stdio(tmp_path):
    brain = _tiny_brain(tmp_path / "brain")
    stdio = BrainMCPServer(brain)
    store = BlobStore(tmp_path / "store")

    with gateway_server(store, TOKEN) as base_url:
        client.push(tmp_path / "brain", base_url, TOKEN, workspace_id=WS, delete_after=False)

        for req in (
            {"jsonrpc": "2.0", "id": 1, "method": "initialize"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "skills", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "skills", "arguments": {"name": SKILL}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
             "params": {"name": "ask", "arguments": {"question": "branch before committing"}}},
        ):
            remote = client.remote_call(base_url, TOKEN, WS, req)
            assert remote == stdio.handle_request(req), req["method"]


# ── 3. auth: missing/invalid bearer -> 401 ───────────────────────────────────────

def test_auth_rejects_missing_and_invalid_bearer(tmp_path):
    store = BlobStore(tmp_path / "store")
    _, tar_bytes = _package_bytes()
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}

    with gateway_server(store, TOKEN) as base_url:
        client.push_bytes(tar_bytes, base_url, TOKEN, workspace_id=WS)

        with pytest.raises(client.CloudError) as e1:
            client.remote_call(base_url, "wrong-token", WS, req)
        assert e1.value.status == 401

        with pytest.raises(client.CloudError) as e2:
            client.remote_call(base_url, None, WS, req)
        assert e2.value.status == 401

        with pytest.raises(client.CloudError) as e3:
            client.push_bytes(tar_bytes, base_url, "wrong-token", workspace_id=WS)
        assert e3.value.status == 401

        # valid token still served
        assert "result" in client.remote_call(base_url, TOKEN, WS, req)


# ── 4. privacy-boundary: push payload is ONLY artifact files ─────────────────────

def test_push_payload_contains_only_artifact_files(tmp_path):
    _tiny_brain(tmp_path / "brain")
    (tmp_path / "brain" / ".git").mkdir()
    (tmp_path / "brain" / ".git" / "config").write_text("secret repo config\n", encoding="utf-8")

    tar_bytes = client.pack_dir(tmp_path / "brain")
    names = tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz").getnames()

    allowed_prefixes = ("claims/", "graph/", "skills/", "decisions/")
    for n in names:
        assert not n.startswith("/"), f"absolute path escapes: {n}"
        assert ".." not in Path(n).parts, f"traversal escapes: {n}"
        assert not n.startswith(".git"), f"raw repo internals leaked: {n}"
        assert n == MANIFEST_FILE or n.startswith(allowed_prefixes), f"non-artifact file: {n}"
    assert MANIFEST_FILE in names
    assert f"skills/{SKILL}" in names


# ── 5. post-push-delete: local brain dir is gone after push ──────────────────────

def test_push_deletes_local_brain_dir(tmp_path):
    brain_dir = tmp_path / "brain"
    _tiny_brain(brain_dir)
    store = BlobStore(tmp_path / "store")

    with gateway_server(store, TOKEN) as base_url:
        brain_hash = client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=True)

    assert not brain_dir.exists(), "brain dir must be securely removed after a confirmed push"
    assert store.has(brain_hash), "gateway must hold the pushed brain"


# ── 6. remote-serve-is-fileless: serve from cloud with zero local files ──────────

def test_remote_serve_is_fileless(tmp_path):
    brain_dir = tmp_path / "brain"
    _tiny_brain(brain_dir)
    store = BlobStore(tmp_path / "store")

    with gateway_server(store, TOKEN) as base_url:
        client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=True)
        assert not brain_dir.exists()

        resp = client.remote_call(
            base_url, TOKEN, WS,
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
             "params": {"name": "skills", "arguments": {"name": SKILL}}},
        )

    payload = json.loads(resp["result"]["content"][0]["text"])
    assert payload["content"] == SKILL_BODY
    assert "[evidence](" in payload["content"]
    assert not brain_dir.exists(), "employee machine never materializes the artifact"
