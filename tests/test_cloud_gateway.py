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

import concurrent.futures
import io
import json
import logging
import socket
import tarfile
import urllib.error
import urllib.request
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
from praxis.cloud import client, gateway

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

        # /health is an unauthenticated liveness probe (no token) — but only /health
        with urllib.request.urlopen(f"{base_url}/health") as r:
            assert r.status == 200 and json.loads(r.read())["status"] == "ok"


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


# ── SSE framing: MCP Streamable HTTP for clients that require text/event-stream ──

def _raw(method, url, *, accept=None, body=None):
    headers = {"Authorization": f"Bearer {TOKEN}"}
    if accept:
        headers["Accept"] = accept
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read()


def test_sse_framing_notification_202_and_get_405(tmp_path):
    brain = _tiny_brain(tmp_path / "brain")
    stdio = BrainMCPServer(brain)
    store = BlobStore(tmp_path / "store")
    call = {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "skills", "arguments": {"name": SKILL}}}

    with gateway_server(store, TOKEN) as base_url:
        client.push(tmp_path / "brain", base_url, TOKEN, workspace_id=WS, delete_after=False)
        mcp = f"{base_url}/mcp?workspace_id={WS}"

        # a client that accepts SSE gets an SSE-framed event; payload == stdio
        status, ctype, raw = _raw("POST", mcp, accept="application/json, text/event-stream",
                                  body=json.dumps(call).encode("utf-8"))
        assert status == 200 and ctype.startswith("text/event-stream"), ctype
        text = raw.decode("utf-8")
        assert text.startswith("data: ") and text.endswith("\n\n")
        assert json.loads(text[len("data: "):].strip()) == stdio.handle_request(call)

        # a notification (no id) is acknowledged with 202 and no body
        note = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        status, _, raw = _raw("POST", mcp, accept="text/event-stream",
                              body=json.dumps(note).encode("utf-8"))
        assert status == 202 and raw == b""

        # GET /mcp (server-initiated stream) is not offered -> 405 per spec
        status, _, _ = _raw("GET", mcp, accept="text/event-stream")
        assert status == 405


# ── fail-fast: the gateway must never boot silently wide-open ─────────────────────

def _clear_auth_env(monkeypatch):
    for var in ("PRAXIS_CLOUD_TOKEN", "PRAXIS_SESSION_SECRET", "PRAXIS_ALLOW_NO_AUTH"):
        monkeypatch.delenv(var, raising=False)


def test_main_refuses_to_boot_without_auth(monkeypatch):
    _clear_auth_env(monkeypatch)
    with pytest.raises(SystemExit) as exc:
        gateway.main()
    msg = str(exc.value)
    assert "PRAXIS_CLOUD_TOKEN" in msg and "PRAXIS_SESSION_SECRET" in msg


def test_main_refuses_even_with_other_env_set(monkeypatch, tmp_path):
    _clear_auth_env(monkeypatch)
    monkeypatch.setenv("PRAXIS_CLOUD_STORE", str(tmp_path / "store"))  # unrelated env present
    with pytest.raises(SystemExit):
        gateway.main()


def test_allow_no_auth_escape_hatch_passes_guard(monkeypatch):
    _clear_auth_env(monkeypatch)
    monkeypatch.setenv("PRAXIS_ALLOW_NO_AUTH", "1")
    gateway._require_auth_configured(None, None)  # must not raise
    # and a configured token also passes without the escape hatch
    monkeypatch.delenv("PRAXIS_ALLOW_NO_AUTH", raising=False)
    gateway._require_auth_configured("a-token", None)
    gateway._require_auth_configured(None, "a-secret")


# ── threading: one slow/blocked request must not freeze the others ───────────────

def test_concurrent_mcp_requests_succeed(tmp_path):
    """Regression net for the cross-thread sqlite FTS conn: 8 simultaneous searches
    must all return identical correct results (fails with ProgrammingError→500 if
    check_same_thread=False is dropped)."""
    _tiny_brain(tmp_path / "brain")
    store = BlobStore(tmp_path / "store")
    req = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
           "params": {"name": "ask", "arguments": {"question": "branch before committing"}}}

    with gateway_server(store, TOKEN) as base_url:
        client.push(tmp_path / "brain", base_url, TOKEN, workspace_id=WS, delete_after=False)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(
                lambda _: client.remote_call(base_url, TOKEN, WS, req), range(8)))
    assert all("result" in r for r in results)
    assert all(r == results[0] for r in results)  # deterministic under concurrency


