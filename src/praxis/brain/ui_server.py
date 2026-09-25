"""Local web UI — the Grok Bot-style surface over the brain, the bots, and the teammate runs.

One static page (`ui/index.html`) plus JSON/SSE endpoints on 127.0.0.1. No auth: it is
the founder's own machine. Every action that spends money or ships code is a POST that
requires the `X-Praxis` header, which a cross-origin page cannot send without a CORS
preflight we never answer — so a stray tab cannot start a run or push a branch.

    GET  /                       the page
    GET  /api/brain              claims/entities, local models, whether tasks are enabled
    GET  /api/ask?q=&think=&evidence=   SSE: status → answer → (token…) → done
    GET  /api/bots · /api/runs[?bot=] · /api/runs/<id> · /api/routines · /api/connected
    POST /api/do {task, bot}     202 {run}; the run happens in a thread, one per bot at a time
    POST /api/bots {name, job, profiles, color} · /api/bots/<slug>/delete
    POST /api/runs/<id>/approve  push + open the PR (the ADR-0030 --reply step, as a button)
    POST /api/runs/<id>/discard  remove the worktree and branch
    POST /api/routines {bot, task, every} · /api/routines/<id>/delete
"""
from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
from dataclasses import asdict, fields
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from praxis.brain import bot as _bot
from praxis.brain import bots as _bots
from praxis.brain import teammate as _tm
from praxis.brain import watch as _watch

UI_DIR = Path(__file__).parent / "ui"
OLLAMA_TAGS = "http://127.0.0.1:11434/api/tags"
SCHEDULER_TICK_S = 30
CONNECTED_TTL_S = 60


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def local_models() -> List[str]:
    try:
        with urllib.request.urlopen(OLLAMA_TAGS, timeout=2) as resp:
            return sorted(m.get("name", "") for m in json.loads(resp.read()).get("models", []))
    except Exception:  # noqa: BLE001 — no Ollama is a normal state, not an error
        return []


def parse_mcp_list(output: str) -> List[Dict[str, str]]:
    """`claude mcp list` → [{name, status}] with status connected | needs_auth | failed."""
    servers = []
    for line in output.splitlines():
        name, sep, rest = line.partition(": ")
        if not sep or " - " not in rest:
            continue
        tail = rest.rsplit(" - ", 1)[-1]
        status = "connected" if "Connected" in tail else "needs_auth" if "authenticat" in tail.lower() else "failed"
        servers.append({"name": name, "status": status, "personal": name.startswith("claude.ai ")})
    return servers


def repo_slug(worktree: Path) -> str:
    """owner/repo from the worktree's origin, or '' when it is not on GitHub."""
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=worktree, capture_output=True,
                             text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?$", url)
    return m.group(1) if m else ""


