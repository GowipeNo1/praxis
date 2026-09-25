"""AI teammate — a headless Claude Code run that takes a task and comes back with a branch (ADR-0030).

The engine is the founder's own Claude subscription (`claude -p`), not a custom agent
loop. This module only: writes the brief (task + cited brain context + house rules),
gives the run a fresh git worktree on its own branch, caps money and time, forbids
`git push` at the CLI boundary, and records what happened. Finished work is a branch a
named human reviews and merges — certification is the merge, no new mechanism.
"""
from __future__ import annotations

import datetime
import json
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

HOUSE_RULES = """\
## How to work
- You are a teammate on this repo, working alone on the branch you are already on. Do the whole task.
- Read the team context above before touching code; it is the certified rules of this team, with evidence.
- Run the repo's tests before you finish. Commit as you go with a one-line `git commit -am "..."` from the
  directory you are already in (no `cd`, no `git -C`, no heredocs — those are denied). Anything you leave
  uncommitted is committed by the harness with your report as the message, so never stall on a commit.
- Never push, never open PRs, never touch other branches — the harness does that after a human looks.
- Finish with a short report: what you did, what you verified, and what you could not do and why.
"""

# `rtk git …` variants: the founder's RTK PreToolUse hook rewrites every git command to
# `rtk git …` before the permission check sees it, so a rule that names only `git …`
# matches nothing. Both real runs on 2026-09-25 lost a turn to exactly this.
NEVER_ALLOWED = ("Bash(git push*)", "Bash(rtk git push*)", "Bash(gh pr*)", "Bash(gh release*)")
DEFAULT_ALLOWED = ("Bash(git status*)", "Bash(git diff*)", "Bash(git log*)",
                   "Bash(git add*)", "Bash(git commit*)",
                   "Bash(rtk git status*)", "Bash(rtk git diff*)", "Bash(rtk git log*)",
                   "Bash(rtk git add*)", "Bash(rtk git commit*)")

# ── tool profiles: what a run may use without asking ─────────────────────────
# Headless runs cannot prompt, so anything not allow-listed is denied. A profile
# names a capability the founder hands the teammate for a run. `mcp` and `ecc`
# discover the MCP servers this machine has connected (`claude mcp list`) rather
# than hardcoding plugin names, so whatever the founder installs — ECC, graft,
# playwright, exa, context7 — the next run can use with no code change.
PROFILES = {
    "web": ("WebFetch", "WebSearch"),
    "scrape": ("Bash(praxis scrape*)", "Bash(rtk praxis scrape*)", "Bash(python -m praxis.main scrape*)",
               "Bash(../../../.venv/Scripts/python.exe -m praxis.main scrape*)"),
    "ecc": ("Skill", "Agent", "TodoWrite"),  # the founder's installed skills + subagents, plus every MCP server
    "mcp": (),                                # every connected MCP server, discovered live
}
_PROFILES_WITH_MCP = ("mcp", "ecc")


def mcp_servers(list_output: Optional[str] = None) -> List[str]:
    """Permission prefixes (`mcp__<server>`) of the MCP servers connected on this machine.

    Parses `claude mcp list`. claude.ai connectors (Drive, Notion, …) are skipped:
    their tool prefix is an opaque id, and they are the founder's personal accounts,
    not team tooling. A plugin server `plugin:ecc:chrome-devtools` is addressed as
    `mcp__plugin_ecc_chrome-devtools`, which is how its tools are actually named.
    """
    if list_output is None:
        exe = shutil.which("claude") or "claude"
        try:
            list_output = subprocess.run([exe, "mcp", "list"], capture_output=True, text=True,
                                         encoding="utf-8", errors="replace", timeout=90).stdout
        except (OSError, subprocess.TimeoutExpired):
            return []
    prefixes = []
    for line in list_output.splitlines():
        name, sep, rest = line.partition(": ")
        if not sep or " - " not in rest or "Connected" not in rest.rsplit(" - ", 1)[-1]:
            continue
        if name.startswith("claude.ai ") or " " in name:
            continue
        prefixes.append("mcp__" + name.replace(":", "_"))
    return prefixes


def expand_tools(profiles: Sequence[str], *, mcp_list_output: Optional[str] = None) -> Tuple[List[str], List[str]]:
    """Profiles → (allow, deny). An MCP server that can publish (github) is denied, not merely omitted."""
    allow: List[str] = []
    deny: List[str] = []
    servers = None
    for name in profiles:
        if name not in PROFILES:
            raise ValueError(f"unknown profile {name!r}; choose from {', '.join(sorted(PROFILES))}")
        allow += PROFILES[name]
        if name in _PROFILES_WITH_MCP:
            if servers is None:
                servers = mcp_servers(mcp_list_output)
            for prefix in servers:
                (deny if "github" in prefix.lower() else allow).append(prefix)
    return list(dict.fromkeys(allow)), list(dict.fromkeys(deny))


