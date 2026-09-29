"""Teach by watching — a bot follows along while the founder does a workflow once (ADR-0031, amended).

Claude Code writes every session to `~/.claude/projects/<project>/<session>.jsonl`. A watch
is a window in time: the founder presses Watch, does the workflow in a `claude` session,
presses Stop, and the bot reads what was written in between — the founder's own prompts
and the tool calls that did the work — and distills them into numbered steps. The founder
edits the steps, then they become a routine. Nothing is inferred by a model: the playbook
is what the founder actually did, minus the looking-around (ls, cat, grep, git status).
Steps are saved and re-sent in every routine brief, so secrets are redacted out of them.
"""
from __future__ import annotations

import collections
import datetime
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple, Union

from praxis.connectors.redact import redact

MAX_STEPS = 40
MAX_LINES = 20000  # the LAST lines of a transcript are read: a watch window sits at its end
SCAN_MAX = 200  # transcripts opened per listing, bot runs and empty ones included
MTIME_SLACK = datetime.timedelta(seconds=2)  # NTFS mtime can trail a now() taken just before the write
# run_task's worktree, in a cwd normalised by _norm_path: praxis-<task slug>-<UTC stamp>[-<6 hex>]. Only that exact
# shape is a bot run; the founder's own Claude Code worktree named praxis-something is still the founder's work.
BOT_WORKTREE_RE = re.compile(r"/\.claude/worktrees/praxis-[a-z0-9-]*-\d{8}-\d{6}(-[0-9a-f]{6})?(/|$)")
_NOISE = re.compile(
    r"^\s*(ls|dir|cat|head|tail|less|grep|rg|find|pwd|echo|which|where|type|wc|tree|stat|file|env|printenv|"
    r"sed -n|git (status|log|diff|show|branch|remote|rev-parse|worktree list)|cd|"
    r"Get-ChildItem|Get-Content|Get-Item|Get-Location|Get-Command|Select-String|Select-Object|Where-Object|"
    r"Sort-Object|Measure-Object|Format-Table|Format-List|Set-Location|Test-Path|Write-Host|Write-Output|gci|gc|sls)\b",
    re.IGNORECASE)
_QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
_SPLIT = re.compile(r"(\"[^\"]*\"|'[^']*')|&&|\|\||[;|\n]")  # group 1: quoted text, never a separator
_ENV_PREFIX = re.compile(r"^\s*(?:env\s+)?(?:[A-Za-z_]\w*=\S*\s+)*")  # `env A=1 python …` runs python
_WRITE = re.compile(r"(?<![\d&>])>>?(?!\s*(?:/dev/null|\$null|nul\b|&))", re.IGNORECASE)
_SKIP_TOOLS = {"Read", "Glob", "Grep", "TodoWrite", "LS", "NotebookRead", "ToolSearch", "ListAgents"}
_SKIP_PROMPT = re.compile(r"^\s*(?:<(?:command-|local-command|system-reminder|task-notification|ide_|bash-std|"
                          r"ci-monitor-|create-pr-command)|\[Request interrupted|Base directory for this skill)")
_BASH_INPUT = re.compile(r"^\s*<bash-input>(.*?)</bash-input>", re.DOTALL)  # `!cmd` typed by the founder: real work
# A value ends at a backtick (a step wraps its command in them); a $VAR or %VAR% is a reference, not a secret.
_VALUE = r"(?![$%])(\"[^\"]*\"|'[^']*'|[^\s\"'`&;|]+)"
_SECRETS = (
    (re.compile(r"(?i)(\b[a-z][a-z0-9+.-]*://[^\s/:@`]+:)[^\s/@`]+(?=@)"), r"\1***"),  # https://user:pass@host
    (re.compile(r"(?i)\b(bearer\s+)[\w.~+/=-]+"), r"\1***"),
    (re.compile(r"(?i)((?:token|secret|passw(?:or)?d|api[_-]?key|access[_-]?key|private[_-]?key)\w*[\"']?\s*[=:]\s*)"
                + _VALUE), r"\1***"),
    (re.compile(r"(?i)(\b\w*key\w*\s*=\s*)" + _VALUE), r"\1***"),  # STRIPE_KEY=…, --key=…
    (re.compile(r"(?i)((?<![\w-])--?[\w-]*(?:token|secret|passw(?:or)?d|pwd|key)[\w-]*[ \t]+(?!-)"  # --token x
                r"|\bset[ \t]+[\w.-]*(?:token|secret|passw(?:or)?d|key)[\w.-]*[ \t]+)" + _VALUE), r"\1***"),
    (re.compile(r"(?i)((?<![\w-])(?:-u|--user)[ \t=]*[\"']?[^\s:\"'`]+:)" + _VALUE), r"\1***"),  # curl -u user:pass
    (re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{10,}|github_pat_\w{20,}"
                r"|AIza[0-9A-Za-z_-]{30,})"), "***"),
)