def test_slow_request_does_not_block_others(tmp_path):
    """A stalled request (headers sent, body withheld) must not block /health —
    the point of ThreadingHTTPServer over the old single-threaded server."""
    store = BlobStore(tmp_path / "store")
    with gateway_server(store, TOKEN) as base_url:
        host_port = base_url.split("//", 1)[1]
        host, port = host_port.split(":")
        stall = socket.create_connection((host, int(port)))
        try:
            # promise a 1 MB body, then send nothing — the handler blocks reading it
            stall.sendall(
                f"POST /push?workspace_id={WS} HTTP/1.1\r\nHost: {host}\r\n"
                f"Authorization: Bearer {TOKEN}\r\nContent-Length: 1048576\r\n\r\n".encode())
            with urllib.request.urlopen(f"{base_url}/health", timeout=5) as r:
                assert r.status == 200 and json.loads(r.read())["status"] == "ok"
        finally:
            stall.close()


# ── decompression-bomb caps ──────────────────────────────────────────────────────

def test_push_over_decompressed_cap_rejected(tmp_path, monkeypatch):
    store = BlobStore(tmp_path / "store")
    brain_hash, tar_bytes = _package_bytes()
    monkeypatch.setenv("PRAXIS_MAX_BRAIN_BYTES", "10")  # below the real tiny brain
    with gateway_server(store, TOKEN) as base_url:
        with pytest.raises(client.CloudError) as e:
            client.push_bytes(tar_bytes, base_url, TOKEN, workspace_id=WS)
        assert e.value.status == 400
        assert not store.has(brain_hash), "a rejected push must not be stored"


def test_member_count_cap_rejected(tmp_path, monkeypatch):
    from praxis.cloud import store as store_mod
    store = BlobStore(tmp_path / "store")
    _, tar_bytes = _package_bytes()  # the tiny brain has several members
    monkeypatch.setattr(store_mod, "MAX_TAR_MEMBERS", 1)
    with gateway_server(store, TOKEN) as base_url:
        with pytest.raises(client.CloudError) as e:
            client.push_bytes(tar_bytes, base_url, TOKEN, workspace_id=WS)
        assert e.value.status == 400


def test_materialize_over_cap_fails_closed(tmp_path, monkeypatch):
    store = BlobStore(tmp_path / "store")
    brain_hash, tar_bytes = _package_bytes()
    store.put(brain_hash, tar_bytes)  # a legitimate blob already at rest
    monkeypatch.setenv("PRAXIS_MAX_BRAIN_BYTES", "10")
    with pytest.raises(BrainError):
        store.materialize(brain_hash)


# ── observability + error hygiene ────────────────────────────────────────────────

def test_500_body_is_generic_and_traceback_logged(tmp_path, caplog):
    store = BlobStore(tmp_path / "store")  # no brain published -> get_ref raises BrainError
    with gateway_server(store, TOKEN) as base_url:
        with caplog.at_level(logging.ERROR, logger="praxis.gateway"):
            status, _, raw = _raw("GET", f"{base_url}/pull?workspace_id={WS}")
    assert status == 500
    assert json.loads(raw) == {"error": "internal server error"}  # no internal leak
    assert "No brain published" not in raw.decode("utf-8")
    assert any(rec.exc_info for rec in caplog.records), "full traceback logged server-side"


def test_access_log_has_no_authorization_header(tmp_path, caplog):
    store = BlobStore(tmp_path / "store")
    _, tar_bytes = _package_bytes()
    with gateway_server(store, TOKEN) as base_url:
        with caplog.at_level(logging.INFO, logger="praxis.gateway"):
            client.push_bytes(tar_bytes, base_url, TOKEN, workspace_id=WS)
    access = [r.getMessage() for r in caplog.records if "/push" in r.getMessage()]
    assert access, "an access line was logged"
    assert all(TOKEN not in m for m in access), "bearer token must never be logged"


# ── rate limiting (per-IP token bucket on the open routes) ───────────────────────

def test_token_bucket_refills_and_is_per_key():
    from praxis.cloud.ratelimit import TokenBucketLimiter
    lim = TokenBucketLimiter(rate_per_sec=1.0, burst=3)
    assert [lim.allow("ip", now=0.0) for _ in range(4)] == [True, True, True, False]
    assert lim.allow("ip", now=1.0) is True   # +1 token after 1s
    assert lim.allow("ip", now=1.0) is False
    assert lim.allow("other", now=1.0) is True  # independent key


