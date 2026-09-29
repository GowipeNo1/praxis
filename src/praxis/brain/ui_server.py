"""Local web UI — the Grok Bot-style surface over the brain, the bots, and the teammate runs.

One static page (`ui/index.html`) plus JSON/SSE endpoints on 127.0.0.1. No auth: it is
the founder's own machine, so the guards are about other web pages, not other people:
- every request must name this server in `Host` (127.0.0.1, localhost or [::1] on its own
  port). A DNS-rebound page is same-origin with us but still sends its own hostname, so it
  gets 403 on every GET and POST;
- every POST needs the `X-Praxis` header (a cross-origin page cannot send it without a CORS
  preflight we never answer) and, when the browser sends `Origin`, our own loopback origin;
- a browser fetch of /api/* from another site (`Sec-Fetch-Site`) gets 403, so an <img> tag
  cannot drive a GET, and no response may be framed, so no page can clickjack the buttons.

Money: at most `max_concurrent` runs at once, none once today's spend on runs this UI
started reaches `daily_cap_usd`, none while the subscription is at its usage limit, no
routine while the founder has paused them, and a hand-off is a *proposed* run the founder
starts — a report never starts one. Today's spend is an append-only ledger,
`<state_dir>/spend.jsonl`, where a run whose cost is unknown counts as its whole budget.
Runs persist to `<state_dir>/runs.json`; whatever was queued or running when the UI stopped
comes back `interrupted`, its branch kept for Discard. One UI per state dir (`ui.lock`),
whatever its port: two would each hold their own cap, overwrite each other's runs and fire
the same routines. Approve runs `--gate` first — by default, in a repo that carries it and
a `.venv`, the faithfulness suite (ADR-0001) — and a red gate pushes nothing, nor does one
that changed the git config, ~/.ssh/config, or the branch or history the push reads. Shipping never
removes a worktree that holds files held back as secret-looking.

    GET  /                       the page
    GET  /api/brain              claims/entities, local models, whether tasks are enabled
    GET  /api/ask?q=&think=&evidence=   SSE: status → answer → (token…) → done
    GET  /api/bots · /api/routines · /api/connected · /api/catalog
    GET  /api/runs[?bot=&events=0] · /api/runs/<id>   events=0 leaves each run's feed out; /api/runs/<id> has it
    GET  /api/spend              today_usd, by_bot, daily_cap_usd, max_concurrent, running, routines_paused, paused_until
    GET  /api/sessions[?limit=] · /api/sessions/<id>/playbook · /api/watch   the founder's Claude Code sessions
    POST /api/do {task, bot}     202 {run}; the run happens in a thread, one per bot at a time
    POST /api/bots {name, job, profiles, color, ships?} · {template, with_routine}  (with_routine schedules paid runs)
    POST /api/bots/<slug>/delete · /api/bots/<slug>/forget {note}
    POST /api/runs/<id>/approve {force?}  push + open the PR (after the gate), or keep it local for a bot that does not ship
    POST /api/runs/<id>/discard · /cancel · /start · /dismiss   (409 while an approve or discard is in flight)
    POST /api/routines {bot, task, every} · /api/routines/<id>/delete · /api/routines/pause {paused}
    POST /api/watch/start {bot} · /api/watch/stop {bot}   the steps done in between → a playbook to edit
    POST /api/teach {bot, name, steps, every, run_now?}   a routine; run_now also starts a paid run now
"""
from __future__ import annotations

import contextlib
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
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
MAX_BODY = 1_048_576
MAX_EVENTS = 200            # per run: the live feed, not an archive (teammate_runs.jsonl keeps the full record)
MAX_RUNS_KEPT = 200         # finished runs beyond this are dropped, oldest first (ponytail: paginate /api/runs if it bites)
HANDOFFS_PER_RUN = 3
USAGE_LIMIT_RETRY_S = 3600
GATE_TIMEOUT_S = 1800
SESSIONS_MAX = 50
LOOPBACK = ("127.0.0.1", "localhost", "[::1]")
FAITHFULNESS_SUITE = "tests/test_conversation_faithfulness.py"  # ADR-0001: a repo carrying it is gated on it by default
ACTIVE = ("proposed", "queued", "running", "review")  # waiting on the founder or working: never pruned
DISCARDABLE = ("review", "done", "failed", "cancelled", "interrupted", "kept")


class PushedNoPR(RuntimeError):
    """The branch reached origin but GitHub did not open the PR — never 'nothing left this machine'."""


class Busy(ValueError):
    """An approve or discard for this run is in flight: a second click is told so (409), never 'nothing happened'."""


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def _copy(obj: Any) -> Any:
    """A snapshot taken under the lock, so a response never serialises a run mid-update."""
    return json.loads(json.dumps(obj))


def _local_day(iso: Any) -> Optional[datetime.date]:
    try:
        return datetime.datetime.fromisoformat(iso).astimezone().date()
    except (TypeError, ValueError):
        return None


def _is_bot_cwd(cwd: str) -> bool:
    """One of run_task's worktrees (its exact folder shape): the founder's own praxis-… worktree is the founder's work."""
    return bool(_watch.BOT_WORKTREE_RE.search((cwd or "").replace("\\", "/").lower()))


def _prunable(run: Dict[str, Any], today: datetime.date) -> bool:
    """Safe to drop from runs.json: nothing waits on the founder, nothing of it is left on disk (a stopped or failed
    run that still holds a branch keeps its Discard), and it did not finish today (it may still be on screen).
    Spend lives in its own ledger, so pruning never hands any of it back."""
    res = run.get("result") or {}
    on_disk = run["status"] not in ("shipped", "discarded", "dismissed") and (res.get("worktree") or res.get("branch"))
    return run["status"] not in ACTIVE and not on_disk and _local_day(run.get("finished")) != today


def _state_dir(state_dir: Optional[Path], runs_log: Optional[Path]) -> Path:
    return Path(state_dir) if state_dir else (Path(runs_log).parent if runs_log else Path.home() / ".praxis")


def _lock_state_dir(state_dir: Path):
    """One UI per state dir, whatever its port. Two would each count only their own runs against the daily cap,
    overwrite each other's runs.json and fire the same routines. Held until the returned file is closed or the
    process exits (the OS drops the lock with it)."""
    state_dir.mkdir(parents=True, exist_ok=True)
    fh = open(state_dir / "ui.lock", "a+b")  # noqa: SIM115 — held for the UI's lifetime
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        raise SystemExit(f"[praxis-bot] another `praxis bot ui` is already running on {state_dir}: use that one, "
                         "or stop it first.") from None
    return fh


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