class UIState:
    """Everything the handlers need; pure enough to test without sockets."""

    def __init__(self, server, *, repo_path: Optional[Path] = None, runs_log: Optional[Path] = None,
                 model: Optional[str] = None, run_kwargs: Optional[Dict] = None, runner=None,
                 state_dir: Optional[Path] = None, base_branch: str = "main", mcp_list_output: Optional[str] = None):
        self.server = server
        self.repo_path = repo_path
        self.runs_log = runs_log
        self.model = model
        self.run_kwargs = run_kwargs or {}
        self.runner = runner or _tm.run_task
        self.base_branch = base_branch
        self.mcp_list_output = mcp_list_output
        state_dir = Path(state_dir) if state_dir else (runs_log.parent if runs_log else Path.home() / ".praxis")
        self.bots = _bots.BotStore(state_dir / "bots")
        self.routines = _bots.RoutineStore(state_dir / "routines.json")
        self.runs: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._bot_locks: Dict[str, threading.Lock] = {}
        self._connected: Optional[Dict[str, Any]] = None
        self._connected_at = 0.0
        self.watches: Dict[str, Dict[str, Any]] = {}  # bot name → {"started": iso}
        self.transcripts_root: Optional[Path] = None  # tests point this at a temp dir

    # ── brain ──────────────────────────────────────────────────────────────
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
            "base_branch": self.base_branch,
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

    # ── what's connected ───────────────────────────────────────────────────
    def connected(self) -> Dict[str, Any]:
        if self._connected and time.time() - self._connected_at < CONNECTED_TTL_S:
            return self._connected
        output = self.mcp_list_output
        if output is None:
            exe = shutil.which("claude") or "claude"
            try:
                output = subprocess.run([exe, "mcp", "list"], capture_output=True, text=True, encoding="utf-8",
                                        errors="replace", timeout=90).stdout
            except (OSError, subprocess.TimeoutExpired):
                output = ""
        self._connected = {"servers": parse_mcp_list(output), "github_token": bool(os.environ.get("GITHUB_TOKEN")),
                           "models": local_models(), "checked_at": _now()}
        self._connected_at = time.time()
        return self._connected

    # ── runs ───────────────────────────────────────────────────────────────
    def start_run(self, task: str, bot: Optional[str] = None, *, source: str = "praxis bot ui", hops: int = 0) -> Dict[str, Any]:
        if self.repo_path is None:
            raise ValueError("tasks are off: start the UI with --repo-path <clone> to hand work to a bot")
        if not task.strip():
            raise ValueError("empty task")
        bot_obj = None
        if bot:
            bot_obj = self.bots.get(bot)
            if bot_obj is None:
                raise ValueError(f"no bot named {bot!r}")
        run = {"id": uuid.uuid4().hex[:8], "bot": bot_obj.name if bot_obj else "", "task": task.strip(),
               "status": "queued", "queued": _now(), "started": "", "finished": "", "result": None,
               "events": [], "source": source, "hops": hops, "pr_url": "", "learned": [], "handoffs": [],
               "handoff_runs": []}
        with self._lock:
            self.runs[run["id"]] = run
        threading.Thread(target=self._run, args=(run, bot_obj), daemon=True).start()
        return run

    def _run(self, run: Dict[str, Any], bot: Optional[_bots.Bot]) -> None:
        lock = self._bot_locks.setdefault(bot.slug if bot else "_", threading.Lock())
        with lock:  # a bot works one task at a time; different bots work in parallel
            run["status"], run["started"] = "running", _now()
            try:
                kwargs = dict(self.run_kwargs)
                profiles = list(dict.fromkeys([*kwargs.pop("profiles", []), *(bot.profiles if bot else [])]))
                result = self.runner(
                    self.server, run["task"], self.repo_path, source=run["source"], log_path=self.runs_log,
                    profiles=profiles, bot=bot.name if bot else "",
                    brief_prefix=_bots.brief_prefix(bot) if bot else "",
                    extra_rules=_bots.rules_for(self.bots.list()) if bot else "",
                    on_event=lambda e: run["events"].append(e) if e.get("ok") is None else None, **kwargs)
                run["result"] = asdict(result)
                run["status"] = "review" if result.ok and result.commits else ("done" if result.ok else "failed")
                if bot:
                    self._after_bot_run(run, bot, result.report)
            except Exception as exc:  # noqa: BLE001 — a crashed run is reported, not lost
                run["result"] = {"ok": False, "report": f"harness error: {exc}"}
                run["status"] = "failed"
            run["finished"] = _now()

    def _after_bot_run(self, run: Dict[str, Any], bot: _bots.Bot, report: str) -> None:
        notes, handoffs = _bots.parse_report(report)
        fresh = self.bots.get(bot.name) or bot  # re-read: another run may have taught it meanwhile
        run["learned"] = _bots.learn(fresh, notes)
        self.bots.save(fresh)
        run["handoffs"] = [{"bot": b, "task": t} for b, t in handoffs]
        if run["hops"] >= _bots.HANDOFF_MAX_HOPS:
            return
        for name, task in handoffs:
            if self.bots.get(name):
                child = self.start_run(task, bot=name, source=f"hand-off from {bot.name} (run {run['id']})",
                                       hops=run["hops"] + 1)
                run["handoff_runs"].append(child["id"])

    def list_runs(self, bot: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            runs = [r for r in self.runs.values() if not bot or r["bot"] == bot]
        return sorted(runs, key=lambda r: r["queued"], reverse=True)

    def _result_of(self, run: Dict[str, Any]) -> _tm.RunResult:
        names = {f.name for f in fields(_tm.RunResult)}
        return _tm.RunResult(**{k: v for k, v in (run.get("result") or {}).items() if k in names})

    def approve(self, run_id: str) -> Dict[str, Any]:
        run = self.runs.get(run_id)
        if not run or run["status"] != "review":
            raise ValueError("only a run in review can be approved")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise ValueError("Sign in to GitHub so I can open the PR: set GITHUB_TOKEN and restart the UI.")
        result = self._result_of(run)
        slug = repo_slug(Path(result.worktree))
        if not slug:
            raise ValueError("this repo's origin is not on GitHub; push the branch yourself")
        run["pr_url"] = _tm.push_and_open_pr(slug, result, self.base_branch, token)
        run["status"] = "shipped"
        return run

    def discard(self, run_id: str) -> Dict[str, Any]:
        run = self.runs.get(run_id)
        if not run or run["status"] not in ("review", "done", "failed"):
            raise ValueError("only a finished run can be discarded")
        result = self._result_of(run)
        if result.worktree:
            subprocess.run(["git", "worktree", "remove", "--force", result.worktree], cwd=self.repo_path,
                           capture_output=True, text=True)
        if result.branch:
            subprocess.run(["git", "branch", "-D", result.branch], cwd=self.repo_path, capture_output=True, text=True)
        run["status"] = "discarded"
        return run

    # ── catalog + teaching ─────────────────────────────────────────────────
    def catalog(self) -> List[Dict[str, Any]]:
        on_team = {b.slug for b in self.bots.list()}
        return [{**t, "on_team": t["slug"] in on_team} for t in _bots.CATALOG]

    def add_from_template(self, slug: str, *, with_routine: bool = False) -> Dict[str, Any]:
        t = _bots.template(slug)
        if not t:
            raise ValueError(f"no template {slug!r}")
        existing = self.bots.get(t["name"])
        bot = existing or _bots.Bot(name=t["name"], job=t["job"], profiles=list(t["profiles"]), color=t["color"])
        self.bots.save(bot)
        out = {"bot": asdict(bot), "routine": None}
        if with_routine and t.get("routine") and not any(r.bot == bot.name for r in self.routines.list()):
            out["routine"] = asdict(self.routines.add(bot.name, t["routine"]["task"], t["routine"]["every"]))
        return out

    def teach(self, bot: str, name: str, steps: List[str], every: str, *, run_now: bool = False) -> Dict[str, Any]:
        """A playbook the bot repeats: the text form of "show a bot how it's done"."""
        if not self.bots.get(bot):
            raise ValueError(f"no bot named {bot!r}")
        if not name.strip() or not [s for s in steps if s.strip()]:
            raise ValueError("a playbook needs a name and at least one step")
        task = _bots.playbook_task(name.strip(), steps)
        routine = self.routines.add(self.bots.get(bot).name, task, every)
        out = {"routine": asdict(routine), "run": None}
        if run_now:
            out["run"] = self.start_run(task, bot=bot, source=f"playbook {name.strip()} (first run)")
        return out

    # ── teach by watching ──────────────────────────────────────────────────
    def _bot_session_ids(self) -> set:
        """Sessions that were bots working, not the founder — never a playbook source."""
        ids = {(r.get("result") or {}).get("session_id") for r in self.runs.values()}
        if self.runs_log and self.runs_log.exists():
            for line in self.runs_log.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    ids.add(json.loads(line).get("session_id"))
                except (ValueError, AttributeError):
                    continue
        return {i for i in ids if i}

    def sessions(self, limit: int = 15) -> List[Dict[str, Any]]:
        return _watch.list_sessions(limit=limit, exclude_ids=self._bot_session_ids(), root=self.transcripts_root)

    def playbook_from_session(self, session_id: str) -> Dict[str, Any]:
        path = _watch.find_session(session_id, root=self.transcripts_root)
        if not path or session_id in self._bot_session_ids():
            raise ValueError("no such session")
        session = _watch.parse_session(path)
        name, steps = _watch.distill([session])
        return {"name": name, "steps": steps, "sessions": [{"id": session["id"], "project": Path(session["cwd"]).name if session["cwd"] else "",
                                                             "actions": sum(1 for st in session["steps"] if st["kind"] == "action")}]}

    def start_watch(self, bot: str) -> Dict[str, Any]:
        if not self.bots.get(bot):
            raise ValueError(f"no bot named {bot!r}")
        name = self.bots.get(bot).name
        self.watches[name] = {"bot": name, "started": _now()}
        return self.watches[name]

    def stop_watch(self, bot: str) -> Dict[str, Any]:
        name = self.bots.get(bot).name if self.bots.get(bot) else bot
        watch = self.watches.pop(name, None)
        if not watch:
            raise ValueError(f"{name} was not watching")
        since = datetime.datetime.fromisoformat(watch["started"])
        seen = _watch.list_sessions(limit=20, exclude_ids=self._bot_session_ids(), root=self.transcripts_root, modified_since=since)
        parsed = [_watch.parse_session(_watch.find_session(s["id"], root=self.transcripts_root), since=since) for s in seen]
        parsed = [ps for ps in parsed if ps["steps"]]
        parsed.sort(key=lambda ps: ps["started"] or "")
        pb_name, steps = _watch.distill(parsed) if parsed else ("", [])
        return {"bot": name, "started": watch["started"], "stopped": _now(), "name": pb_name, "steps": steps,
                "sessions": [{"id": ps["id"], "project": Path(ps["cwd"]).name if ps["cwd"] else "",
                              "actions": sum(1 for st in ps["steps"] if st["kind"] == "action")} for ps in parsed]}

    # ── routines ───────────────────────────────────────────────────────────
    def add_routine(self, bot: str, task: str, every: str) -> Dict[str, Any]:
        if not self.bots.get(bot):
            raise ValueError(f"no bot named {bot!r}")
        return asdict(self.routines.add(self.bots.get(bot).name, task, every))

    def tick(self) -> List[str]:
        """Start every due routine. Returns the run ids started."""
        started = []
        for routine in self.routines.due():
            try:
                run = self.start_run(routine.task, bot=routine.bot, source=f"routine {routine.id} ({routine.every})")
            except ValueError as exc:
                sys.stderr.write(f"[praxis-bot] routine {routine.id} skipped: {exc}\n")
                self.routines.bump(routine.id, "")
                continue
            self.routines.bump(routine.id, run["id"])
            started.append(run["id"])
        return started

    def start_scheduler(self) -> threading.Thread:
        def loop():
            while True:
                time.sleep(SCHEDULER_TICK_S)
                try:
                    self.tick()
                except Exception as exc:  # noqa: BLE001 — the scheduler must outlive one bad tick
                    sys.stderr.write(f"[praxis-bot] scheduler: {exc}\n")
        thread = threading.Thread(target=loop, daemon=True)
        thread.start()
        return thread


class Handler(BaseHTTPRequestHandler):
    state: UIState  # set by serve()

    def log_message(self, fmt, *args):  # quiet: one line per request is noise on a local UI
        pass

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

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        parts = url.path.strip("/").split("/")
        q = parse_qs(url.query)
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
            self._ask_stream(q)
        elif url.path == "/api/bots":
            self._json([asdict(b) for b in self.state.bots.list()])
        elif url.path == "/api/runs":
            self._json(self.state.list_runs((q.get("bot") or [None])[0]))
        elif parts[:2] == ["api", "runs"] and len(parts) == 3:
            run = self.state.runs.get(parts[2])
            self._json(run) if run else self._json({"error": "no such run"}, 404)
        elif url.path == "/api/routines":
            self._json([asdict(r) for r in self.state.routines.list()])
        elif url.path == "/api/catalog":
            self._json({"categories": list(_bots.CATEGORIES), "bots": self.state.catalog()})
        elif url.path == "/api/sessions":
            self._json(self.state.sessions(int((q.get("limit") or ["15"])[0])))
        elif parts[:2] == ["api", "sessions"] and parts[3:] == ["playbook"]:
            try:
                self._json(self.state.playbook_from_session(parts[2]))
            except ValueError as exc:
                self._json({"error": str(exc)}, 404)
        elif url.path == "/api/watch":
            self._json(list(self.state.watches.values()))
        elif url.path == "/api/connected":
            self._json(self.state.connected())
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
        parts = urlparse(self.path).path.strip("/").split("/")
        try:
            if parts == ["api", "do"]:
                return self._json(self.state.start_run(str(body.get("task", "")), body.get("bot") or None), 202)
            if parts == ["api", "bots"] and body.get("template"):
                return self._json(self.state.add_from_template(str(body["template"]), with_routine=bool(body.get("with_routine"))), 201)
            if parts == ["api", "watch", "start"]:
                return self._json(self.state.start_watch(str(body.get("bot", ""))), 201)
            if parts == ["api", "watch", "stop"]:
                return self._json(self.state.stop_watch(str(body.get("bot", ""))))
            if parts == ["api", "teach"]:
                return self._json(self.state.teach(str(body.get("bot", "")), str(body.get("name", "")),
                                                   [str(x) for x in body.get("steps") or []], str(body.get("every", "weekly")),
                                                   run_now=bool(body.get("run_now"))), 201)
            if parts == ["api", "bots"]:
                bot = _bots.Bot(name=str(body.get("name", "")).strip(), job=str(body.get("job", "")).strip(),
                                profiles=[p for p in body.get("profiles") or [] if p in _tm.PROFILES],
                                color=str(body.get("color") or _bots.COLORS[len(self.state.bots.list()) % len(_bots.COLORS)]))
                if not bot.name or not bot.job:
                    raise ValueError("a bot needs a name and a job")
                existing = self.state.bots.get(bot.name)
                if existing:
                    bot.memory, bot.created = existing.memory, existing.created
                return self._json(asdict(self.state.bots.save(bot)), 201)
            if parts[:2] == ["api", "bots"] and parts[3:] == ["delete"]:
                return self._json({"deleted": self.state.bots.delete(parts[2])})
            if parts[:2] == ["api", "runs"] and parts[3:] == ["approve"]:
                return self._json(self.state.approve(parts[2]))
            if parts[:2] == ["api", "runs"] and parts[3:] == ["discard"]:
                return self._json(self.state.discard(parts[2]))
            if parts == ["api", "routines"]:
                return self._json(self.state.add_routine(str(body.get("bot", "")), str(body.get("task", "")),
                                                         str(body.get("every", "weekly"))), 201)
            if parts[:2] == ["api", "routines"] and parts[3:] == ["delete"]:
                return self._json({"deleted": self.state.routines.remove(parts[2])})
        except ValueError as exc:
            return self._json({"error": str(exc)}, 400)
        except Exception as exc:  # noqa: BLE001 — a push that fails is an answer, not a dead socket
            return self._json({"error": f"{type(exc).__name__}: {exc}"}, 500)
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
    """Serve the UI on 127.0.0.1 until interrupted; routines tick while it runs."""
    Handler.state = UIState(server, **state_kwargs)
    Handler.state.start_scheduler()
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    sys.stderr.write(f"[praxis-bot] ui: http://127.0.0.1:{httpd.server_address[1]}/\n")
    sys.stderr.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
