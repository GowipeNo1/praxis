"""Local web UI for the bot — the Grok-style surface over the local brain and the teammate.

One static page (`ui/index.html`) plus a few JSON/SSE endpoints on 127.0.0.1. No auth:
it is the founder's own machine. The one paid action (`POST /api/do`) requires the
`X-Praxis` header, which a cross-origin page cannot send without a CORS preflight we
never answer — so a stray tab cannot start a run on the subscription.

    GET  /                 the page
    GET  /api/brain        claims/entities counts, local models, whether tasks are enabled
    GET  /api/ask?q=&think=&evidence=   SSE: status → answer → (token…) → done
    POST /api/do {task}    202 {id}; the run happens in a thread
    GET  /api/runs[/id]    run status + result
"""
from __future__ import annotations

import datetime
import json
import sys
import threading
import urllib.request
import uuid
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from praxis.brain import bot as _bot
from praxis.brain import teammate as _tm

UI_DIR = Path(__file__).parent / "ui"
OLLAMA_TAGS = "http://127.0.0.1:11434/api/tags"


def local_models() -> List[str]:
    try:
        with urllib.request.urlopen(OLLAMA_TAGS, timeout=2) as resp:
            return sorted(m.get("name", "") for m in json.loads(resp.read()).get("models", []))
    except Exception:  # noqa: BLE001 — no Ollama is a normal state, not an error
        return []


class UIState:
    """Everything the handlers need; pure enough to test without sockets."""

    def __init__(self, server, *, repo_path: Optional[Path] = None, runs_log: Optional[Path] = None,
                 model: Optional[str] = None, run_kwargs: Optional[Dict] = None, runner=None):
        self.server = server
        self.repo_path = repo_path
        self.runs_log = runs_log
        self.model = model
        self.run_kwargs = run_kwargs or {}
        self.runner = runner or _tm.run_task
        self.runs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def brain_info(self) -> Dict[str, Any]:
        m = self.server._brain.manifest
        return {
            "claims": getattr(m, "claims", 0),
            "entities": getattr(m, "knowledge_nodes", 0),
            "generated_at": str(getattr(m, "generated_at", "") or getattr(m, "generatedAt", "")),
            "models": local_models(),
            "model": self.model,
            "tasks_enabled": self.repo_path is not None,
            "repo_path": str(self.repo_path) if self.repo_path else None,
        }

    def ask(self, question: str, *, evidence: bool = False) -> Dict[str, Any]:
        res = self.server.call_tool("ask", {"question": question})
        found = res.get("evidence") or []
        out = {"question": question, "refused": not found,
               "refusal": _bot.REFUSAL if not found else "",
               "answer": res.get("answer", "") if found else "", "evidence": found}
        if evidence:
            out["sweep"] = self.server.call_tool("search", {"query": question, "limit": 12}).get("results", [])
        return out

    def start_run(self, task: str) -> Dict[str, Any]:
        if self.repo_path is None:
            raise ValueError("tasks are off: start the UI with --repo-path <clone> to hand work to a teammate")
        if not task.strip():
            raise ValueError("empty task")
        run = {"id": uuid.uuid4().hex[:8], "task": task.strip(), "status": "running",
               "started": datetime.datetime.now(datetime.timezone.utc).isoformat(), "result": None}
        with self._lock:
            self.runs[run["id"]] = run
        threading.Thread(target=self._run, args=(run,), daemon=True).start()
        return run

    def _run(self, run: Dict[str, Any]) -> None:
        try:
            result = self.runner(self.server, run["task"], self.repo_path, source="praxis bot ui",
                                 log_path=self.runs_log, **self.run_kwargs)
            run["result"] = asdict(result)
            run["status"] = "done" if result.ok else "failed"
        except Exception as exc:  # noqa: BLE001 — a crashed run is reported, not lost
            run["result"] = {"ok": False, "report": f"harness error: {exc}"}
            run["status"] = "failed"
        run["finished"] = datetime.datetime.now(datetime.timezone.utc).isoformat()

    def list_runs(self) -> List[Dict[str, Any]]:
        with self._lock:
            return sorted(self.runs.values(), key=lambda r: r["started"], reverse=True)


class Handler(BaseHTTPRequestHandler):
    state: UIState  # set by serve()

    def log_message(self, fmt, *args):  # quiet: one line per request is noise on a local UI
        pass

    # ── helpers ────────────────────────────────────────────────────────────
    def _json(self, payload: Any, code: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sse(self, event: str, payload: Any) -> None:
        self.wfile.write(f"event: {event}\ndata: {json.dumps(payload)}\n\n".encode("utf-8"))
        self.wfile.flush()

    # ── routes ─────────────────────────────────────────────────────────────
    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        if url.path == "/":
            body = (UI_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif url.path == "/api/brain":
            self._json(self.state.brain_info())
        elif url.path == "/api/ask":
            self._ask_stream(parse_qs(url.query))
        elif url.path == "/api/runs":
            self._json(self.state.list_runs())
        elif url.path.startswith("/api/runs/"):
            run = self.state.runs.get(url.path.rsplit("/", 1)[-1])
            self._json(run, 200) if run else self._json({"error": "no such run"}, 404)
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self) -> None:  # noqa: N802
        if self.headers.get("X-Praxis") != "1":
            return self._json({"error": "missing X-Praxis header"}, 403)
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        if urlparse(self.path).path == "/api/do":
            try:
                return self._json(self.state.start_run(str(body.get("task", ""))), 202)
            except ValueError as exc:
                return self._json({"error": str(exc)}, 400)
        return self._json({"error": "not found"}, 404)

    def _ask_stream(self, query: Dict[str, List[str]]) -> None:
        question = (query.get("q") or [""])[0].strip()
        think = (query.get("think") or ["0"])[0] == "1"
        evidence = (query.get("evidence") or ["0"])[0] == "1"
        model = (query.get("model") or [self.state.model or ""])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if not question:
            self._sse("error", {"text": "empty question"})
            return self._sse("done", {})
        try:
            self._sse("status", {"text": f"Scanning {self.state.brain_info()['claims']:,} claims"})
            answer = self.state.ask(question, evidence=evidence)
            self._sse("answer", answer)
            if think and model and not answer["refused"]:
                self._sse("status", {"text": f"Thinking with {model}"})
                streamed = False
                for token in _bot.phrase_stream(question, answer["evidence"], model):
                    streamed = True
                    self._sse("token", {"text": token})
                if not streamed:
                    self._sse("status", {"text": f"{model} did not answer; the evidence below stands on its own"})
            self._sse("done", {})
        except (BrokenPipeError, ConnectionResetError):
            pass  # the tab navigated away mid-stream
        except Exception as exc:  # noqa: BLE001 — surface it in the UI rather than a dead stream
            try:
                self._sse("error", {"text": str(exc)})
                self._sse("done", {})
            except OSError:
                pass


def serve(server, *, port: int = 8787, **state_kwargs) -> None:
    """Serve the UI on 127.0.0.1 until interrupted."""
    Handler.state = UIState(server, **state_kwargs)
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    sys.stderr.write(f"[praxis-bot] ui: http://127.0.0.1:{httpd.server_address[1]}/\n")
    sys.stderr.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
