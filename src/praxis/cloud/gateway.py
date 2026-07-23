"""Stateless MCP serving gateway (ADR-0006), stdlib http.server — zero web deps.

The MCP route reuses `BrainMCPServer.handle_request` VERBATIM, so HTTP results are
byte-identical to the stdio server. Stateless = no session/user DB; a brain is
loaded from the content-addressed blob store (cached by hash) and served behind a
bearer token. FastAPI/Uvicorn were deliberately NOT adopted — stdlib serves the
non-streaming Streamable-HTTP shape a local gateway needs (reuse ladder rung 3).
"""
from __future__ import annotations

import io
import json
import os
import tarfile
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

from praxis.brain.artifact import load_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.cloud.store import BlobStore

MANIFEST_MEMBER = "manifest.json"


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # server-injected: self.server.store / .token / .cache
    def _authed(self) -> bool:
        expected = self.server.token
        if not expected:
            return True
        auth = self.headers.get("Authorization", "")
        return auth == f"Bearer {expected}"

    def _send(self, status: int, body: bytes, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _reject(self):
        self._send(401, b'{"error": "unauthorized"}')

    def _read_body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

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

    def _server_for(self, workspace_id: str) -> BrainMCPServer:
        """Resolve workspace -> hash -> load once (cached by hash), verify seal."""
        brain_hash = self.server.store.get_ref(workspace_id)
        cached = self.server.cache.get(brain_hash)
        if cached is None:
            brain = load_artifact(self.server.store.materialize(brain_hash), verify=True)
            cached = BrainMCPServer(brain)
            self.server.cache[brain_hash] = cached
        return cached

    def do_POST(self):
        if not self._authed():
            return self._reject()
        route = urlparse(self.path).path
        ws = self._workspace()
        try:
            if route == "/push":
                tar_bytes = self._read_body()
                brain_hash = _hash_from_tar(tar_bytes)
                self.server.store.put(brain_hash, tar_bytes)
                self.server.store.set_ref(ws, brain_hash)
                self.server.cache.pop(brain_hash, None)
                return self._send(200, json.dumps({"brain_hash": brain_hash}).encode("utf-8"))
            if route == "/mcp":
                request = json.loads(self._read_body())
                response = self._server_for(ws).handle_request(request)
                if response is None:
                    return self._send_status(202)  # notification — no reply
                if self._accepts_sse():
                    return self._send_sse(response)
                return self._send(200, json.dumps(response).encode("utf-8"))
        except Exception as exc:  # noqa: BLE001 — surface as 500, never crash the gateway
            return self._send(500, json.dumps({"error": str(exc)}).encode("utf-8"))
        self._send(404, b'{"error": "not found"}')

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/health":  # unauthenticated liveness probe for deploy platforms
            return self._send(200, b'{"status": "ok"}')
        if not self._authed():
            return self._reject()
        if route == "/pull":
            try:
                brain_hash = self.server.store.get_ref(self._workspace())
                return self._send(200, self.server.store.get(brain_hash), "application/octet-stream")
            except Exception as exc:  # noqa: BLE001
                return self._send(500, json.dumps({"error": str(exc)}).encode("utf-8"))
        if route == "/mcp":
            # No server-initiated SSE stream offered — spec requires 405 here.
            return self._send(405, b'{"error": "method not allowed"}')
        self._send(404, b'{"error": "not found"}')

    def log_message(self, *args):  # silence stderr access log
        pass


def _hash_from_tar(tar_bytes: bytes) -> str:
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:gz") as tar:
        manifest = json.loads(tar.extractfile(MANIFEST_MEMBER).read())
    return manifest["brainHash"]


def _make_server(store: BlobStore, token, host: str, port: int) -> HTTPServer:
    # ponytail: single-threaded — the cached BrainMCPServer holds a per-thread
    # sqlite (FTS) conn, and single-tenant needs no concurrency. Swap to a worker
    # pool / ASGI (with check_same_thread conns) if throughput matters (post-YC).
    httpd = HTTPServer((host, port), _Handler)
    httpd.store = store
    httpd.token = token
    httpd.cache = {}
    return httpd


@contextmanager
def gateway_server(store: BlobStore, token, host: str = "127.0.0.1", port: int = 0):
    """Run the gateway in a background thread; yield its base_url. For tests + local runs."""
    httpd = _make_server(store, token, host, port)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://{host}:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def main():  # pragma: no cover — `python -m praxis.cloud.gateway`
    store = BlobStore(os.environ.get("PRAXIS_CLOUD_STORE", "./praxis-cloud-store"))
    token = os.environ.get("PRAXIS_CLOUD_TOKEN") or None
    host = os.environ.get("PRAXIS_CLOUD_HOST", "127.0.0.1")
    # Honor Cloud Run's injected $PORT first; fall back to our own var locally.
    port = int(os.environ.get("PORT") or os.environ.get("PRAXIS_CLOUD_PORT", "8899"))
    httpd = _make_server(store, token, host, port)
    print(f"praxis cloud gateway on http://{host}:{port} (auth={'on' if token else 'OFF'})")
    httpd.serve_forever()


if __name__ == "__main__":  # pragma: no cover
    main()