def transcripts_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or (Path.home() / ".claude")) / "projects"


def _ts(value: Any) -> Optional[datetime.datetime]:
    if not isinstance(value, str) or not value:
        return None
    try:
        when = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return when if when.tzinfo else when.replace(tzinfo=datetime.timezone.utc)  # no offset: UTC, never naive


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _scrub(text: str) -> str:
    """No secret rides into a playbook: `KEY=…`, `Bearer …` and known token shapes are masked."""
    for pattern, repl in _SECRETS:
        text = pattern.sub(repl, text)
    return redact(text)[0]


def _segments(cmd: str) -> List[str]:
    """A shell line split on && || ; | and newlines, never inside quotes."""
    out, pos = [], 0
    for m in _SPLIT.finditer(cmd):
        if not m.group(1):
            out.append(cmd[pos:m.start()])
            pos = m.end()
    out.append(cmd[pos:])
    return [s.strip() for s in out if s.strip()]


def _is_noise(cmd: str) -> bool:
    """Only looking around: every segment is a noise verb and nothing is written to a file."""
    for seg in _segments(cmd):
        if _WRITE.search(_QUOTED.sub('""', seg)) or not _NOISE.match(_ENV_PREFIX.sub("", seg, count=1)):
            return False
    return True


def step_for(name: str, inp: Dict[str, Any]) -> Optional[str]:
    """One tool call → one playbook step (secrets masked), or None when it was only looking around."""
    step = _describe(name, inp)
    return _scrub(step) if step else None


def _describe(name: str, inp: Dict[str, Any]) -> Optional[str]:
    if name in _SKIP_TOOLS:
        return None
    if name in ("Bash", "PowerShell"):
        cmd = (inp.get("command") or "").strip()
        if not cmd or _is_noise(cmd):
            return None
        desc = (inp.get("description") or "").strip()
        first = cmd.splitlines()[0][:160]
        return f"Run `{first}`" + (f" — {desc}" if desc and desc.lower() not in first.lower() else "")
    if name in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
        path = inp.get("file_path") or inp.get("notebook_path") or ""
        return f"{'Write' if name == 'Write' else 'Edit'} `{path}`" if path else None
    if name == "WebFetch":
        return f"Look up {inp.get('url', '')}".strip()
    if name == "WebSearch":
        return f"Search the web for: {inp.get('query', '')}".strip()
    if name == "Skill":
        return f"Use the `{inp.get('skill', '')}` skill" + (f" with: {inp['args']}" if inp.get("args") else "")
    if name in ("Agent", "Task"):
        return f"Delegate: {inp.get('description') or (inp.get('prompt') or '')[:100]}"
    if name.startswith("mcp__"):
        server, _, tool = name[5:].partition("__")
        arg = next((v for v in inp.values() if isinstance(v, str) and v.strip()), "")
        return f"Use {server.replace('plugin_', '').replace('everything-claude-code_', '')} · {tool}" + (f": {arg[:100]}" if arg else "")
    return None


def parse_session(path: Path, *, since: Optional[datetime.datetime] = None) -> Dict[str, Any]:
    """The founder's prompts and the working tool calls of one transcript, in order.

    Sidechains (subagents), meta lines, compaction summaries and harness-generated entries
    are skipped; so are entries before `since` when a watch window is given. Only the last
    MAX_LINES lines are read, and `truncated` says when that cut could have hidden anything.
    """
    session: Dict[str, Any] = {"id": path.stem, "cwd": "", "started": None, "last": None,
                               "prompts": [], "steps": [], "lines": 0, "truncated": False}
    try:
        fh = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return session
    tail: collections.deque = collections.deque(maxlen=MAX_LINES)
    with fh:
        for line in fh:
            tail.append(line)
            session["lines"] += 1
    first_when = None
    for line in tail:
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        when = _ts(entry.get("timestamp"))
        first_when = first_when or when
        if (entry.get("isSidechain") or entry.get("isMeta") or entry.get("isCompactSummary")
                or entry.get("isVisibleInTranscriptOnly")):
            continue
        kind = entry.get("type")
        if kind not in ("user", "assistant"):
            continue
        if since and when and when < since:
            continue
        if not session["cwd"] and entry.get("cwd"):
            session["cwd"] = str(entry["cwd"])
        if when:
            session["started"] = session["started"] or when.isoformat()
            session["last"] = when.isoformat()
        message = entry.get("message") or {}
        content = message.get("content") if isinstance(message, dict) else None
        if kind == "user":
            text = _text_of(content).strip()
            typed = _BASH_INPUT.match(text)
            if typed:
                _add_action(session, step_for("Bash", {"command": typed.group(1)}))
            elif text and not _SKIP_PROMPT.match(text):
                text = _scrub(text)
                session["prompts"].append(text)
                session["steps"].append({"kind": "goal", "text": text.splitlines()[0][:140]})
        elif isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    _add_action(session, step_for(block.get("name", ""), block.get("input") or {}))
    # lines cut before a watch window cost nothing; any other cut is said, not silent
    session["truncated"] = len(tail) < session["lines"] and (since is None or first_when is None or first_when > since)
    return session