def test_gateway_rate_limits_then_429(tmp_path):
    store = BlobStore(tmp_path / "store")
    # tiny bucket, ~no refill within the test window
    with gateway_server(store, TOKEN, rate_per_sec=0.0001, rate_burst=2) as base_url:
        codes = [_raw("GET", f"{base_url}/pull?workspace_id={WS}")[0] for _ in range(5)]
        assert 429 in codes, codes  # burst exhausted -> rate limited
        # /health is exempt even under an exhausted bucket
        with urllib.request.urlopen(f"{base_url}/health") as r:
            assert r.status == 200


# ── S-R9: deletion is gated on a confirmed upload, not on a 200 ──────────────────
# Gate 5 above proves the brain IS removed on a good push. These prove it is NOT
# removed when the round-trip cannot be confirmed — the local copy is the only one.

def test_push_keeps_local_brain_when_returned_hash_is_not_ours(tmp_path, monkeypatch):
    brain_dir = tmp_path / "brain"
    manifest = _tiny_brain(brain_dir).manifest
    store = BlobStore(tmp_path / "store")

    for bad in ("0" * 64, manifest.brain_hash[:12]):  # wrong hash, short hash
        monkeypatch.setattr(client, "push_bytes", lambda *a, **k: bad)
        with gateway_server(store, TOKEN) as base_url:
            with pytest.raises(BrainError, match="hash"):
                client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=True)
        assert (brain_dir / MANIFEST_FILE).exists(), f"{bad[:8]} deleted the local brain"
        assert load_artifact(brain_dir, verify=True).manifest.brain_hash == manifest.brain_hash


def test_push_keeps_local_brain_when_readback_fails(tmp_path):
    """Gateway accepts the push, then cannot serve it back -> nothing is removed."""
    brain_dir = tmp_path / "brain"
    _tiny_brain(brain_dir)
    store = BlobStore(tmp_path / "store")

    with gateway_server(store, TOKEN) as base_url:
        original_put = store.put
        store.put = lambda h, b: None  # accept the upload, store nothing
        try:
            with pytest.raises((BrainError, client.CloudError)):
                client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=True)
        finally:
            store.put = original_put

    assert (brain_dir / MANIFEST_FILE).exists()
    load_artifact(brain_dir, verify=True)


def test_verified_round_trip_reproduces_byte_identical_artifact(tmp_path):
    brain_dir = tmp_path / "brain"
    manifest = _tiny_brain(brain_dir).manifest
    before = {p.relative_to(brain_dir).as_posix(): p.read_bytes()
              for p in sorted(brain_dir.rglob("*")) if p.is_file()}
    store = BlobStore(tmp_path / "store")

    with gateway_server(store, TOKEN) as base_url:
        brain_hash = client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=True)
        assert brain_hash == manifest.brain_hash
        assert not brain_dir.exists()
        pulled = client.pull(WS, base_url, TOKEN, tmp_path / "pulled")

    assert pulled.manifest.brain_hash == manifest.brain_hash  # verify=True inside pull()
    after = {p.relative_to(tmp_path / "pulled").as_posix(): p.read_bytes()
             for p in sorted((tmp_path / "pulled").rglob("*")) if p.is_file()}
    assert after == before, "pulled artifact is not byte-identical to what was pushed"


def test_cloud_error_body_never_echoes_the_bearer_token(monkeypatch):
    """The error body is server-controlled and lands in the user's terminal. A
    gateway that echoes the request — hostile or over-verbose — must not get our
    bearer token printed for it."""
    def _echoing_urlopen(req, *a, **k):
        raise urllib.error.HTTPError(
            req.full_url, 400, "Bad Request", {},
            io.BytesIO(f'{{"error":"rejected {req.headers.get("Authorization")}"}}'.encode()),
        )
    monkeypatch.setattr(urllib.request, "urlopen", _echoing_urlopen)

    with pytest.raises(client.CloudError) as exc:
        client._request("POST", "http://gw.invalid/push", TOKEN, body=b"x")
    assert TOKEN not in str(exc.value), "bearer token echoed back into the error"
    assert "***" in str(exc.value)
