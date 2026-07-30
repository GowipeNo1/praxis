"""Stateless MCP serving gateway (ADR-0006), stdlib http.server — zero web deps.

The MCP route reuses `BrainMCPServer.handle_request` VERBATIM, so HTTP results are
byte-identical to the stdio server. Stateless = no session/user DB; a brain is
loaded from the content-addressed blob store (cached by hash) and served behind a
bearer token. FastAPI/Uvicorn were deliberately NOT adopted — stdlib serves the
non-streaming Streamable-HTTP shape a local gateway needs (reuse ladder rung 3).
"""
from __future__ import annotations

import hmac
import io
import json
import logging
import os
import tarfile
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import urlparse, parse_qs

from praxis.brain.artifact import load_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.cloud.ratelimit import TokenBucketLimiter
from praxis.cloud.store import BlobStore
from praxis.cloud.auth import (
    AuthError, issue_session, verify_session, workspace_id_for,
)

MANIFEST_MEMBER = "manifest.json"
MAX_BODY = 512 * 1024 * 1024  # reject oversized uploads before reading (DoS guard)

log = logging.getLogger("praxis.gateway")


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 30  # socket read timeout — a stalled connection can't hang the server

    # server-injected: self.server.store / .token / .cache
    def _authed(self) -> bool:
        expected = self.server.token
        if not expected:
            return True
        auth = self.headers.get("Authorization", "")
        return hmac.compare_digest(auth, f"Bearer {expected}")  # constant-time

    def _send(self, status: int, body: bytes, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _reject(self):
        self._send(401, b'{"error": "unauthorized"}')

    def _read_body(self) -> bytes:
        # Read once and cache: error paths (401/403) must still consume the body,
        # or HTTP/1.1 keep-alive resets the socket (WinError 10053 on Windows).
        if getattr(self, "_body_cache", None) is None:
            self._body_cache = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        return self._body_cache

    def _accepts_sse(self) -> bool:
        return "text/event-stream" in self.headers.get("Accept", "")

    def _send_sse(self, response: dict):
        """One JSON-RPC message as an SSE event, then close the stream (MCP
        Streamable HTTP: server closes the stream once the response is delivered)."""
        body = f"data: {json.dumps(response)}\n\n".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _send_status(self, code: int):
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _workspace(self) -> str:
        return parse_qs(urlparse(self.path).query).get("workspace_id", [""])[0]

    def _client_key(self) -> str:
        """Rate-limit key = the client IP. Behind a proxy, set PRAXIS_TRUST_XFF to the
        number of trusted hops so we read that many entries from the RIGHT of
        X-Forwarded-For (the left is client-supplied and spoofable). Unset => the direct
        peer, which behind a proxy degrades per-IP fairness to a safe global cap."""
        hops = self.server.trust_xff_hops
        if hops:
            parts = [p.strip() for p in
                     self.headers.get("X-Forwarded-For", "").split(",") if p.strip()]
            if len(parts) >= hops:
                return parts[-hops]
        return self.client_address[0]

    def _rate_ok(self) -> bool:
        lim = self.server.rate_limiter
        return lim is None or lim.allow(self._client_key())

    def _server_for(self, workspace_id: str) -> BrainMCPServer:
        """Resolve workspace -> hash -> load once (cached by hash), verify seal.
        The cache lock also serializes materialize() for a cold hash, so two threads
        never extractall into the same unpack dir concurrently."""
        brain_hash = self.server.store.get_ref(workspace_id)
        with self.server.cache_lock:
            cached = self.server.cache.get(brain_hash)
            if cached is None:
                brain = load_artifact(self.server.store.materialize(brain_hash), verify=True)
                cached = BrainMCPServer(brain)
                self.server.cache[brain_hash] = cached
        return cached

    # ── serving bodies (reused verbatim by both auth modes) ──────────────────
    def _do_push(self, ws: str):
        tar_bytes = self._read_body()
        try:
            # Recompute the hash from the payload's OWN bytes and require it to
            # match the declared manifest — never trust the client-declared key,
            # or one tenant could overwrite another's content-addressed blob.
            brain_hash = _verified_hash_from_tar(tar_bytes)
        except Exception as exc:  # noqa: BLE001 — malformed/mismatched push -> 400
            return self._send(400, json.dumps({"error": f"invalid push: {exc}"}).encode("utf-8"))
        self.server.store.put(brain_hash, tar_bytes)
        self.server.store.set_ref(ws, brain_hash)
        self.server.cache.pop(brain_hash, None)
        self._send(200, json.dumps({"brain_hash": brain_hash}).encode("utf-8"))

    def _do_mcp(self, ws: str, actor: Optional[str] = None):
        request = json.loads(self._read_body())
        # Every member of a workspace is served from one materialized brain, so
        # the authenticated subject is what keeps their sessions apart (ADR-0014).
        response = self._server_for(ws).handle_request(request, actor=actor)
        if response is None:
            return self._send_status(202)  # notification — no reply
        if self._accepts_sse():
            return self._send_sse(response)
        self._send(200, json.dumps(response).encode("utf-8"))

    def _do_pull(self, ws: str):
        brain_hash = self.server.store.get_ref(ws)
        self._send(200, self.server.store.get(brain_hash), "application/octet-stream")

    # ── session mode (ADR-0007): identity + per-workspace ownership authz ────
    def _identity(self) -> dict:
        """Verify the bearer session token -> payload, or raise AuthError (->401)."""
        auth = self.headers.get("Authorization", "")
        token = auth[len("Bearer "):] if auth.startswith("Bearer ") else ""
        return verify_session(self.server.session_secret, token,
                              is_revoked=self.server.authz.is_revoked)

    def _owns(self, ident: dict, ws: str) -> bool:
        return self.server.authz.owns(ident["sub"], ws)

    def _can_read(self, ident: dict, ws: str) -> bool:
        return self.server.authz.can_read(ident["sub"], ws)

    def _auth_github(self):
        """Exchange a GitHub user token for a praxis session token. Open route —
        the GitHub token IS the credential; it is verified, used once, not stored."""
        try:
            github_token = json.loads(self._read_body()).get("github_token", "")
            ident = self.server.github_resolver(github_token)
        except AuthError as exc:
            return self._send(401, json.dumps({"error": str(exc)}).encode("utf-8"))
        except Exception:  # noqa: BLE001 — any resolver/parse failure is an auth failure
            return self._send(401, b'{"error": "github auth failed"}')
        session = issue_session(self.server.session_secret,
                                github_id=ident["id"], login=ident["login"])
        self._send(200, json.dumps({"session_token": session,
                                    "login": ident["login"], "github_id": ident["id"]}).encode("utf-8"))

    def _provision_workspace(self, ident: dict):
        """Namespace the workspace under the CALLER's own login (so no one can
        provision under another identity), record ownership, idempotent."""
        try:
            name = json.loads(self._read_body() or b"{}").get("name")
            ws = workspace_id_for(ident["login"], name)
        except AuthError as exc:
            return self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"))
        ws, created = self.server.authz.provision(ws, ident["sub"])
        self._send(200, json.dumps({"workspace_id": ws, "created": created}).encode("utf-8"))

    def _member_target(self, ident: dict):
        """`{workspace_id, github_id|login}` -> (ws, github_id), or None once the
        403 has been sent. Ownership is checked BEFORE the login lookup, so a
        stranger cannot make the gateway call GitHub on their behalf."""
        payload = json.loads(self._read_body() or b"{}")
        ws = payload.get("workspace_id", "")
        if not self._owns(ident, ws):  # membership is owner-administered, S-M2
            self._send(403, b'{"error": "forbidden"}')
            return None
        member_id = payload.get("github_id")
        if member_id is None:
            login = payload.get("login")
            if not login:
                raise ValueError("github_id or login required")
            member_id = self.server.login_resolver(login)
        return ws, str(member_id)

    def _add_member(self, ident: dict):
        """Owner grants read access to another GitHub user (by id or login)."""
        try:
            target = self._member_target(ident)
        except AuthError as exc:
            return self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"))
        except Exception as exc:  # noqa: BLE001 — malformed member request -> 400
            return self._send(400, json.dumps({"error": f"invalid member request: {exc}"}).encode("utf-8"))
        if target is None:
            return  # forbidden, already answered
        ws, member_id = target
        added = self.server.authz.add_member(ws, member_id)
        self._send(200, json.dumps({"workspace_id": ws, "github_id": member_id,
                                    "added": added}).encode("utf-8"))

    def _remove_member(self, ident: dict):
        """Owner withdraws read access. `can_read` is evaluated per request, so the
        removed member's very next /pull or /mcp is 403 — no session flush needed."""
        try:
            target = self._member_target(ident)
        except AuthError as exc:
            return self._send(400, json.dumps({"error": str(exc)}).encode("utf-8"))
        except Exception as exc:  # noqa: BLE001 — malformed member request -> 400
            return self._send(400, json.dumps({"error": f"invalid member request: {exc}"}).encode("utf-8"))
        if target is None:
            return  # forbidden, already answered
        ws, member_id = target
        removed = self.server.authz.remove_member(ws, member_id)
        self._send(200, json.dumps({"workspace_id": ws, "github_id": member_id,
                                    "removed": removed}).encode("utf-8"))

    def _list_members(self, ident: dict):
        """Owner-only: who currently has read access, plus the owner themselves."""
        ws = self._workspace()
        if not self._owns(ident, ws):
            return self._send(403, b'{"error": "forbidden"}')
        self._send(200, json.dumps({
            "workspace_id": ws,
            "owner": self.server.authz.owner_of(ws),
            "members": self.server.authz.list_members(ws),
        }).encode("utf-8"))

    def do_POST(self):
        if int(self.headers.get("Content-Length", 0)) > MAX_BODY:
            return self._send(413, b'{"error": "payload too large"}')
        self._read_body()  # drain the request body even on error paths (keep-alive safety)
        if not self._rate_ok():
            return self._send(429, b'{"error": "rate limited"}')
        route = urlparse(self.path).path
        if self.server.session_secret:
            return self._post_session(route)
        # shared-token / open mode (ADR-0006, single operator) — unchanged
        if not self._authed():
            return self._reject()
        ws = self._workspace()
        try:
            if route == "/push":
                return self._do_push(ws)
            if route == "/mcp":
                return self._do_mcp(ws)
        except Exception:  # noqa: BLE001 — log full trace server-side, generic body to client
            log.exception("unhandled error on %s %s", self.command, self.path)
            return self._send(500, b'{"error": "internal server error"}')
        self._send(404, b'{"error": "not found"}')

    def _post_session(self, route: str):
        if route == "/auth/github":
            return self._auth_github()
        try:
            ident = self._identity()
        except AuthError as exc:
            return self._send(401, json.dumps({"error": str(exc)}).encode("utf-8"))
        if route == "/workspace":
            return self._provision_workspace(ident)
        if route == "/workspace/members":
            return self._add_member(ident)  # authorizes owner-only internally
        ws = self._workspace()
        # write (/push) stays owner-only; read (/mcp) allows shared members.
        allowed = self._owns(ident, ws) if route == "/push" else self._can_read(ident, ws)
        if not allowed:
            return self._send(403, b'{"error": "forbidden"}')
        try:
            if route == "/push":
                return self._do_push(ws)
            if route == "/mcp":
                return self._do_mcp(ws, actor=ident["sub"])
        except Exception:  # noqa: BLE001 — log full trace server-side, generic body to client
            log.exception("unhandled error on %s %s", self.command, self.path)
            return self._send(500, b'{"error": "internal server error"}')
        self._send(404, b'{"error": "not found"}')

    def do_DELETE(self):
        if int(self.headers.get("Content-Length", 0)) > MAX_BODY:
            return self._send(413, b'{"error": "payload too large"}')
        self._read_body()  # drain even on error paths (keep-alive safety)
        if not self._rate_ok():
            return self._send(429, b'{"error": "rate limited"}')
        # Membership only exists in session mode; shared-token mode has no identities.
        if urlparse(self.path).path != "/workspace/members" or not self.server.session_secret:
            return self._send(404, b'{"error": "not found"}')
        try:
            ident = self._identity()
        except AuthError as exc:
            return self._send(401, json.dumps({"error": str(exc)}).encode("utf-8"))
        try:
            return self._remove_member(ident)
        except Exception:  # noqa: BLE001 — log full trace server-side, generic body to client
            log.exception("unhandled error on %s %s", self.command, self.path)
            return self._send(500, b'{"error": "internal server error"}')

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/health":  # unauthenticated liveness probe — exempt from rate limiting
            return self._send(200, b'{"status": "ok"}')
        if not self._rate_ok():
            return self._send(429, b'{"error": "rate limited"}')
        if route == "/workspace/members":
            if not self.server.session_secret:
                return self._send(404, b'{"error": "not found"}')
            try:
                ident = self._identity()
            except AuthError as exc:
                return self._send(401, json.dumps({"error": str(exc)}).encode("utf-8"))
            return self._list_members(ident)
        if route == "/mcp":
            # No server-initiated SSE stream offered — spec requires 405 here.
            return self._send(405, b'{"error": "method not allowed"}')
        if route != "/pull":
            return self._send(404, b'{"error": "not found"}')

        if self.server.session_secret:
            try:
                ident = self._identity()
            except AuthError as exc:
                return self._send(401, json.dumps({"error": str(exc)}).encode("utf-8"))
            if not self._can_read(ident, self._workspace()):  # members may pull too
                return self._send(403, b'{"error": "forbidden"}')
        elif not self._authed():
            return self._reject()
        try:
            return self._do_pull(self._workspace())
        except Exception:  # noqa: BLE001 — log full trace server-side, generic body to client
            log.exception("unhandled error on %s %s", self.command, self.path)
            return self._send(500, b'{"error": "internal server error"}')

    def handle_one_request(self):
        self._t0 = time.monotonic()
        super().handle_one_request()

    def log_request(self, code="-", size="-"):
        # Access line: method, path, status, duration. Never the Authorization header
        # or the body — self.path may carry workspace_id (an identifier, not a secret).
        code = code.value if hasattr(code, "value") else code
        dt = time.monotonic() - getattr(self, "_t0", time.monotonic())
        log.info("%s %s -> %s %.3fs", self.command, self.path, code, dt)

    def log_message(self, fmt, *args):  # route stray log_error output through logging
        log.warning(fmt, *args)


def _verified_hash_from_tar(tar_bytes: bytes) -> str:
    """Recompute the artifact hash from the tar's non-manifest members and require
    it to equal the declared manifest.brainHash. A mismatch (or missing manifest)
    raises — so a tenant cannot store bytes under someone else's hash (ADR-0007)."""
    from praxis.brain.artifact import _compute_hash
    from praxis.cloud.store import MAX_TAR_MEMBERS, max_brain_bytes

    files: dict[str, bytes] = {}
    declared = None
    total = members = 0
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tar:
        for m in tar:  # lazy: abort mid-stream so a bomb never fully decompresses
            if not m.isfile():
                continue
            members += 1
            total += m.size
            if total > max_brain_bytes() or members > MAX_TAR_MEMBERS:
                raise ValueError("push payload exceeds decompressed size/member cap")
            data = tar.extractfile(m).read()
            if m.name == MANIFEST_MEMBER:
                declared = json.loads(data)["brainHash"]
            else:
                files[m.name] = data
    if declared is None:
        raise ValueError("push payload has no manifest")
    if _compute_hash(files) != declared:
        raise ValueError("declared brain_hash does not match payload content")
    return declared


def _make_server(store: BlobStore, token, host: str, port: int,
                 *, session_secret=None, authz=None, github_resolver=None,
                 login_resolver=None, rate_per_sec=None, rate_burst=None,
                 trust_xff_hops=0) -> ThreadingHTTPServer:
    # Threaded so one slow request (notably the unauthenticated /auth/github outbound
    # GitHub call, 15s timeout) can't freeze every other tenant. Thread-safety rests on:
    # FTS conn is check_same_thread=False + lock-guarded (read-only after build);
    # cache population + materialize are cache_lock-guarded; AuthStore writes are locked
    # and atomic (os.replace). ponytail: unbounded thread pool — Cloud Run caps per-instance
    # concurrency upstream; add a request semaphore only if that ceiling stops holding.
    httpd = ThreadingHTTPServer((host, port), _Handler)
    httpd.store = store
    httpd.token = token
    httpd.cache = {}
    httpd.cache_lock = threading.Lock()
    # ADR-0007 per-user auth: set session_secret to switch from shared-token to
    # session mode (identity + per-workspace ownership authz). None => ADR-0006.
    httpd.session_secret = session_secret
    httpd.authz = authz
    httpd.github_resolver = github_resolver
    httpd.login_resolver = login_resolver
    # Off unless a positive rate is passed — the embedding/test API stays limiter-free;
    # main() supplies production defaults from env (secure-by-default there).
    httpd.rate_limiter = (TokenBucketLimiter(rate_per_sec, rate_burst)
                          if rate_per_sec and rate_per_sec > 0 else None)
    httpd.trust_xff_hops = trust_xff_hops
    return httpd


@contextmanager
def gateway_server(store: BlobStore, token, host: str = "127.0.0.1", port: int = 0,
                   *, session_secret=None, authz=None, github_resolver=None,
                   login_resolver=None, rate_per_sec=None, rate_burst=None,
                   trust_xff_hops=0):
    """Run the gateway in a background thread; yield its base_url. For tests + local runs."""
    httpd = _make_server(store, token, host, port, session_secret=session_secret,
                         authz=authz, github_resolver=github_resolver,
                         login_resolver=login_resolver, rate_per_sec=rate_per_sec,
                         rate_burst=rate_burst, trust_xff_hops=trust_xff_hops)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _require_auth_configured(token, session_secret) -> None:
    """Fail-closed at boot: an operator who forgets both credentials must NOT get a
    silently wide-open gateway. PRAXIS_ALLOW_NO_AUTH=1 is the explicit local-dev escape."""
    if not (token or session_secret) and os.environ.get("PRAXIS_ALLOW_NO_AUTH") != "1":
        raise SystemExit(
            "refusing to start with no auth: set PRAXIS_CLOUD_TOKEN or "
            "PRAXIS_SESSION_SECRET (or PRAXIS_ALLOW_NO_AUTH=1 for local dev)")


def main():  # pragma: no cover — `python -m praxis.cloud.gateway`
    store = BlobStore(os.environ.get("PRAXIS_CLOUD_STORE", "./praxis-cloud-store"))
    token = os.environ.get("PRAXIS_CLOUD_TOKEN") or None
    host = os.environ.get("PRAXIS_CLOUD_HOST", "127.0.0.1")
    # Honor Cloud Run's injected $PORT first; fall back to our own var locally.
    port = int(os.environ.get("PORT") or os.environ.get("PRAXIS_CLOUD_PORT", "8899"))
    # ADR-0007: PRAXIS_SESSION_SECRET (env/Secret Manager, never in-repo) enables
    # per-user GitHub auth + workspace ownership. Absent => ADR-0006 shared token.
    session_secret = os.environ.get("PRAXIS_SESSION_SECRET") or None
    _require_auth_configured(token, session_secret)
    # Rate limiting ON by default in production (per-IP token bucket); set
    # PRAXIS_RATE_PER_SEC=0 to disable. PRAXIS_TRUST_XFF = trusted proxy hops.
    kwargs = {
        "rate_per_sec": float(os.environ.get("PRAXIS_RATE_PER_SEC", "10")),
        "rate_burst": float(os.environ.get("PRAXIS_RATE_BURST", "60")),
        "trust_xff_hops": int(os.environ.get("PRAXIS_TRUST_XFF", "0")),
    }
    if session_secret:
        from praxis.cloud.store import AuthStore
        from praxis.cloud.auth import resolve_github_identity, resolve_github_login
        kwargs.update({"session_secret": session_secret, "authz": AuthStore(store.root),
                       "github_resolver": resolve_github_identity,
                       "login_resolver": resolve_github_login})
    httpd = _make_server(store, token, host, port, **kwargs)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    mode = "per-user" if session_secret else ("shared-token" if token else "OFF")
    log.info("praxis cloud gateway on http://%s:%s (auth=%s)", host, port, mode)
    httpd.serve_forever()


if __name__ == "__main__":  # pragma: no cover
    main()