@dataclass
class RunResult:
    ok: bool
    report: str
    task: str = ""
    source: str = ""
    branch: str = ""
    worktree: str = ""
    session_id: str = ""
    turns: int = 0
    cost_usd: float = 0.0
    commits: int = 0
    denials: int = 0
    at: str = ""
    profiles: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    bot: str = ""
    events: List[Dict[str, Any]] = field(default_factory=list)


def slug(text: str, n: int = 40) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:n] or "task"


def render_context(context: Dict[str, Any]) -> str:
    """`get_context` output → cited markdown. Empty context is said, not hidden."""
    claims = context.get("claims") or []
    if not claims:
        return "_The compiled brain has no certified context for this task; work from the repo itself._"
    lines = []
    for c in claims:
        cite = c.get("citation") or {}
        link = f" — {cite['markdown_link']}" if cite.get("markdown_link") else ""
        lines.append(f"- {c.get('statement', '')}{link}")
    return "\n".join(lines)


def build_brief(task: str, context_md: str, source: str = "", tools: Sequence[str] = ()) -> str:
    parts = ["# Task", "", task, ""]
    if source:
        parts += [f"Requested in: {source}", ""]
    parts += ["# Team context (from the compiled company brain, every line cited)", "", context_md, "", HOUSE_RULES]
    if tools:
        parts += ["", "## Tools you may use without asking", *[f"- {t}" for t in tools],
                  "Anything else is denied in this non-interactive run: do not stall on it, note it in your report."]
    return "\n".join(parts)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def worktree_add(repo: Path, branch: str, base: str = "HEAD") -> Path:
    """A fresh worktree on a fresh branch, under the repo's own .claude/worktrees."""
    path = repo / ".claude" / "worktrees" / branch.replace("/", "-")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the parent checkout's status clean without touching its .gitignore.
    exclude = Path(_git(repo, "rev-parse", "--git-common-dir")) / "info" / "exclude"
    if not exclude.is_absolute():
        exclude = repo / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    if ".claude/worktrees/" not in (exclude.read_text(encoding="utf-8") if exclude.exists() else ""):
        with exclude.open("a", encoding="utf-8") as fh:
            fh.write("\n.claude/worktrees/\n")
    _git(repo, "worktree", "add", "-b", branch, str(path), base)
    return path


def commits_ahead(worktree: Path, base_sha: str) -> int:
    return int(_git(worktree, "rev-list", "--count", f"{base_sha}..HEAD") or 0)


def commit_leftovers(worktree: Path, task: str, report: str) -> bool:
    """Commit whatever the run left uncommitted, so the branch always carries the work.

    The first real run (2026-09-25) did the task and then had every commit denied: the
    model prefixed each one with `cd "<worktree>" &&` or `git -C "<worktree>"`, which no
    `git commit` allow rule matches. Allow-lists are the wrong layer for that habit;
    the harness owning the final commit makes it irrelevant.
    """
    if not _git(worktree, "status", "--porcelain"):
        return False
    _git(worktree, "add", "-A")
    message = f"praxis: {task[:70]}\n\n{report.strip()}\n\nCommitted by the praxis harness for the teammate run."
    subprocess.run(["git", "commit", "-q", "-m", message], cwd=worktree,
                   capture_output=True, text=True, check=True)
    return True


_SUMMARY_KEYS = ("description", "command", "file_path", "path", "url", "query", "question", "pattern",
                 "skill", "prompt", "task", "notebook_path", "entity")


def summarize_call(name: str, inp: Dict[str, Any]) -> str:
    """One line a person can read in a feed: the command, the path, the url, the query."""
    for key in _SUMMARY_KEYS:
        value = inp.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().splitlines()[0][:100]
    for value in inp.values():
        if isinstance(value, str) and value.strip():
            return value.strip().splitlines()[0][:100]
    return ""