def repo_slug(repo: Path) -> str:
    """owner/repo from the repo's origin, or '' when it is not on GitHub. Asked of the repo, never of a run's
    worktree, whose `.git` the run could point anywhere."""
    try:
        url = subprocess.run([_tm._git_exe(), "remote", "get-url", "origin"], cwd=repo, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?$", url)
    return m.group(1) if m else ""


class UIState:
    """Everything the handlers need; pure enough to test without sockets."""

    def __init__(self, server, *, repo_path: Optional[Path] = None, runs_log: Optional[Path] = None,
                 model: Optional[str] = None, run_kwargs: Optional[Dict] = None, runner=None,
                 state_dir: Optional[Path] = None, base_branch: str = "main", mcp_list_output: Optional[str] = None,
                 daily_cap_usd: float = 20.0, max_concurrent: int = 2, gate_cmd: Optional[str] = None,
                 run_model: Optional[str] = None, routines_paused: bool = False):
        self.server = server
        self.repo_path = repo_path
        self.runs_log = runs_log
        self.model = model
        self.run_kwargs = run_kwargs or {}
        self.runner = runner or _tm.run_task
        self.base_branch = base_branch
        self.mcp_list_output = mcp_list_output
        self.daily_cap_usd = float(daily_cap_usd)
        self.max_concurrent = max(1, int(max_concurrent))
        self.run_model = run_model  # Claude Code's --model for runs (`model` above is the local Ollama one)
        venv = Path(repo_path or ".") / ".venv"
        python = next((p for p in (venv / "Scripts" / "python.exe", venv / "bin" / "python") if p.is_file()), None)
        if gate_cmd is None and repo_path is not None and python and (Path(repo_path) / FAITHFULNESS_SUITE).is_file():
            # A repo that carries the faithfulness suite gets it as a default tripwire before any push (ADR-0001,
            # ADR-0030 A8): it catches accidental breakage, not a bot bent on passing it, since it runs the branch's
            # own code; the founder's review of the diff is the real gate. `--gate ""` opts out. The repo's own .venv runs it; _gate puts the worktree's src first on
            # PYTHONPATH, so it is the run's branch that is tested, not the main checkout. -P: the worktree root is
            # not on sys.path, so a pytest.py the run committed there never runs in pytest's place.
            gate_cmd = f'"{python}" -P -m pytest {FAITHFULNESS_SUITE} -q'
        self.gate_cmd = gate_cmd
        state_dir = _state_dir(state_dir, runs_log)
        self._pause_flag = state_dir / "routines.paused"  # the founder's "pause all routines", kept across restarts
        self.routines_paused = bool(routines_paused) or self._pause_flag.exists()
        self.bots = _bots.BotStore(state_dir / "bots")
        self.routines = _bots.RoutineStore(state_dir / "routines.json")
        self.runs_path = state_dir / "runs.json"
        self._lock = threading.RLock()
        self._slots = threading.BoundedSemaphore(self.max_concurrent)
        self._bot_locks: Dict[str, threading.Lock] = {}
        self._cancels: Dict[str, threading.Event] = {}
        self._busy: set = set()  # run ids with an approve or discard in flight
        self._paused_until = 0.0  # routines wait out the subscription's usage limit
        self._connected: Optional[Dict[str, Any]] = None
        self._connected_at = 0.0
        self._connected_lock = threading.Lock()
        self.watches: Dict[str, Dict[str, Any]] = {}  # bot name → {"started": iso}
        self.transcripts_root: Optional[Path] = None  # tests point this at a temp dir
        self.spend_path = state_dir / "spend.jsonl"
        self._spend = self._load_spend()
        self.runs: Dict[str, Dict[str, Any]] = self._load_runs()
        self._save_runs()  # `interrupted` is on disk at once: a second restart never counts a cut-short run twice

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
        with self._connected_lock:  # single flight: callers wait for one `claude mcp list`, never spawn their own
            if self._connected and time.time() - self._connected_at < CONNECTED_TTL_S:
                return self._connected
            output = self.mcp_list_output
            if output is None:
                exe = _tm.which("claude")  # never a claude.cmd in the current directory
                try:
                    output = "" if not exe else subprocess.run([exe, "mcp", "list"], capture_output=True, text=True, encoding="utf-8",
                                            errors="replace", timeout=90).stdout
                except (OSError, subprocess.TimeoutExpired):
                    output = ""
            self._connected = {"servers": parse_mcp_list(output), "github_token": bool(os.environ.get("GITHUB_TOKEN")),
                               "models": local_models(), "checked_at": _now()}
            self._connected_at = time.time()
            return self._connected

    # ── runs: persistence ──────────────────────────────────────────────────
    def _load_runs(self) -> Dict[str, Dict[str, Any]]:
        """runs.json → runs. What was queued or running when the UI stopped is `interrupted`, never silently gone."""
        try:
            saved = json.loads(self.runs_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as exc:
            aside = self.runs_path.with_name(self.runs_path.name + ".corrupt")
            sys.stderr.write(f"[praxis-bot] {self.runs_path} is unreadable ({exc}); moving it to {aside.name}\n")
            with contextlib.suppress(OSError):
                os.replace(self.runs_path, aside)
            return {}
        runs = {}
        for run in saved if isinstance(saved, list) else []:
            if isinstance(run, dict) and run.get("id"):
                run.setdefault("after_error", "")
                if run.get("status") == "running":  # claude may have been working: what it spent is unknown
                    self._record_spend(run, self._budget())
                    if run.get("result"):
                        run["result"]["report"] = "The UI stopped while this ran. Its branch is kept until you discard it."
                if run.get("status") in ("queued", "running"):
                    run["status"], run["finished"] = "interrupted", run.get("finished") or _now()
                runs[run["id"]] = run
        return runs

    # ── spend: a ledger, never runs.json ───────────────────────────────────
    def _budget(self) -> float:
        return float(self.run_kwargs.get("budget_usd", _tm.run_headless.__kwdefaults__["budget_usd"]))

    def _load_spend(self) -> List[tuple]:
        """Today's rows of `spend.jsonl` as (day, bot, usd). A torn line is skipped; the rest still count."""
        today, rows = datetime.date.today(), []
        try:
            lines = self.spend_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return rows
        for line in lines:
            try:
                row = json.loads(line)
                day, bot, usd = _local_day(row["at"]), str(row.get("bot") or ""), float(row["usd"])
            except (ValueError, KeyError, TypeError, AttributeError):
                continue
            if day is not None and day >= today:
                rows.append((day, bot, usd))
        return rows

    def _record_spend(self, run: Dict[str, Any], usd: float) -> None:
        """One append per run that reached the runner. Pruning runs.json, or moving an unreadable one aside, never
        hands the daily cap back."""
        row = {"at": _now(), "run": run["id"], "bot": run["bot"], "usd": round(float(usd), 4)}
        with self._lock:
            self._spend.append((datetime.date.today(), row["bot"], row["usd"]))
            try:
                self.spend_path.parent.mkdir(parents=True, exist_ok=True)
                with self.spend_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
            except OSError as exc:  # this UI still counts it; after a restart it would not
                sys.stderr.write(f"[praxis-bot] could not record ${row['usd']:.2f} for run {run['id']} in "
                                 f"{self.spend_path}: {exc}\n")

    def _save_runs(self) -> None:
        with self._lock:  # one writer at a time; a temp file + replace, so a crash never leaves half a file
            extra = len(self.runs) - MAX_RUNS_KEPT
            if extra > 0:
                today = datetime.date.today()
                for old in sorted((r for r in self.runs.values() if _prunable(r, today)), key=lambda r: r["queued"])[:extra]:
                    self.runs.pop(old["id"], None)
                    self._cancels.pop(old["id"], None)
            try:
                self.runs_path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self.runs_path.with_name(self.runs_path.name + ".tmp")
                tmp.write_text(json.dumps(list(self.runs.values())), encoding="utf-8")
                os.replace(tmp, self.runs_path)
            except OSError as exc:
                sys.stderr.write(f"[praxis-bot] could not save runs: {exc}\n")

    def _set(self, run: Dict[str, Any], **changes) -> None:
        with self._lock:
            run.update(changes)
        self._save_runs()

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            run = self.runs.get(run_id)
            return _copy({**run, "busy": run_id in self._busy}) if run else None  # busy: a reloaded tab holds its buttons

    def list_runs(self, bot: Optional[str] = None, *, events: bool = True) -> List[Dict[str, Any]]:
        """Newest first. `events=False` leaves each run's feed out: the list stays small; /api/runs/<id> has it."""
        with self._lock:
            runs = _copy([{**{k: v for k, v in r.items() if events or k != "events"}, "busy": r["id"] in self._busy}
                          for r in self.runs.values() if not bot or r["bot"] == bot])
        return sorted(runs, key=lambda r: r["queued"], reverse=True)

    # ── runs: lifecycle ────────────────────────────────────────────────────
    def _check_startable(self, task: str, bot: Optional[str]) -> Optional[_bots.Bot]:
        if self.repo_path is None:
            raise ValueError("tasks are off: start the UI with --repo-path <clone> to hand work to a bot")
        if not task.strip():
            raise ValueError("empty task")
        if not bot:
            return None
        found = self.bots.get(bot)
        if found is None:
            raise ValueError(f"no bot named {bot!r}")
        return found

    def _new_run(self, task: str, bot: Optional[_bots.Bot], *, status: str, source: str, hops: int = 0,
                 proposed_by: str = "", run_id: Optional[str] = None, routine: str = "") -> Dict[str, Any]:
        run = {"id": run_id or uuid.uuid4().hex[:8], "bot": bot.name if bot else "", "task": task.strip(),
               "status": status, "queued": _now(), "started": "", "finished": "", "result": None,
               "events": [], "source": source, "hops": hops, "pr_url": "", "learned": [], "handoffs": [],
               "handoff_runs": [], "ships": bool(getattr(bot, "ships", True)), "proposed_by": proposed_by,
               "error_kind": "", "routine": routine, "diffstat": "", "after_error": ""}
        with self._lock:
            self.runs[run["id"]] = run
            self._cancels[run["id"]] = threading.Event()
        return run

    def start_run(self, task: str, bot: Optional[str] = None, *, source: str = "praxis bot ui", hops: int = 0,
                  run_id: Optional[str] = None, routine: str = "") -> Dict[str, Any]:
        bot_obj = self._check_startable(task, bot)
        run = self._new_run(task, bot_obj, status="queued", source=source, hops=hops, run_id=run_id, routine=routine)
        self._save_runs()
        out = self.get_run(run["id"])
        threading.Thread(target=self._run, args=(run,), name=f"praxis-run-{run['id']}", daemon=True).start()
        return out

    def _run(self, run: Dict[str, Any]) -> None:
        cancel = self._cancels[run["id"]]
        lock = self._bot_locks.setdefault(_bots.slug(run["bot"]) if run["bot"] else "_", threading.Lock())
        while True:
            self._wait_out_pause(cancel)
            with lock, self._slots:  # a bot works one task at a time; at most max_concurrent runs at once
                with self._lock:
                    if cancel.is_set() or run["status"] != "queued":
                        return  # cancelled while it waited its turn
                    paused = time.time() < self._paused_until
                    if not paused:
                        run["status"], run["started"] = "running", _now()
                if paused:
                    continue  # the usage limit hit while it waited its turn: give the slot back and wait it out
                bot = self.bots.get(run["bot"]) if run["bot"] else None  # the bot as it is now, not when queued
                if run["bot"] and bot is None:
                    return self._settle(run, "cancelled", "cancelled",
                                        {"ok": False, "report": f"{run['bot']} was deleted before this run started; nothing ran."})
                if run.get("routine") and self.routines_paused:  # queued before the founder paused routines
                    return self._settle(run, "cancelled", "cancelled",
                                        {"ok": False, "report": "Routines were paused before this one started; nothing ran."})
                if sum(self._spent_today().values()) >= self.daily_cap_usd:
                    return self._settle(run, "failed", "daily_cap", {"ok": False, "report": (
                        f"Today's spend reached the daily cap (${self.daily_cap_usd:.2f}), so nothing ran. "
                        "Raise it with --daily-cap, or run it again tomorrow.")})
                with self._lock:
                    run["ships"] = bool(getattr(bot, "ships", True))
                self._save_runs()
                return self._work(run, bot, cancel)

    def _wait_out_pause(self, cancel: threading.Event) -> None:
        """The subscription is at its usage limit: a queued run waits it out, still cancellable, instead of failing
        into the same exhausted window one by one."""
        while not cancel.is_set() and time.time() < self._paused_until:
            cancel.wait(max(0.0, min(self._paused_until - time.time(), 60.0)))

    def _work(self, run: Dict[str, Any], bot: Optional[_bots.Bot], cancel: threading.Event) -> None:
        result = None
        try:
            kwargs = dict(self.run_kwargs)
            if self.run_model:
                kwargs["model"] = self.run_model
            profiles = list(dict.fromkeys([*kwargs.pop("profiles", []), *(bot.profiles if bot else [])]))
            result = self.runner(
                self.server, run["task"], self.repo_path, source=run["source"], log_path=self.runs_log,
                profiles=profiles, bot=bot.name if bot else "",
                brief_prefix=_bots.brief_prefix(bot) if bot else "",
                extra_rules=_bots.rules_for(self.bots.list()) if bot else "",
                on_event=lambda e: self._event(run, e), on_start=lambda started: self._started(run, started),
                cancel=cancel, **kwargs)
            error_kind = getattr(result, "error_kind", "") or ""
            if error_kind == "usage_limit":
                self._wait_out_usage_limit(run)  # first: nothing else may start into the exhausted window meanwhile
            self._record_spend(run, result.cost_usd if result.cost_known else max(result.cost_usd, self._budget()))
            outcome = {k: v for k, v in asdict(result).items() if k != "events"}  # the feed lives once, in run["events"]
            # Stopped only when the Stop stopped it: one that lands while the harness commits finished, paid-for
            # work keeps that work's real outcome.
            if error_kind == "cancelled" or (cancel.is_set() and not result.ok):
                status, error_kind = "cancelled", "cancelled"
            elif (result.commits or result.held) and (result.ok or error_kind == "usage_limit"):
                # Work the usage limit cut short was paid for: the founder decides, not the limit. Files held back as
                # secret-looking are still in the worktree: the founder looks at them, and nothing removes them.
                status = "review"
            else:
                status = "done" if result.ok else "failed"
        except Exception as exc:  # noqa: BLE001 — a crashed run is reported, not lost
            outcome, status, error_kind = {"ok": False, "report": f"harness error: {exc}"}, "failed", "harness"
        if bot and result is not None and status != "cancelled":  # a stopped run teaches nothing and hands off nothing
            try:
                self._after_bot_run(run, bot, result.report)
            except Exception as exc:  # noqa: BLE001 — memory or hand-offs failing never costs the run its own result
                with self._lock:
                    run["after_error"] = f"{type(exc).__name__}: {exc}"
        if status == "done" and result is not None and result.worktree:
            if _tm.remove_worktree(self.repo_path, result):
                outcome.update(worktree="", branch="")  # nothing of it is left on disk: nothing to discard
            else:
                sys.stderr.write(f"[praxis-bot] run {run['id']}: could not remove {result.worktree}; Discard it from the UI\n")
        self._settle(run, status, error_kind, outcome, diffstat=self._diffstat(result) if status == "review" else "")

    def _started(self, run: Dict[str, Any], started: _tm.RunResult) -> None:
        """Before claude starts, its branch and worktree go into runs.json: a run the UI never saw finish (a crash,
        End task) comes back `interrupted`, with a Discard that removes them."""
        self._set(run, result={k: v for k, v in asdict(started).items() if k != "events"})

    def _diffstat(self, result: _tm.RunResult) -> str:
        """What the branch changes, file by file, for the review card: the report is the model's word, this is git's."""
        if not (result.worktree and result.base_sha):
            return ""
        try:  # through the git dir recorded before the run, like every post-run git call: never a `.git` it rewrote
            return _tm._git(Path(result.worktree), "diff", "--stat=200", "--stat-count=60", f"{result.base_sha}..HEAD",
                            gitdir=result.gitdir)
        except (subprocess.CalledProcessError, OSError, ValueError) as exc:
            return f"(could not list the changed files: {_tm._git_error(exc)})"

    def _settle(self, run: Dict[str, Any], status: str, error_kind: str, outcome: Dict[str, Any], **extra) -> None:
        with self._lock:
            run.update(extra)
            run["result"], run["error_kind"], run["finished"] = outcome, error_kind, _now()
            run["status"] = status  # last: a poll never sees a finished run without what it finished with
        self._save_runs()

    def _event(self, run: Dict[str, Any], event: Dict[str, Any]) -> None:
        if event.get("ok") is None:  # a new tool call; its result updates the same dict in place
            with self._lock:
                run["events"].append(event)
                del run["events"][:-MAX_EVENTS]

    def _wait_out_usage_limit(self, run: Dict[str, Any]) -> None:
        """The subscription hit its usage limit: routines retry in an hour, not a full period, and none start meanwhile."""
        self._paused_until = time.time() + USAGE_LIMIT_RETRY_S
        if run.get("routine"):
            try:
                self.routines.bump(run["routine"], run["id"], delay_seconds=USAGE_LIMIT_RETRY_S)
            except Exception as exc:  # noqa: BLE001 — the routine then keeps its full period; say so
                sys.stderr.write(f"[praxis-bot] routine {run['routine']}: could not reschedule after the usage limit: {exc}\n")

    def _after_bot_run(self, run: Dict[str, Any], bot: _bots.Bot, report: str) -> None:
        notes, handoffs = _bots.parse_report(report)
        with _bots._LOCK:  # one read-modify-write: an edit or a delete that lands meanwhile is never reverted
            fresh = self.bots.get(bot.name)  # re-read: another run may have taught it meanwhile
            if fresh is None:
                return  # deleted while it worked: never write it back
            learned = _bots.learn(fresh, notes)
            self.bots.save(fresh)
        proposed: List[str] = []
        if run["hops"] < _bots.HANDOFF_MAX_HOPS:
            for name, task in handoffs:
                target = self.bots.get(name)
                if not target or not task.strip() or self._already_open(target.name, task.strip(), but=run["id"]):
                    continue
                child = self._new_run(task, target, status="proposed", hops=run["hops"] + 1, proposed_by=run["id"],
                                      source=f"hand-off from {bot.name} (run {run['id']})")
                proposed.append(child["id"])
                if len(proposed) >= HANDOFFS_PER_RUN:
                    break
        named = [{"bot": getattr(self.bots.get(b), "name", b), "task": t} for b, t in handoffs]  # `@slug` → its name
        with self._lock:
            run["learned"] = learned
            run["handoffs"] = named
            run["handoff_runs"] = proposed

    def _already_open(self, bot: str, task: str, *, but: str) -> bool:
        """The same (bot, task) is already proposed, queued or running — other than the run reporting it."""
        with self._lock:
            return any(r["bot"] == bot and r["task"] == task and r["status"] in ("proposed", "queued", "running")
                       and r["id"] != but for r in self.runs.values())

    def _transition(self, run_id: str, allowed, message: str, **changes) -> Dict[str, Any]:
        with self._lock:
            run = self.runs.get(run_id)
            if not run or run["status"] not in allowed or run_id in self._busy:
                raise ValueError(message)
            run.update(changes)
        self._save_runs()
        return run

    def start_proposed(self, run_id: str) -> Dict[str, Any]:
        """The founder starts a hand-off a report proposed. Nothing a bot writes starts a paid run on its own."""
        with self._lock:
            run = self.runs.get(run_id)
            if not run or run["status"] != "proposed":
                raise ValueError("only a proposed run can be started")
            self._check_startable(run["task"], run["bot"] or None)
            run.update(status="queued", queued=_now())
            self._cancels[run_id] = threading.Event()
        self._save_runs()
        out = self.get_run(run_id)
        threading.Thread(target=self._run, args=(run,), name=f"praxis-run-{run['id']}", daemon=True).start()
        return out

    def dismiss(self, run_id: str) -> Dict[str, Any]:
        run = self._transition(run_id, ("proposed",), "only a proposed run can be dismissed",
                               status="dismissed", finished=_now())
        return self.get_run(run["id"])

    def cancel(self, run_id: str) -> Dict[str, Any]:
        with self._lock:
            run = self.runs.get(run_id)
            if not run or run["status"] not in ("queued", "running"):
                raise ValueError("only a queued or running run can be cancelled")
            self._cancels.setdefault(run_id, threading.Event()).set()  # a running one: the runner kills its process tree
            if run["status"] == "queued":
                run.update(status="cancelled", error_kind="cancelled", finished=_now(),
                           result={"ok": False, "report": "Cancelled before it started; nothing ran."})
        self._save_runs()
        return self.get_run(run_id)

    @contextlib.contextmanager
    def _claim(self, run_id: str, allowed, message: str):
        """One approve or discard per run at a time: a second one is refused, not raced — and told why."""
        with self._lock:
            run = self.runs.get(run_id)
            if run_id in self._busy:
                raise Busy("An approve or discard for this run is already in progress, and it may be pushing now. "
                           "Wait for it to finish.")
            if not run or run["status"] not in allowed:
                raise ValueError(message)
            self._busy.add(run_id)
        try:
            yield run
        finally:
            with self._lock:
                self._busy.discard(run_id)

    def _result_of(self, run: Dict[str, Any]) -> _tm.RunResult:
        """A run's saved result; a run interrupted before it had one (queued, or running before on_start) has none."""
        names = {f.name for f in fields(_tm.RunResult)}
        known = {k: v for k, v in (run.get("result") or {}).items() if k in names}
        return _tm.RunResult(**{"ok": False, "report": "", **known})

    def _own_worktree(self, result: _tm.RunResult) -> Path:
        """The run's worktree, and only one under this repo's .claude/worktrees — never the repo or the process cwd."""
        root = (self.repo_path / ".claude" / "worktrees").resolve() if self.repo_path else None
        path = Path(result.worktree).resolve() if result.worktree else None
        if root is None or path is None or path == root or not path.is_relative_to(root):
            raise ValueError("this run has no worktree of its own under the repo, so there is nothing to push")
        return path

    def _gate(self, worktree: Path) -> None:
        """--gate runs in the run's worktree before anything is pushed. Red means nothing leaves the machine."""
        if not self.gate_cmd:
            return
        # The gate executes code the bot wrote (tests, conftest), so it gets a run's env minus the Claude login too:
        # no credential of any kind, no git login, prompt or ssh, and cmd.exe never runs a pytest.bat the run
        # committed. A src/ layout goes first on PYTHONPATH so a shared editable venv tests this branch.
        env = _tm._child_env(_tm.scrubbed_env())
        if (worktree / "src").is_dir():
            env["PYTHONPATH"] = os.pathsep.join(p for p in (str(worktree / "src"), env.get("PYTHONPATH", "")) if p)
        # Output to a file, not a pipe, and the whole tree tied to this process (as run_headless does): at the
        # deadline everything the gate started is stopped, and nothing it leaves behind can hold the approve open.
        with tempfile.TemporaryFile() as out:
            proc = subprocess.Popen(self.gate_cmd, shell=True, cwd=worktree, env=env, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
            job = _tm._tie_to_this_process(proc)
            try:
                proc.wait(timeout=GATE_TIMEOUT_S)
            except subprocess.TimeoutExpired:
                _tm._kill_tree(proc, job)
                proc.wait()
                raise ValueError(f"The gate (`{self.gate_cmd}`) ran over {GATE_TIMEOUT_S}s and was stopped, with "
                                 "everything it started, so nothing was pushed.") from None
            finally:
                if proc.poll() is None or os.name != "nt":  # POSIX: also whatever it left in its process group
                    _tm._kill_tree(proc, job)
                if job:
                    _tm._kernel32().CloseHandle(job)  # kill-on-close: whatever it left running ends here
            out.seek(0)
            tail = out.read().decode("utf-8", "replace")[-2000:]
        if proc.returncode != 0:
            raise ValueError(f"The gate failed (`{self.gate_cmd}` exited {proc.returncode}), so nothing was pushed:\n{tail}")

    def _push_inputs(self, result: _tm.RunResult) -> Any:
        """What the fetch and push after the gate read, which the gate's code (the branch's own tests and conftest)
        could rewrite: every git config value the main clone sees (all scopes, includes followed: a pushurl,
        core.sshCommand, credential.helper, insteadOf or proxy), ~/.ssh/config (a ProxyCommand), the branch's
        commit, and replace refs and info/grafts (rewritten history could hide unpushed commits from the base check).
        Compared before and after the gate. Not a sandbox: gate code runs as the founder (ADR-0030 A8)."""
        if not (self.gate_cmd and result.gitdir):  # no gate; or no recorded git dir, which push_and_open_pr refuses
            return None
        try:
            files = (_tm._main_clone(result) / "info" / "grafts", Path.home() / ".ssh" / "config")
            return (_tm._main_git(result, "config", "--list", "-z"),
                    _tm._main_git(result, "for-each-ref", f"refs/heads/{result.branch}", "refs/replace/"),
                    [p.read_bytes() if p.is_file() else b"" for p in files])
        except (subprocess.CalledProcessError, OSError, ValueError) as exc:
            raise ValueError(f"Could not read what the push would use, so nothing was pushed: {_tm._git_error(exc)}") from exc

    def approve(self, run_id: str, *, force: bool = False) -> Dict[str, Any]:
        with self._claim(run_id, ("review",), "only a run in review can be approved") as run:
            if not run.get("ships", True):  # a bot that does not ship code: the work stays local, in its worktree
                self._set(run, status="kept")
                return self.get_run(run_id)
            result = self._result_of(run)
            if not result.commits:  # in review only for files held back as secret-looking: nothing to push yet
                raise ValueError(f"Nothing is committed on this branch: {', '.join(result.held) or 'its files'} were "
                                 f"held back as secret-looking and are still uncommitted in {result.worktree}. Commit "
                                 "them there yourself if they are safe and push the branch, or discard it.")
            worktree = self._own_worktree(result)
            token = os.environ.get("GITHUB_TOKEN")
            if not token:
                raise ValueError("Sign in to GitHub so I can open the PR: set GITHUB_TOKEN and restart the UI.")
            slug = repo_slug(self.repo_path)
            if not slug:
                raise ValueError("this repo's origin is not on GitHub; push the branch yourself")
            before = self._push_inputs(result)
            self._gate(worktree)
            if self._push_inputs(result) != before:
                raise ValueError("The gate changed what the push reads (your git config, ~/.ssh/config, or this run's "
                                 "branch or history), so nothing was pushed. The gate runs the branch's own code: find what "
                                 "rewrote it in the diff, and check your git config, before you approve again.")
            try:
                url = _tm.push_and_open_pr(slug, result, self.base_branch, token, allow_unpushed_base=force)
            except RuntimeError as exc:
                detail = str(exc)
                if detail.startswith("PUSHED_NO_PR:"):
                    raise PushedNoPR(f"Pushed {result.branch}: the branch IS on origin now, but GitHub did not open the "
                                     f"PR ({detail[len('PUSHED_NO_PR:'):].strip()}). Open it on GitHub, or approve again "
                                     "to retry.") from exc
                raise
            if result.held:  # never deleted unseen: the worktree stays, and the report says where they are
                note = (f"\n\nShipped without {', '.join(result.held)}: held back as secret-looking, still in "
                        f"{result.worktree}, which was kept. Look at them, then remove it yourself: "
                        f"`git worktree remove --force \"{result.worktree}\"` and `git branch -D {result.branch}`.")
                self._set(run, pr_url=url, status="shipped", result={**run["result"], "report": result.report + note})
                return self.get_run(run_id)
            self._set(run, pr_url=url, status="shipped")
            if not _tm.remove_worktree(self.repo_path, result):  # on origin now: the checkout and local branch are clutter
                sys.stderr.write(f"[praxis-bot] run {run_id}: shipped, but could not remove {result.worktree}\n")
            return self.get_run(run_id)

    def discard(self, run_id: str) -> Dict[str, Any]:
        with self._claim(run_id, DISCARDABLE, "only a finished run can be discarded") as run:
            result = self._result_of(run)
            if result.worktree or result.branch:
                if self.repo_path is None:
                    raise ValueError("start the UI with --repo-path to remove this run's worktree and branch")
                left = "" if _tm.remove_worktree(self.repo_path, result) else self._leftover(result)
                if left:
                    raise ValueError(f"could not remove {left}; close anything using it and discard again")
            self._unlearn(run)
            self._set(run, status="discarded", learned=[])
            return self.get_run(run_id)

    def _unlearn(self, run: Dict[str, Any]) -> None:
        """A discarded run stops steering its bot: the notes it taught are forgotten and the hand-offs it proposed are
        dismissed (one the founder already started is theirs)."""
        for note in run.get("learned") or []:
            self.bots.forget(run["bot"], note)
        for kid in run.get("handoff_runs") or []:
            with contextlib.suppress(ValueError):
                self.dismiss(kid)

    def _leftover(self, result: _tm.RunResult) -> str:
        """After a failed removal: what is still there — the worktree folder, the branch — or '' for nothing."""
        if result.worktree and Path(result.worktree).exists():
            return result.worktree
        if result.branch and subprocess.run([_tm._git_exe(), "rev-parse", "--verify", "--quiet", f"refs/heads/{result.branch}"],
                                            cwd=self.repo_path, capture_output=True).returncode == 0:
            return f"branch {result.branch}"
        return ""

    # ── spend ──────────────────────────────────────────────────────────────
    def _spent_today(self) -> Dict[str, float]:
        """USD per bot for runs this UI ran today (local day), from the ledger. Runs from `praxis bot do`/`watch` are
        not counted."""
        today = datetime.date.today()
        by_bot: Dict[str, float] = {}
        with self._lock:
            for day, bot, usd in self._spend:
                if usd and day == today:
                    key = bot or "(no bot)"
                    by_bot[key] = round(by_bot.get(key, 0.0) + usd, 4)
        return by_bot

    def spend(self) -> Dict[str, Any]:
        by_bot = self._spent_today()
        with self._lock:
            running = sum(1 for r in self.runs.values() if r["status"] == "running")
        return {"today_usd": round(sum(by_bot.values()), 4), "by_bot": by_bot, "daily_cap_usd": self.daily_cap_usd,
                "max_concurrent": self.max_concurrent, "running": running, "routines_paused": self.routines_paused,
                "paused_until": self._paused_until if self._paused_until > time.time() else None}

    # ── bots ───────────────────────────────────────────────────────────────
    def delete_bot(self, name: str) -> Dict[str, Any]:
        """A deleted bot stops spending: its proposed and queued runs are cancelled and its routines removed."""
        bot = self.bots.get(name)
        deleted = self.bots.delete(name)
        if not bot:
            return {"deleted": deleted, "runs_cancelled": 0, "routines_removed": 0}
        cancelled = 0
        with self._lock:
            for run in self.runs.values():
                if run["bot"] == bot.name and run["status"] in ("proposed", "queued"):
                    self._cancels.setdefault(run["id"], threading.Event()).set()
                    run.update(status="cancelled", error_kind="cancelled", finished=_now(),
                               result={"ok": False, "report": f"{bot.name} was deleted; nothing ran."})
                    cancelled += 1
        self._save_runs()
        return {"deleted": deleted, "runs_cancelled": cancelled, "routines_removed": self.routines.remove_for_bot(bot.name)}

    def forget(self, bot: str, note: str) -> Dict[str, Any]:
        found = self.bots.get(bot)
        if not found:
            raise ValueError(f"no bot named {bot!r}")
        return {"forgotten": self.bots.forget(found.name, note)}

    # ── catalog + teaching ─────────────────────────────────────────────────
    def catalog(self) -> List[Dict[str, Any]]:
        on_team = {b.slug for b in self.bots.list()}
        return [{**t, "on_team": t["slug"] in on_team} for t in _bots.CATALOG]

    def add_from_template(self, slug: str, *, with_routine: bool = False) -> Dict[str, Any]:
        t = _bots.template(slug)
        if not t:
            raise ValueError(f"no template {slug!r}")
        existing = self.bots.get(t["name"])
        bot = existing or _bots.Bot(name=t["name"], job=t["job"], profiles=list(t["profiles"]), color=t["color"],
                                    ships=t["ships"])
        self.bots.save(bot)
        out = {"bot": asdict(bot), "routine": None}
        if with_routine and t.get("routine") and not any(r.bot == bot.name for r in self.routines.list()):
            out["routine"] = asdict(self.routines.add(bot.name, t["routine"]["task"], t["routine"]["every"]))
        return out

    def teach(self, bot: str, name: str, steps: List[str], every: str, *, run_now: bool = False) -> Dict[str, Any]:
        """A playbook the bot repeats: the text form of "show a bot how it's done"."""
        found = self.bots.get(bot)
        if not found:
            raise ValueError(f"no bot named {bot!r}")
        if not name.strip() or not [s for s in steps if s.strip()]:
            raise ValueError("a playbook needs a name and at least one step")
        task = _bots.playbook_task(name.strip(), steps)
        if run_now:
            self._check_startable(task, found.name)  # everything start_run checks, before the routine is saved
        routine = self.routines.add(found.name, task, every)
        out = {"routine": asdict(routine), "run": None}
        if run_now:
            try:
                out["run"] = self.start_run(task, bot=found.name, source=f"playbook {name.strip()} (first run)")
            except Exception:
                self.routines.remove(routine.id)  # a retry after the error must not leave a second copy behind
                raise
        return out

    # ── teach by watching ──────────────────────────────────────────────────
    def _bot_session_ids(self) -> set:
        """Sessions that were bots working, not the founder — never a playbook source."""
        with self._lock:
            ids = {(r.get("result") or {}).get("session_id") for r in self.runs.values()}
        if self.runs_log and self.runs_log.exists():
            for line in self.runs_log.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    ids.add(json.loads(line).get("session_id"))
                except (ValueError, AttributeError):
                    continue
        return {i for i in ids if i}

    def sessions(self, limit: int = 15) -> List[Dict[str, Any]]:
        # A bot's transcript lives under its worktree's cwd from its first line, so a run still in flight, or one
        # that timed out without a session id, is excluded as surely as a finished one — before the limit, so bot
        # sessions never crowd the founder's out. Matched on run_task's exact folder shape rather than a `praxis-`
        # prefix, which would also hide the founder's own praxis-… worktrees.
        return _watch.list_sessions(limit=limit, exclude_ids=self._bot_session_ids(), root=self.transcripts_root,
                                    exclude_cwd_markers=(_watch.BOT_WORKTREE_RE,))

    def playbook_from_session(self, session_id: str) -> Dict[str, Any]:
        path = _watch.find_session(session_id, root=self.transcripts_root)
        if not path or session_id in self._bot_session_ids():
            raise ValueError("no such session")
        session = _watch.parse_session(path)
        if _is_bot_cwd(session["cwd"]):
            raise ValueError("no such session")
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
        found = self.bots.get(bot)
        name = found.name if found else bot
        watch = self.watches.get(name)
        if not watch:
            raise ValueError(f"{name} was not watching")
        since = datetime.datetime.fromisoformat(watch["started"])
        seen = _watch.list_sessions(limit=20, exclude_ids=self._bot_session_ids(), root=self.transcripts_root,
                                    modified_since=since, exclude_cwd_markers=(_watch.BOT_WORKTREE_RE,))
        parsed = []
        for s in seen:
            path = _watch.find_session(s["id"], root=self.transcripts_root)
            ps = _watch.parse_session(path, since=since) if path else None
            if ps and ps["steps"] and not _is_bot_cwd(ps["cwd"]):
                parsed.append(ps)
        parsed.sort(key=lambda ps: ps["started"] or "")
        pb_name, steps = _watch.distill(parsed) if parsed else ("", [])
        self.watches.pop(name, None)  # only once the playbook is in hand: a failed Stop keeps the window
        return {"bot": name, "started": watch["started"], "stopped": _now(), "name": pb_name, "steps": steps,
                "sessions": [{"id": ps["id"], "project": Path(ps["cwd"]).name if ps["cwd"] else "",
                              "actions": sum(1 for st in ps["steps"] if st["kind"] == "action")} for ps in parsed]}

    # ── routines ───────────────────────────────────────────────────────────
    def add_routine(self, bot: str, task: str, every: str) -> Dict[str, Any]:
        if not self.bots.get(bot):
            raise ValueError(f"no bot named {bot!r}")
        return asdict(self.routines.add(self.bots.get(bot).name, task, every))

    def set_routines_paused(self, paused: bool) -> Dict[str, Any]:
        """The founder's "pause all routines": none starts until it is lifted, across restarts too."""
        self.routines_paused = paused
        if paused:
            self._pause_flag.parent.mkdir(parents=True, exist_ok=True)
            self._pause_flag.touch()
        else:
            self._pause_flag.unlink(missing_ok=True)
        return self.spend()

    def tick(self) -> List[str]:
        """Start every due routine. Returns the run ids started.

        Each routine is rescheduled *before* its run starts: one that cannot be rescheduled
        never starts, and one that fails to start waits a full period — never a paid run
        every tick. One whose last run has not finished yet skips this period (never a second
        paid copy of the same work), and routines start only into free slots: a backlog that
        came due while the machine slept trickles in, it is never queued up all at once.
        """
        if self.routines_paused or time.time() < self._paused_until:
            return []  # paused by the founder, or the usage limit: routines wait it out rather than fail into it
        with self._lock:
            open_runs = {r["id"] for r in self.runs.values() if r["status"] in ("queued", "running")}
        free = self.max_concurrent - len(open_runs)
        started = []
        for routine in self.routines.due():
            if routine.last_run and routine.last_run in open_runs:
                try:
                    self.routines.bump(routine.id, routine.last_run)
                    sys.stderr.write(f"[praxis-bot] routine {routine.id}: its last run {routine.last_run} is still "
                                     "open, so this period is skipped\n")
                except Exception as exc:  # noqa: BLE001 — it stays due and is checked again next tick
                    sys.stderr.write(f"[praxis-bot] routine {routine.id} skipped; could not reschedule it ({exc})\n")
                continue
            if len(started) >= free:
                break  # the rest stay due and start as slots free up
            run_id = uuid.uuid4().hex[:8]
            try:
                self.routines.bump(routine.id, run_id)
            except Exception as exc:  # noqa: BLE001 — unscheduled means unstarted
                sys.stderr.write(f"[praxis-bot] routine {routine.id} not started: could not reschedule it ({exc})\n")
                continue
            try:
                self.start_run(routine.task, bot=routine.bot, source=f"routine {routine.id} ({routine.every})",
                               run_id=run_id, routine=routine.id)
            except ValueError as exc:
                sys.stderr.write(f"[praxis-bot] routine {routine.id} skipped: {exc}\n")
                continue
            started.append(run_id)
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

    def end_headers(self) -> None:
        self.send_header("X-Frame-Options", "DENY")  # no page may frame the buttons (clickjacking)
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        super().end_headers()

    def _forbidden(self, *, post: bool) -> str:
        """Why this request is refused, or '' (the guards are in the module docstring)."""
        hosts = {f"{h}:{self.server.server_address[1]}" for h in LOOPBACK}
        if self.headers.get("Host") not in hosts:
            return "this UI answers only to 127.0.0.1, localhost or [::1] on its own port"
        if post and self.headers.get("Origin") is not None and self.headers.get("Origin") not in {f"http://{h}" for h in hosts}:
            return "cross-origin request refused"
        if (not post and urlparse(self.path).path.startswith("/api/")
                and self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")):
            return "cross-site request refused"
        if post and self.headers.get("X-Praxis") != "1":
            return "missing X-Praxis header"
        return ""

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
        why = self._forbidden(post=False)
        if why:
            return self._json({"error": why}, 403)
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
            self._json([{**asdict(b), "slug": b.slug} for b in self.state.bots.list()])  # the page addresses bots by this
        elif url.path == "/api/runs":
            self._json(self.state.list_runs((q.get("bot") or [None])[0], events=(q.get("events") or ["1"])[0] != "0"))
        elif parts[:2] == ["api", "runs"] and len(parts) == 3:
            run = self.state.get_run(parts[2])
            self._json(run) if run else self._json({"error": "no such run"}, 404)
        elif url.path == "/api/routines":
            self._json([asdict(r) for r in self.state.routines.list()])
        elif url.path == "/api/catalog":
            self._json({"categories": list(_bots.CATEGORIES), "bots": self.state.catalog()})
        elif url.path == "/api/spend":
            self._json(self.state.spend())
        elif url.path == "/api/sessions":
            try:
                limit = int((q.get("limit") or ["15"])[0])
            except ValueError:
                return self._json({"error": "limit must be a whole number"}, 400)
            self._json(self.state.sessions(max(1, min(limit, SESSIONS_MAX))))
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
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if length < 0:
            return self._json({"error": "bad Content-Length"}, 400)
        if length > MAX_BODY:
            return self._json({"error": "request body over 1 MB"}, 413)
        raw = self.rfile.read(length)  # before any refusal: an unread body makes Windows reset the socket, losing the 403
        why = self._forbidden(post=True)
        if why:
            return self._json({"error": why}, 403)
        try:
            body = json.loads(raw or b"{}")
        except ValueError:
            return self._json({"error": "bad json"}, 400)
        if not isinstance(body, dict):
            return self._json({"error": "the body must be a JSON object"}, 400)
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
                color = str(body.get("color") or "")
                if color not in _bots.COLORS:  # it lands in a style attribute: a palette name, nothing else
                    color = _bots.COLORS[len(self.state.bots.list()) % len(_bots.COLORS)]
                bot = _bots.Bot(name=str(body.get("name", "")).strip(), job=str(body.get("job", "")).strip(),
                                profiles=[p for p in body.get("profiles") or [] if p in _tm.PROFILES], color=color)
                if not bot.name or not bot.job:
                    raise ValueError("a bot needs a name and a job")
                with _bots._LOCK:  # the read-modify-write a finishing run also does: neither reverts the other
                    existing = self.state.bots.get(bot.name)
                    if existing:
                        bot.memory, bot.created, bot.ships = existing.memory, existing.created, existing.ships
                    if "ships" in body:
                        bot.ships = bool(body["ships"])
                    saved = self.state.bots.save(bot)
                return self._json(asdict(saved), 201)
            if parts[:2] == ["api", "bots"] and parts[3:] == ["delete"]:
                return self._json(self.state.delete_bot(parts[2]))
            if parts[:2] == ["api", "bots"] and parts[3:] == ["forget"]:
                return self._json(self.state.forget(parts[2], str(body.get("note", ""))))
            if parts[:2] == ["api", "runs"] and parts[3:] == ["approve"]:
                return self._json(self.state.approve(parts[2], force=bool(body.get("force"))))
            if parts[:2] == ["api", "runs"] and parts[3:] == ["discard"]:
                return self._json(self.state.discard(parts[2]))
            if parts[:2] == ["api", "runs"] and parts[3:] == ["cancel"]:
                return self._json(self.state.cancel(parts[2]))
            if parts[:2] == ["api", "runs"] and parts[3:] == ["start"]:
                return self._json(self.state.start_proposed(parts[2]), 202)
            if parts[:2] == ["api", "runs"] and parts[3:] == ["dismiss"]:
                return self._json(self.state.dismiss(parts[2]))
            if parts == ["api", "routines"]:
                return self._json(self.state.add_routine(str(body.get("bot", "")), str(body.get("task", "")),
                                                         str(body.get("every", "weekly"))), 201)
            if parts == ["api", "routines", "pause"]:
                if not isinstance(body.get("paused"), bool):
                    raise ValueError("paused must be true or false")
                return self._json(self.state.set_routines_paused(body["paused"]))
            if parts[:2] == ["api", "routines"] and parts[3:] == ["delete"]:
                return self._json({"deleted": self.state.routines.remove(parts[2])})
        except Busy as exc:  # before ValueError: the first click may be pushing right now
            return self._json({"error": str(exc)}, 409)
        except ValueError as exc:
            return self._json({"error": str(exc)}, 400)
        except PushedNoPR as exc:
            return self._json({"error": str(exc)}, 502)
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


class UIHTTPServer(ThreadingHTTPServer):
    # On Windows SO_REUSEADDR lets a second process bind a port that is still listening: the second UI would be
    # unreachable while its scheduler quietly ran routines. So there the bind fails instead.
    allow_reuse_address = sys.platform != "win32"


def serve(server, *, port: int = 8787, **state_kwargs) -> None:
    """Serve the UI on 127.0.0.1 until interrupted; routines tick while it runs."""
    try:
        httpd = UIHTTPServer(("127.0.0.1", port), Handler)  # bind first: a second UI stops here, before its scheduler
    except OSError as exc:
        raise SystemExit(f"[praxis-bot] cannot listen on 127.0.0.1:{port} ({exc}). If another `praxis bot ui` is "
                         "running, use that one: a second would share its runs, spend cap and routines. If some other "
                         "program holds the port, pass --port.") from exc
    try:  # ... and on another port, here: one UI per state dir
        lock = _lock_state_dir(_state_dir(state_kwargs.get("state_dir"), state_kwargs.get("runs_log")))
    except SystemExit:
        httpd.server_close()
        raise
    Handler.state = UIState(server, **state_kwargs)
    if Handler.state.repo_path is not None and not Handler.state.gate_cmd:
        sys.stderr.write("[praxis-bot] no --gate: Approve pushes a run's branch without running any checks on it first\n")
    Handler.state.start_scheduler()
    sys.stderr.write(f"[praxis-bot] ui: http://127.0.0.1:{httpd.server_address[1]}/\n")
    sys.stderr.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        lock.close()