def _add_action(session: Dict[str, Any], step: Optional[str]) -> None:
    if step and not (session["steps"] and session["steps"][-1]["text"] == step):
        session["steps"].append({"kind": "action", "text": step})  # a retried call is one step


def distill(sessions: Iterable[Dict[str, Any]], *, max_steps: int = MAX_STEPS) -> Tuple[str, List[str]]:
    """Sessions → (playbook name, numbered steps). Consecutive duplicates collapse; every cap is said, not silent:
    a transcript read only in part leads the steps with a note, so the Teach dialog shows it."""
    steps: List[str] = []
    cut: List[str] = []
    name = ""
    for s in sessions:
        if s.get("truncated"):
            cut.append(f"(Only the last {MAX_LINES} of {s.get('lines')} transcript lines were read; "
                       "anything done before them is missing)")
        if not name and s.get("prompts"):
            first = re.split(r"(?<=[.!?])\s", s["prompts"][0].strip().splitlines()[0])[0]
            name = (first[:50].rstrip(" ,;:") + ("…" if len(first) > 50 else "")) or ""
        for st in s.get("steps", []):
            text = ("Goal: " + st["text"]) if st["kind"] == "goal" else st["text"]
            if steps and steps[-1] == text:
                continue
            steps.append(text)
    if not name:
        name = f"Watched workflow {datetime.date.today().isoformat()}"
    if len(steps) > max_steps:
        dropped = len(steps) - max_steps
        steps = steps[:max_steps] + [f"(… {dropped} more actions were recorded; trim or keep them as you see fit)"]
    return name, cut + steps


def list_sessions(*, limit: int = 15, exclude_ids: Set[str] = frozenset(), root: Optional[Path] = None,
                  modified_since: Optional[datetime.datetime] = None,
                  exclude_cwd_markers: Iterable[Union[str, re.Pattern]] = ()) -> List[Dict[str, Any]]:
    """Recent transcripts, newest first, with their first prompt and how many working steps they hold.

    A session whose cwd (slashes normalised, lowercased) contains a string marker, or matches
    a compiled one (re.search), is left out: the server passes BOT_WORKTREE_RE, so a bot's
    own session is never offered as the founder's workflow."""
    root = root or transcripts_dir()
    markers = [m if isinstance(m, re.Pattern) else re.compile(re.escape(_norm_path(m))) for m in exclude_cwd_markers]
    if not root.exists():
        return []
    files = []
    for path in root.glob("*/*.jsonl"):
        if path.stem in exclude_ids:
            continue
        try:
            mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
        except OSError:
            continue
        if modified_since and mtime < modified_since - MTIME_SLACK:
            continue
        files.append((mtime, path))
    files.sort(key=lambda pair: pair[0], reverse=True)
    out: List[Dict[str, Any]] = []
    for n, (mtime, path) in enumerate(files):  # skipped sessions never count against `limit`
        if len(out) >= limit:
            break
        if n >= SCAN_MAX:
            sys.stderr.write(f"[praxis-watch] stopped after {SCAN_MAX} transcripts; {len(files) - n} older ones "
                             "were not read\n")
            break
        s = parse_session(path)
        if not s["prompts"] and not s["steps"]:
            continue
        if markers and any(m.search(_norm_path(s["cwd"])) for m in markers):
            continue
        out.append({
            "id": s["id"], "project": Path(s["cwd"]).name if s["cwd"] else path.parent.name,
            "first_prompt": (s["prompts"][0].splitlines()[0][:100] if s["prompts"] else ""),
            "started": s["started"], "modified": mtime.isoformat(),
            "actions": sum(1 for st in s["steps"] if st["kind"] == "action"),
            "truncated": s["truncated"],
        })
    return out


def _norm_path(path: str) -> str:
    return re.sub(r"[\\/]+", "/", path).lower()


def find_session(session_id: str, *, root: Optional[Path] = None) -> Optional[Path]:
    root = root or transcripts_dir()
    if not re.fullmatch(r"[0-9a-fA-F-]{8,64}", session_id or ""):
        return None
    return next(iter(root.glob(f"*/{session_id}.jsonl")), None) if root.exists() else None