def _parse_stream_line(line: str, events: List[Dict[str, Any]], on_event) -> Optional[Dict[str, Any]]:
    """Feed one stream-json line: tool calls become events, results close them. Returns the final result, if this was it."""
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(msg, dict):
        return None
    kind = msg.get("type")
    if kind == "result" or (kind is None and "result" in msg):
        return msg
    message = msg.get("message")
    if not isinstance(message, dict):  # system lines carry a plain string here; never let one kill a run
        return None
    content = message.get("content") or []
    if not isinstance(content, list):
        return None
    for block in content:
        if not isinstance(block, dict):
            continue
        if kind == "assistant" and block.get("type") == "tool_use":
            event = {"tool": block.get("name", ""), "summary": summarize_call(block.get("name", ""), block.get("input") or {}),
                     "ok": None, "at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
            events.append(event)
            if on_event:
                on_event(event)
        elif kind == "user" and block.get("type") == "tool_result":
            for event in reversed(events):
                if event["ok"] is None:
                    event["ok"] = not block.get("is_error", False)
                    if on_event:
                        on_event(event)
                    break
    return None


def run_headless(
    brief: str,
    cwd: Path,
    *,
    budget_usd: float = 5.0,
    timeout_s: int = 1800,
    allow: Sequence[str] = (),
    deny: Sequence[str] = (),
    model: Optional[str] = None,
    claude: Sequence[str] = ("claude",),
    on_event: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> RunResult:
    """One `claude -p` run over the brief, streamed so the feed is live. Timeouts and errors are results, never raises."""
    exe = list(claude)
    if len(exe) == 1 and not Path(exe[0]).exists():
        exe = [shutil.which(exe[0]) or exe[0]]
    cmd = [*exe, "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
           "--max-budget-usd", str(budget_usd),
           "--allowedTools", ",".join([*DEFAULT_ALLOWED, *allow]),
           "--disallowedTools", ",".join([*NEVER_ALLOWED, *deny])]
    if model:
        cmd += ["--model", model]
    events: List[Dict[str, Any]] = []
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        return RunResult(ok=False, report=f"could not start claude: {exc}")
    timed_out = threading.Event()

    def _kill():
        timed_out.set()
        proc.kill()
    timer = threading.Timer(timeout_s, _kill)
    timer.start()
    final = None
    try:
        proc.stdin.write(brief)
        proc.stdin.close()
        for line in proc.stdout:
            try:
                got = _parse_stream_line(line, events, on_event)
            except Exception as exc:  # noqa: BLE001 — one odd line is a log line, not a failed run
                sys.stderr.write(f"[praxis-teammate] unparsed stream line ({exc}): {line[:120]!r}\n")
                continue
            if got is not None:
                final = got
        stderr = proc.stderr.read()
        proc.wait()
    finally:
        timer.cancel()
    if timed_out.is_set():
        return RunResult(ok=False, report=f"timed out after {timeout_s}s", events=events)
    if final is None:
        return RunResult(ok=False, report=f"claude exited {proc.returncode} without a result:\n{(stderr or '')[-800:]}",
                         events=events)
    return RunResult(
        ok=not final.get("is_error", False) and proc.returncode == 0,
        report=str(final.get("result", "")),
        session_id=final.get("session_id", ""),
        turns=int(final.get("num_turns", 0) or 0),
        cost_usd=float(final.get("total_cost_usd", 0) or 0),
        denials=len(final.get("permission_denials") or []),
        events=events,
    )


def run_task(
    server,
    task: str,
    repo: Path,
    *,
    source: str = "",
    log_path: Optional[Path] = None,
    profiles: Sequence[str] = (),
    allow: Sequence[str] = (),
    bot: str = "",
    brief_prefix: str = "",
    extra_rules: str = "",
    **run_kwargs,
) -> RunResult:
    """Brief → worktree → headless run → record. Returns the branch even when the run failed."""
    extra_allow, deny = expand_tools(profiles)
    allow = [*allow, *extra_allow]
    tools = [*DEFAULT_ALLOWED, *allow]
    context_md = render_context(server.call_tool("get_context", {"task": task}))
    brief = build_brief(task, context_md, source, tools=tools)
    if brief_prefix:
        brief = brief_prefix.rstrip() + "\n\n" + brief
    if extra_rules:
        brief = brief.rstrip() + "\n\n" + extra_rules.strip() + "\n"
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    branch = f"praxis/{slug(task)}-{stamp}"
    base_sha = _git(repo, "rev-parse", "HEAD")
    worktree = worktree_add(repo, branch)
    result = run_headless(brief, worktree, allow=allow, deny=deny, **run_kwargs)
    result.task, result.source, result.branch, result.worktree = task, source, branch, str(worktree)
    result.profiles, result.tools, result.bot = list(profiles), tools, bot
    commit_leftovers(worktree, task, result.report)
    result.commits = commits_ahead(worktree, base_sha)
    result.at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    if log_path is not None:
        record_run(result, log_path)
    return result


def record_run(result: RunResult, log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(asdict(result)) + "\n")


def render_report(result: RunResult) -> str:
    status = "finished" if result.ok else "FAILED"
    head = f"**Teammate run {status}** — branch `{result.branch}`, {result.commits} commit(s), " \
           f"{result.turns} turn(s), ${result.cost_usd:.2f}"
    if result.denials:
        head += f", {result.denials} tool call(s) denied (allow-list them with --allow)"
    return f"{head}\n\n{result.report.strip()}\n\n_session {result.session_id}_" if result.session_id \
        else f"{head}\n\n{result.report.strip()}"


def push_and_open_pr(repo_slug: str, result: RunResult, base: str, token: str) -> str:
    """Push the run's branch and open the PR. Called only on explicit --reply. Returns the PR URL."""
    import urllib.request

    _git(Path(result.worktree), "push", "-u", "origin", result.branch)
    body = json.dumps({
        "title": f"praxis: {result.task[:70]}",
        "head": result.branch,
        "base": base,
        "body": render_report(result) + (f"\n\nRequested in {result.source}" if result.source else ""),
    }).encode()
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo_slug}/pulls", data=body, method="POST",
        headers={"Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
                 "Content-Type": "application/json", "User-Agent": "praxis-bot",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8")).get("html_url", "")
