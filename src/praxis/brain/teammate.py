"""AI teammate — a headless Claude Code run that takes a task and comes back with a branch (ADR-0030).

The engine is the founder's own Claude subscription (`claude -p`), not a custom agent
loop. This module only: writes the brief (task + cited brain context + house rules),
gives the run a fresh git worktree on its own branch, caps time and soft-caps money
(Claude Code checks the budget between turns, so one turn can go over it), forbids
`git push` at the CLI boundary, and records what happened. Finished work is a branch a
named human reviews and merges — certification is the merge, no new mechanism.
"""
from __future__ import annotations

import ctypes
import datetime
import fnmatch
import functools
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid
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
# These are string-prefix rules: any code the run may execute (a test, a script) can
# still reach the network, so the real gate is the human who reviews the branch. They
# close the obvious doors: every push spelling, the GitHub API, and edits to the files
# that decide what runs next (git internals and hooks, Claude settings, CI workflows).
# In a worktree `.git` is a FILE pointing at the real git dir, which `.git/**` never
# matches: it gets its own rule (and the harness never trusts it anyway; see `_git`).
NEVER_ALLOWED = ("Bash(git push*)", "Bash(rtk git push*)", "Bash(git -C*)", "Bash(git -c*)",
                 "Bash(rtk git -C*)", "Bash(rtk git -c*)", "Bash(rtk proxy*)",
                 "Bash(gh pr*)", "Bash(gh release*)", "Bash(gh api*)", "Bash(rtk gh*)", "Bash(curl*)",
                 "Edit(.git)", "Write(.git)", "Edit(.git/**)", "Write(.git/**)",
                 "Edit(.claude/settings*.json)", "Write(.claude/settings*.json)",
                 "Edit(.github/workflows/**)", "Write(.github/workflows/**)")
DEFAULT_ALLOWED = ("Bash(git status*)", "Bash(git diff*)", "Bash(git log*)",
                   "Bash(git add*)", "Bash(git commit*)",
                   "Bash(rtk git status*)", "Bash(rtk git diff*)", "Bash(rtk git log*)",
                   "Bash(rtk git add*)", "Bash(rtk git commit*)")

# ── tool profiles: what a run may use without asking ─────────────────────────
# Headless runs cannot prompt, so anything not allow-listed is denied. A profile
# names a capability the founder hands the teammate for a run. `mcp` and `ecc` allow
# the read-only MCP servers below, by exact server id — a plugin's servers are
# `plugin:<plugin>:<server>`, so a look-alike plugin that also names a server `exa` or
# `graft` is not one of these. A read-only server whose query leaves the machine (docs
# and web search, as WebSearch's does) also needs the `web` profile: `mcp`/`ecc` alone
# never adds off-machine egress.
# On every run, whatever its profiles, every other server `claude mcp list` shows — a
# browser driver (playwright, chrome-devtools, claude-in-chrome, computer-use), anything
# that writes, publishes or deletes (github, memory, open-design), the hosted gateway, the
# donor servers — is on the deny list, so an allow rule in the founder's own settings
# cannot hand it to an unattended run. A run allowed no MCP server also gets `mcp__*`
# denied, for a server the listing missed or a listing that failed. claude.ai connectors
# (the founder's own Gmail, Drive…) never load in a run: its env switches them off
# (`_child_env`); their deny rules, under the CLI's `mcp__claude_ai_<Name>` names, are a
# second lock.
LOCAL_READ_ONLY_MCP = frozenset({
    "graft",                                                                     # local code graph queries
    "sequential-thinking", "plugin:everything-claude-code:sequential-thinking",  # local reasoning scratchpad
})
REMOTE_READ_ONLY_MCP = frozenset({
    "context7", "plugin:everything-claude-code:context7",  # library docs lookup
    "exa", "plugin:everything-claude-code:exa",            # web search
    "plugin:aws-startup-advisor:awsknowledge",             # AWS documentation search
})
# `scrape` by the python running praxis, named by absolute path: a bare `python` or a `../../../.venv/…` path the
# run can re-root with a `cd` could be a file it wrote. `-P`: the cwd (the worktree) is not put on sys.path, so a
# `praxis/` package the run wrote there is never imported in place of the real one.
_SELF_PYTHON = Path(sys.executable).as_posix() if os.path.isabs(sys.executable or "") else ""
PROFILES = {
    "web": ("WebFetch", "WebSearch"),
    "scrape": ("Bash(praxis scrape*)", "Bash(rtk praxis scrape*)",
               *([f"Bash({_SELF_PYTHON} -P -m praxis.main scrape*)"] if _SELF_PYTHON and " " not in _SELF_PYTHON else [])),
    # No bare `Skill`: a skill's own `allowed-tools` (Bash, for several installed ones) are granted while it
    # runs, which would step around this allow-list.
    "ecc": ("Agent", "TodoWrite"),  # the founder's subagents, plus the read-only servers
    "mcp": (),                      # the read-only MCP servers, discovered live
}
_PROFILES_WITH_MCP = ("mcp", "ecc")
# Where a company keeps what must not leave it. A run that can reach the web (`web`, `scrape`)
# may not read or search these: a page it reads can carry instructions, and its next fetch can
# carry what it read. Bots whose job reads them get neither profile (bots.CATALOG). Such a run
# also runs no git: git prints any file's content (`git diff --no-index`, `git log -p`,
# `git commit -F <file>`), and the harness commits whatever the run leaves. It runs no code it
# could have written (`_egress_settings`, the scrape rule), and its brief carries no claim cited from these.
PRIVATE_PATHS = ("accounts/**", "finance/**", "support/**", "hiring/**", "customers/**", "secrets/**",
                 ".env*", "**/.env*")
_EGRESS_PROFILES = ("web", "scrape")
MCP_LIST_TTL_S = 60  # `claude mcp list` starts every server to check it: runs reuse one listing this long
_MCP_LIST: List[Any] = []  # [monotonic time, output] of the last listing
_MCP_LIST_LOCK = threading.Lock()


def which(name: str) -> Optional[str]:
    """Absolute path of a program on PATH — never one in the current directory.

    Windows runs a bare `git` or `claude` from the current directory before PATH (unless
    NoDefaultCurrentDirectoryInExePath is set, which a normal shell does not set), and
    `shutil.which` does the same. A `git.exe` or `claude.cmd` in the folder praxis was
    started from — a cloned repo — would run as the founder. Only absolute PATH entries
    other than the current directory are searched.
    """
    here = os.path.normcase(os.path.abspath(os.getcwd()))
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        entry = entry.strip().strip('"')
        if not entry or not os.path.isabs(entry) or os.path.normcase(os.path.abspath(entry)) == here:
            continue
        found = shutil.which(os.path.join(entry, name))  # a path with a directory is never looked up in cwd
        if found:
            return found
    return None


@functools.lru_cache(maxsize=None)
def _git_exe() -> str:
    found = which("git")
    if not found:
        raise FileNotFoundError("git is not on PATH (praxis never runs a git from the current directory)")
    return found


def _tool_prefix(server: str) -> str:
    """How Claude Code names a server's tools: every character outside [A-Za-z0-9_-] becomes `_`
    (`plugin:ecc:github` → `mcp__plugin_ecc_github`, `claude.ai Google Drive` → `mcp__claude_ai_Google_Drive`)."""
    name = re.sub(r"[^A-Za-z0-9_-]", "_", server)
    if server.startswith("claude.ai "):
        name = re.sub(r"_+", "_", name).strip("_")
    return "mcp__" + name


def _mcp_list() -> str:
    """`claude mcp list`, reused for MCP_LIST_TTL_S. '' when claude is missing or the listing fails:
    a run then has no MCP server allowed, so it gets `mcp__*` denied."""
    with _MCP_LIST_LOCK:  # parallel runs wait for one listing instead of each starting every server
        if _MCP_LIST and time.monotonic() - _MCP_LIST[0] < MCP_LIST_TTL_S:
            return _MCP_LIST[1]
        exe = which("claude")
        if not exe:
            return ""
        try:
            output = subprocess.run([exe, "mcp", "list"], capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=90).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
        _MCP_LIST[:] = [time.monotonic(), output]
        return output


def _listed_servers(list_output: Optional[str] = None) -> List[Tuple[str, str, bool]]:
    """`claude mcp list` → [(tool prefix, server id, connected)], claude.ai connectors included."""
    if list_output is None:
        list_output = _mcp_list()
    servers = []
    for line in list_output.splitlines():
        name, sep, rest = line.partition(": ")
        if not sep or " - " not in rest:
            continue
        if " " in name and not name.startswith("claude.ai "):
            continue
        servers.append((_tool_prefix(name), name, "Connected" in rest.rsplit(" - ", 1)[-1]))
    return servers


def mcp_servers(list_output: Optional[str] = None) -> List[str]:
    """Permission prefixes (`mcp__<server>`) of the MCP servers connected on this machine.

    Parses `claude mcp list`. claude.ai connectors (Drive, Notion, …) are skipped: they are
    the founder's personal accounts, not team tooling, and a run never loads them. A plugin
    server `plugin:ecc:chrome-devtools` is addressed as
    `mcp__plugin_ecc_chrome-devtools`, which is how its tools are actually named.
    """
    return [prefix for prefix, name, connected in _listed_servers(list_output)
            if connected and not name.startswith("claude.ai ")]


def expand_tools(profiles: Sequence[str], *, mcp_list_output: Optional[str] = None) -> Tuple[List[str], List[str]]:
    """Profiles → (allow, deny). On every run each listed MCP server is allowed (read-only, under an `mcp`/`ecc`
    profile) or denied, never omitted; a run that can reach the web may not read or search PRIVATE_PATHS, nor run git."""
    allow: List[str] = []
    deny: List[str] = []
    for name in profiles:
        if name not in PROFILES:
            raise ValueError(f"unknown profile {name!r}; choose from {', '.join(sorted(PROFILES))}")
        allow += PROFILES[name]
    readable: frozenset = frozenset()
    if any(name in _PROFILES_WITH_MCP for name in profiles):
        readable = LOCAL_READ_ONLY_MCP | (REMOTE_READ_ONLY_MCP if "web" in profiles else frozenset())
    for prefix, server, connected in _listed_servers(mcp_list_output):
        (allow if connected and server in readable else deny).append(prefix)
    if any(name in _EGRESS_PROFILES for name in profiles):
        deny += [f"{tool}({path})" for path in PRIVATE_PATHS for tool in ("Read", "Glob", "Grep")]
        deny += DEFAULT_ALLOWED
    return list(dict.fromkeys(allow)), list(dict.fromkeys(deny))


def _egress_settings(allow: Sequence[str], *project_dirs: Path) -> Dict[str, Any]:
    """Settings for a run that can reach the web: it runs no code it could have written, which no Read deny covers.

    Every run inherits the allow rules of the founder's and the project's settings, and a shell rule among them can
    run a file the run writes (this repo's `Bash(node dist/cli.js:*)`, a test command and its conftest.py). Each Bash
    and PowerShell allow there that is not one of this run's own is denied back, inside settings JSON so claude parses
    the rule exactly as it parsed the allow. No hook runs either: the project's run `.claude/helpers/*.cjs` and
    `.venv/Scripts/python.exe` from the worktree, files the run can write. Managed (policy) settings are not read.
    """
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    files = [config / "settings.json",
             *(Path(d) / ".claude" / name for d in project_dirs for name in ("settings.json", "settings.local.json"))]
    shell: List[str] = []
    for path in files:
        try:
            rules = json.loads(path.read_text(encoding="utf-8-sig"))["permissions"]["allow"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        shell += [r for r in rules if isinstance(r, str) and re.match(r"(Bash|PowerShell)\b", r) and r not in allow]
    return {"disableAllHooks": True, "permissions": {"deny": list(dict.fromkeys(shell))}}


def _cites_private(claim: Dict[str, Any]) -> bool:
    """A claim whose evidence is a repo file under PRIVATE_PATHS (a file's permalink is `<relpath>#L<a>-L<b>`)."""
    url = str((claim.get("citation") or {}).get("url") or "")
    return "://" not in url and _is_private(url.partition("#")[0])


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
    error_kind: str = ""  # '', timeout, cancelled, usage_limit, budget, billing, harness, claude_error
    base_sha: str = ""    # the commit the run's branch was cut from
    gitdir: str = ""      # the worktree's real git dir, recorded before claude starts: its `.git` file is never trusted
    held: List[str] = field(default_factory=list)  # left uncommitted in the worktree: they look like secrets
    cost_known: bool = True   # False when claude was stopped before it reported what it spent
    api_key_source: str = ""  # what claude said it bills ('none' = the subscription login); '' if it never said


def slug(text: str, n: int = 40) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:n].strip("-") or "task"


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


@functools.lru_cache(maxsize=None)
def _no_hooks_dir() -> str:
    return tempfile.mkdtemp(prefix="praxis-nohooks-")


def _git(cwd: Path, *args: str, input: Optional[str] = None, gitdir: str = "", creds: bool = False) -> str:
    """git with the repo's hooks and fsmonitor switched off. Hooks in a teammate worktree are
    bot-writable (husky and pre-commit read them from the tracked tree), so a hook firing on the
    harness's commit or push would run whatever the run wrote there. The repo's checks run where
    they belong: in CI and in the founder's review of the branch.

    A run's worktree is addressed through `gitdir`, the git dir recorded before claude started,
    never through the worktree's `.git` file: the run can rewrite that file to point at a config
    it wrote (a core.fsmonitor command, a remote, a credential helper), so each such call first
    checks the file still names `gitdir`. Only a push or fetch (`creds=True`) sees a git login, and
    no other credential of this process; every other call gets the run's scrubbed env.
    """
    if gitdir:
        _check_pointer(cwd, gitdir)
    pin = [f"--git-dir={gitdir}", f"--work-tree={cwd}"] if gitdir else []
    env = scrubbed_env(keep=_GIT_LOGIN_ENV) if creds else _child_env()
    return subprocess.run([_git_exe(), *pin, "-c", f"core.hooksPath={_no_hooks_dir()}", "-c", "core.fsmonitor=false", *args],
                          cwd=cwd, input=input, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout.strip()


def _git_error(exc: BaseException) -> str:
    return ((getattr(exc, "stderr", None) or "").strip() or str(exc))[-800:]


def worktree_add(repo: Path, branch: str, base: str = "HEAD") -> Path:
    """A fresh worktree on a fresh branch, under the repo's own .claude/worktrees."""
    path = repo / ".claude" / "worktrees" / branch.replace("/", "-")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep the parent checkout's status clean without touching its .gitignore.
    exclude = Path(_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    if ".claude/worktrees/" not in (exclude.read_text(encoding="utf-8") if exclude.exists() else ""):
        with exclude.open("a", encoding="utf-8") as fh:
            fh.write("\n.claude/worktrees/\n")
    _git(repo, "worktree", "add", "-q", "-b", branch, str(path), base)
    return path


def _norm(path: str) -> str:
    return os.path.normcase(os.path.normpath(path))


def _points_at(worktree: Path) -> str:
    """The git dir a worktree's `.git` file names (normalized), or '' when it is not such a file."""
    try:
        text = (worktree / ".git").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    if not text.startswith("gitdir: "):
        return ""
    return _norm(os.path.join(worktree, text[len("gitdir: "):].strip()))


def _check_pointer(worktree: Path, gitdir: str) -> None:
    """Refuse to go on when a run's worktree `.git` file no longer names the git dir recorded before the run."""
    if _points_at(worktree) != _norm(gitdir):
        raise ValueError(f"{worktree / '.git'} no longer points at this run's git dir ({gitdir}): something rewrote "
                         "it after the run. Read every change on this branch by hand before trusting any of it.")


def _restore_pointer(worktree: Path, gitdir: str) -> None:
    """Point the worktree's `.git` back at its real git dir, so git (and a later discard) find it again."""
    dotgit = worktree / ".git"
    if dotgit.is_symlink():
        dotgit.unlink()
    elif dotgit.is_dir():
        shutil.rmtree(dotgit)
    # "r+": git marks `.git` hidden on Windows, and "w" cannot open a hidden file.
    with open(dotgit, "r+" if dotgit.exists() else "w", encoding="utf-8", newline="") as fh:
        fh.write(f"gitdir: {gitdir}\n")
        fh.truncate()


def remove_worktree(repo: Path, result: RunResult) -> bool:
    """Discard a run: remove its worktree and delete its branch. True only if both went; never raises.

    When git will not remove the folder (it is no longer a registered worktree, or a file in it is
    held), the folder is deleted by hand — only a run's own, directly under the repo's
    .claude/worktrees — and the registration pruned, so the branch can still be deleted.
    """
    gone = True
    if result.worktree:
        path = Path(result.worktree)
        try:
            if path.exists():
                _git(repo, "worktree", "remove", "--force", str(path))
            else:  # already deleted by hand: forget the registration
                _git(repo, "worktree", "prune")
        except (subprocess.CalledProcessError, OSError):
            try:
                own = Path(repo) / ".claude" / "worktrees" / result.branch.replace("/", "-")  # where worktree_add put it
                if result.branch.startswith("praxis/") and path.resolve() == own.resolve():  # never anything else
                    shutil.rmtree(path, ignore_errors=True)
                _git(repo, "worktree", "prune")
            except (subprocess.CalledProcessError, OSError):
                pass
            gone = not path.exists()
    if result.branch:
        try:
            _git(repo, "branch", "-D", result.branch)
        except (subprocess.CalledProcessError, OSError):
            gone = False
    return gone


def commits_ahead(worktree: Path, base_sha: str, *, gitdir: str = "") -> int:
    return int(_git(worktree, "rev-list", "--count", f"{base_sha}..HEAD", gitdir=gitdir) or 0)


# Where keys live. The harness never commits these on the run's behalf; a run that means
# to commit one does it itself, in a commit the reviewer sees in the diff.
_SECRET_FILE = re.compile(r"(^|/)(\.env(?!\.(example|sample|template)$)(\.[^/]*)?|\.netrc|\.pypirc|\.git-credentials|"
                          r"id_(rsa|dsa|ecdsa|ed25519)|[^/]*\.(pem|key|p12|pfx|jks|keystore|kdbx))$", re.IGNORECASE)
# Key material by its shape: the key itself, not the marker a scanner greps for (a PEM header
# with no key body under it is code, not a key).
_KEY_MATERIAL = re.compile("|".join((
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----\s+[A-Za-z0-9+/=\s]{64,}",
    r"\bsk-[A-Za-z0-9_-]{20,}",                                      # Anthropic sk-ant-…, OpenAI sk-… / sk-proj-…
    r"\bAIza[0-9A-Za-z_-]{35}",                                      # Google
    r"\b[rs]k_live_[0-9A-Za-z]{16,}",                                # Stripe
    r"\bnpm_[0-9A-Za-z]{36}",                                        # npm
    r"\bxox[abeposr]-[0-9A-Za-z-]{10,}",                             # Slack
    r"\bgh[pousr]_[0-9A-Za-z]{20,}|\bgithub_pat_[0-9A-Za-z_]{40,}",  # GitHub
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",                                # AWS
    r"_authToken\s*=\s*\S{8,}",                                      # .npmrc
    # SECRET_KEY = 'django-insecure-…', "password": "…": a quoted value of letters and digits
    r"(?i:(?:secret|passw(?:or)?d|api_?key|access_?key|private_?key|auth_?token)[\w.-]*[\"']?\s*[:=]\s*[\"']"
    r"(?=[^\"'\s]*\d)(?=[^\"'\s]*[a-z])[^\"'\s]{16,}[\"'])",
)))


def _key_material(text: str) -> set:
    return {m.group(0) for m in _KEY_MATERIAL.finditer(text)}


def _looks_secret(worktree: Path, rel: str, gitdir: str = "") -> bool:
    """A key file by its name, or key material this change adds. A file that already carried the
    same strings at HEAD (a secret scanner, its tests) is not held back for still carrying them."""
    if _SECRET_FILE.search(rel):
        return True
    try:
        found = _key_material((worktree / rel).read_bytes()[:1_000_000].decode("utf-8", "ignore"))
    except OSError:
        return False
    if not found:
        return False
    try:
        before = _key_material(_git(worktree, "cat-file", "blob", f"HEAD:{rel}", gitdir=gitdir))
    except subprocess.CalledProcessError:  # a new file
        before = set()
    return bool(found - before)


def commit_leftovers(worktree: Path, task: str, report: str, *, gitdir: str = "") -> List[str]:
    """Commit whatever the run left uncommitted, so the branch always carries the work.

    The first real run (2026-09-25) did the task and then had every commit denied: the
    model prefixed each one with `cd "<worktree>" &&` or `git -C "<worktree>"`, which no
    `git commit` allow rule matches. Allow-lists are the wrong layer for that habit;
    the harness owning the final commit makes it irrelevant.

    Returns the files held back because they look like secrets (left in the worktree).
    """
    git = functools.partial(_git, worktree, gitdir=gitdir)
    if not git("status", "--porcelain"):
        return []
    git("add", "-A")
    staged = git("diff", "--cached", "--name-only", "-z", "--diff-filter=d").split("\0")
    held = [rel for rel in staged if rel and _looks_secret(worktree, rel, gitdir)]
    if held:
        git("reset", "-q", "--pathspec-from-file=-", "--pathspec-file-nul", input="\0".join(held))
    if git("diff", "--cached", "--name-only"):
        message = f"praxis: {task[:70]}\n\n{report.strip()}\n\nCommitted by the praxis harness for the teammate run."
        git("commit", "-q", "-F", "-", input=message)  # stdin: no command-line length limit
    return held


_SUMMARY_KEYS = ("command", "description", "file_path", "path", "url", "query", "question", "pattern",
                 "skill", "prompt", "task", "notebook_path", "entity")


def summarize_call(name: str, inp: Dict[str, Any]) -> str:
    """One line a person can read in a feed: the command that ran, the path, the url, the query."""
    for key in _SUMMARY_KEYS:
        value = inp.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip().splitlines()[0][:100]
    for value in inp.values():
        if isinstance(value, str) and value.strip():
            return value.strip().splitlines()[0][:100]
    return ""


def _parse_stream_line(line: str, events: List[Dict[str, Any]], on_event,
                       info: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Feed one stream-json line: tool calls become events, results close them, and the init line's
    `apiKeySource` (what the run bills) lands in `info`. Returns the final result, if this was it."""
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(msg, dict):
        return None
    kind = msg.get("type")
    if kind == "result" or (kind is None and "result" in msg):
        return msg
    if kind == "system" and msg.get("subtype") == "init" and "apiKeySource" in msg and info is not None:
        info["api_key_source"] = str(msg["apiKeySource"])
        return None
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
                     "ok": None, "at": datetime.datetime.now(datetime.timezone.utc).isoformat(), "id": block.get("id", "")}
            events.append(event)
            if on_event:
                on_event(event)
        elif kind == "user" and block.get("type") == "tool_result":
            # Parallel calls come back keyed by id, in call order: match the id; recency only when there is none.
            target = block.get("tool_use_id")
            for event in reversed(events):
                if event["ok"] is None and (not target or event.get("id") == target):
                    event["ok"] = not block.get("is_error", False)
                    if on_event:
                        on_event(event)
                    break
    return None


# ── the run's process: its environment, its lifetime, and how it is stopped ─────
# Claude Code's own wording when the subscription runs out ("Claude AI usage limit reached|…",
# "5-hour limit reached ∙ resets 3pm", "You've hit your session limit").
_USAGE_LIMIT = re.compile(r"(usage|session|weekly|5-hour|opus) limit|hit your limit|limit reached", re.IGNORECASE)
LINGER_S = 10  # after its result line, claude gets this long to exit before it is stopped
# A credential by its name: tokens, secrets, passwords, API keys and PATs, DSNs, git askpass helpers, the ssh agent,
# webhook URLs (the URL is the key), database URLs and connection strings, auth headers (git's http.extraHeader).
_SECRET_ENV_NAME = re.compile(r"TOKEN|SECRET|PASSW|PASSPHRASE|ASKPASS|CREDENTIAL|API_?KEY|_KEY$|_KEY_|_PAT$|_PWD$|"
                              r"_AUTH$|_AUTH_|_DSN$|^PGPASS|WEBHOOK|DATABASE_URL|CONN(?:ECTION)?_?STR|"
                              r"EXTRAHEADER|AUTHORIZATION", re.IGNORECASE)
# git config set through the env: judged as key/value pairs (`_git_config_env`), since git stops at a missing number.
_GIT_CONFIG_ENV = re.compile(r"GIT_CONFIG_(COUNT|KEY_\d+|VALUE_\d+)$", re.IGNORECASE)
# scheme://user:password@host, or a password, token, key or signature in the query string (?sig=…, ?key=…)
_CREDENTIAL_IN_URL = re.compile(r"://[^/\s@]+@|[?&;][\w.-]*(?:pass|pwd|secret|token|key|sig|auth|credential)[\w.-]*=",
                                re.IGNORECASE)
_BILLING_ENV = ("CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
_KEEP_ENV = ("CLAUDE_CODE_OAUTH_TOKEN",)
# What a push or fetch may need to log in to origin (a `gh auth git-credential` helper, an askpass, the ssh agent).
_GIT_LOGIN_ENV = ("GITHUB_TOKEN", "GH_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN",
                  "GIT_ASKPASS", "SSH_ASKPASS", "SSH_AUTH_SOCK", "GCM_CREDENTIAL_STORE")


def _is_credential(name: str, value: str) -> bool:
    return bool(_SECRET_ENV_NAME.search(name) or _CREDENTIAL_IN_URL.search(value) or _KEY_MATERIAL.search(value))


def scrubbed_env(environ: Optional[Dict[str, str]] = None, keep: Sequence[str] = ()) -> Dict[str, str]:
    """`environ` (this process's by default) minus every variable that holds a credential: by name
    (…_TOKEN, …_SECRET, …_KEY, …_PAT, PGPASSWORD, DATABASE_URL, …_WEBHOOK_URL, GIT_ASKPASS, SSH_AUTH_SOCK…)
    or by value, whatever the name (a login or a secret in a URL, like HTTPS_PROXY=http://user:pw@proxy or
    ?sig=…, or key material like ghp_…). Names in `keep` stay. git config from the env keeps working, minus its
    credentials (`_git_config_env`). A run and the approve gate both execute code the bot wrote, so both get this.
    """
    environ = os.environ if environ is None else environ
    kept = {k.upper() for k in keep}
    env = {k: v for k, v in environ.items()
           if not _GIT_CONFIG_ENV.match(k) and (k.upper() in kept or not _is_credential(k, v))}
    return {**env, **_git_config_env(environ)}


def _git_config_env(environ: Dict[str, str]) -> Dict[str, str]:
    """The git config the env sets (GIT_CONFIG_COUNT, GIT_CONFIG_KEY_<n>, GIT_CONFIG_VALUE_<n>) minus each entry
    that carries a credential (credential.helper, http.extraHeader, a login in a url.<base>.insteadOf), numbered
    again from 0: git refuses to run at all when a key it counts is missing."""
    try:
        count = int(environ.get("GIT_CONFIG_COUNT") or 0)
    except ValueError:
        return {}
    pairs = []
    for i in range(count):
        key, value = environ.get(f"GIT_CONFIG_KEY_{i}"), environ.get(f"GIT_CONFIG_VALUE_{i}")
        if key is None or value is None:
            break  # where git itself stops
        if not _is_credential(key, f"{key} {value}"):
            pairs.append((key, value))
    env = {f"GIT_CONFIG_{kind}_{i}": text for i, pair in enumerate(pairs) for kind, text in zip(("KEY", "VALUE"), pair)}
    return {**env, "GIT_CONFIG_COUNT": str(len(pairs))} if pairs else {}


def _child_env(env: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """The run's environment: this process's, scrubbed of every credential (`scrubbed_env`).

    A run has no use for GITHUB_TOKEN (the harness pushes from this process, after an
    approval) or a provider key; and under `-p` an ANTHROPIC_API_KEY, an auth token or a
    Bedrock/Vertex switch silently moves the run off the subscription onto per-token
    billing. CLAUDE_CODE_OAUTH_TOKEN stays: it *is* the subscription login. A caller's
    `env` replaces the scrubbed copy. Either way: the run's own git commits skip the repo's
    hooks (for the reason `_git` gives); git gets no stored login (credential.helper is
    reset), no password prompt and no ssh, so an allowed tool that runs code cannot push
    with the founder's GitHub login or ssh key; and the founder's claude.ai connectors
    (Gmail, Drive…) never load.
    """
    if env is None:
        env = {k: v for k, v in scrubbed_env(keep=_KEEP_ENV).items() if k.upper() not in _BILLING_ENV}
    env = dict(env)
    n = int(env.get("GIT_CONFIG_COUNT") or 0)
    env.update({"GIT_CONFIG_COUNT": str(n + 2),
                f"GIT_CONFIG_KEY_{n}": "core.hooksPath", f"GIT_CONFIG_VALUE_{n}": _no_hooks_dir(),
                f"GIT_CONFIG_KEY_{n + 1}": "credential.helper", f"GIT_CONFIG_VALUE_{n + 1}": "",
                "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "file:https",
                "ENABLE_CLAUDEAI_MCP_SERVERS": "false", "NoDefaultCurrentDirectoryInExePath": "1"})
    return env


class _BasicLimits(ctypes.Structure):  # JOBOBJECT_BASIC_LIMIT_INFORMATION
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", ctypes.c_uint32), ("SchedulingClass", ctypes.c_uint32)]


class _ExtendedLimits(ctypes.Structure):  # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    _fields_ = [("BasicLimitInformation", _BasicLimits), ("IoInfo", ctypes.c_uint64 * 6),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


@functools.lru_cache(maxsize=None)
def _kernel32():
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = ctypes.c_void_p
    k32.CreateJobObjectW.restype = handle
    k32.CreateJobObjectW.argtypes = (ctypes.c_void_p, ctypes.c_wchar_p)
    k32.SetInformationJobObject.argtypes = (handle, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32)
    k32.AssignProcessToJobObject.argtypes = (handle, handle)
    k32.TerminateJobObject.argtypes = (handle, ctypes.c_uint)
    k32.CloseHandle.argtypes = (handle,)
    return k32


def _tie_to_this_process(proc: subprocess.Popen) -> Optional[int]:
    """Windows: put claude in a kill-on-close Job. What it starts joins the Job, and the Job
    dies with its last handle, which only this process holds: when the run ends, or praxis
    exits by any route (Ctrl+C, a crash, End task), nothing the run started keeps working —
    or spending — unobserved. POSIX gets a process group instead (no parent-death tie)."""
    if os.name != "nt":
        return None
    k32 = _kernel32()
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return None
    info = _ExtendedLimits()
    info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))  # 9: extended limits
            and k32.AssignProcessToJobObject(job, int(proc._handle))):
        k32.CloseHandle(job)
        return None
    return job


def _kill_tree(proc: subprocess.Popen, job: Optional[int]) -> None:
    """Stop claude and every process it started: a timeout or a cancel leaves nothing running in the worktree."""
    if os.name == "nt":
        try:
            taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            subprocess.run([taskkill, "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if job:
            _kernel32().TerminateJobObject(job, 1)  # also the ones whose parent already exited
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


def _watch(proc: subprocess.Popen, job: Optional[int], timeout_s: float, cancel: Optional[threading.Event],
           done: threading.Event, stopped: List[str]) -> None:
    deadline = time.monotonic() + timeout_s
    while not done.wait(0.2):
        if cancel is not None and cancel.is_set():
            stopped.append("cancelled")
        elif time.monotonic() >= deadline:
            stopped.append("timeout")
        else:
            continue
        _kill_tree(proc, job)
        return


def _stream(proc: subprocess.Popen, brief: str, events: List[Dict[str, Any]], on_event,
            info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Hand claude its brief, then read the feed up to the result line — or up to an init line that
    says the run bills something other than the subscription."""
    try:
        proc.stdin.write(brief)
        proc.stdin.close()
    except OSError:  # claude exited without reading its brief: its exit code and stderr say why
        pass
    for line in proc.stdout:
        try:
            got = _parse_stream_line(line, events, on_event, info)
        except Exception as exc:  # noqa: BLE001 — one odd line is a log line, not a failed run
            sys.stderr.write(f"[praxis-teammate] unparsed stream line ({exc}): {line[:120]!r}\n")
            continue
        if got is not None:
            return got  # the result is in: a child still holding stdout open must not turn it into a timeout
        if _off_subscription(info):
            return None  # it is about to bill per token: stopped before its first turn
    return None


def _off_subscription(info: Dict[str, Any]) -> bool:
    """claude's init line named an API key ('ANTHROPIC_API_KEY', 'apiKeyHelper', '/login managed key'): per-token billing."""
    return info.get("api_key_source", "none") != "none"


def _from_final(final: Dict[str, Any], exited_ok: bool, stderr: str, budget_usd: float,
                events: List[Dict[str, Any]]) -> RunResult:
    subtype = str(final.get("subtype") or "success")
    ok = not final.get("is_error", False) and subtype == "success" and exited_ok
    report = str(final.get("result") or "")
    if not report and subtype != "success":  # error results carry `errors`, not `result`
        errors = "; ".join(str(e) for e in final.get("errors") or [])
        report = f"claude stopped: {subtype}" + (f" — {errors}" if errors else "")
    cost = float(final.get("total_cost_usd", 0) or 0)
    if cost > budget_usd:
        report += (f"\n\n_Spent ${cost:.2f} against a ${budget_usd:.2f} cap: Claude Code checks the cap between "
                   f"turns, so one turn can go over it._")
    kind = "" if ok else ("budget" if subtype == "error_max_budget_usd"
                          else "usage_limit" if _USAGE_LIMIT.search(f"{report}\n{stderr}") else "claude_error")
    return RunResult(ok=ok, report=report, session_id=final.get("session_id", ""),
                     turns=int(final.get("num_turns", 0) or 0), cost_usd=cost,
                     denials=len(final.get("permission_denials") or []), events=events, error_kind=kind)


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
    cancel: Optional[threading.Event] = None,
    env: Optional[Dict[str, str]] = None,
    settings: Optional[Dict[str, Any]] = None,
) -> RunResult:
    """One `claude -p` run over the brief, streamed so the feed is live. Timeouts and errors are results, never raises.

    Setting `cancel` stops claude and everything it started. The run sees `_child_env(env)`. `settings` reach claude
    as `--settings` JSON, above the founder's and the project's own.
    """
    if cancel is not None and cancel.is_set():
        return RunResult(ok=False, report="cancelled before claude started", error_kind="cancelled")
    exe = list(claude)
    if len(exe) == 1 and not os.path.isabs(exe[0]):
        found = which(exe[0])
        if not found:
            return RunResult(ok=False, error_kind="harness",
                             report=f"could not find {exe[0]!r} on PATH (the current directory is never searched)")
        exe = [found]
    # A run allowed no MCP server loads none of their tools: a failed discovery fails closed.
    no_mcp = [] if any(a.startswith("mcp__") for a in allow) else ["mcp__*"]
    cmd = [*exe, "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
           "--max-budget-usd", str(budget_usd),
           "--allowedTools", ",".join([*DEFAULT_ALLOWED, *allow]),
           "--disallowedTools", ",".join([*NEVER_ALLOWED, *deny, *no_mcp])]
    if settings:
        cmd += ["--settings", json.dumps(settings, separators=(",", ":"))]
    if model:
        cmd += ["--model", model]
    events: List[Dict[str, Any]] = []
    info: Dict[str, Any] = {}
    with tempfile.TemporaryFile() as err:  # a file, not a pipe: a chatty stderr can never fill a buffer and stall claude
        try:
            proc = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
                                    text=True, encoding="utf-8", errors="replace", env=_child_env(env),
                                    start_new_session=True)  # POSIX: one process group, killed as one
        except OSError as exc:
            return RunResult(ok=False, report=f"could not start claude: {exc}", error_kind="harness")
        job = _tie_to_this_process(proc)
        stopped: List[str] = []
        done = threading.Event()
        watcher = threading.Thread(target=_watch, args=(proc, job, timeout_s, cancel, done, stopped), daemon=True)
        watcher.start()
        final, lingered = None, False
        try:
            final = _stream(proc, brief, events, on_event, info)
            if final is None and _off_subscription(info):
                _kill_tree(proc, job)
            try:
                proc.wait(timeout=LINGER_S if final is not None else None)
            except subprocess.TimeoutExpired:  # it reported and then hung (an MCP child keeping it alive)
                lingered = True
                _kill_tree(proc, job)
                proc.wait()
        finally:
            done.set()
            watcher.join()
            if proc.poll() is None or os.name != "nt":  # POSIX: also whatever the run left in its group
                _kill_tree(proc, job)
            if job:
                _kernel32().CloseHandle(job)  # kill-on-close: whatever the run left running ends here
            for pipe in (proc.stdin, proc.stdout):
                try:
                    pipe.close()
                except OSError:
                    pass
        err.seek(0)
        stderr = err.read().decode("utf-8", "replace")
    source = info.get("api_key_source", "")
    if final is None and _off_subscription(info):
        result = RunResult(ok=False, error_kind="billing", events=events, report=(
            f"Stopped before its first turn: claude was about to bill {source!r} per token instead of your Claude "
            "subscription. Unset ANTHROPIC_API_KEY or apiKeyHelper (in your env, ~/.claude/settings.json, or this "
            "repo's .claude/settings.json), or log in with your subscription (`claude /login`)."))
    elif final is not None:
        # The result is in: a timeout or cancel that only cut its linger does not undo what claude reported.
        result = _from_final(final, proc.returncode == 0 or lingered or bool(stopped), stderr, budget_usd, events)
    elif stopped == ["cancelled"]:
        result = RunResult(ok=False, report="cancelled (cost unknown: claude was stopped before it reported one)",
                           error_kind="cancelled", events=events, cost_known=False)
    elif stopped == ["timeout"]:
        result = RunResult(ok=False, error_kind="timeout", events=events, cost_known=False,
                           report=f"timed out after {timeout_s}s (cost unknown: claude was stopped before it reported one)")
    else:
        result = RunResult(ok=False, report=f"claude exited {proc.returncode} without a result:\n{stderr[-800:]}",
                           error_kind="usage_limit" if _USAGE_LIMIT.search(stderr) else "claude_error", events=events,
                           cost_known=False)
    result.api_key_source = source
    return result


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
    cancel: Optional[threading.Event] = None,
    brain_context: bool = True,
    on_start: Optional[Callable[[RunResult], None]] = None,
    **run_kwargs,
) -> RunResult:
    """Brief → worktree → headless run → record. Returns the branch even when the run failed.

    Never raises once the worktree exists: a git failure after the run is report text with
    error_kind 'harness', and the run is always recorded when `log_path` is given.
    `brain_context=False` keeps the compiled brain out of the brief (a partner-data opt-out).
    Before claude starts, `on_start` gets the run's branch, worktree and base commit and the log
    gets a 'started' row: a run cut short by a crash or End task can still be found and discarded.
    """
    extra_allow, deny = expand_tools(profiles)
    allow = [*allow, *extra_allow]
    tools = [t for t in (*DEFAULT_ALLOWED, *allow) if t not in deny]
    egress = any(name in _EGRESS_PROFILES for name in profiles)
    context_md = "Team context: withheld for this run."
    if brain_context:
        context = server.call_tool("get_context", {"task": task})
        if egress:  # a claim's object is a verbatim line of its evidence: not one from a file this run may not Read
            context = {**context, "claims": [c for c in context.get("claims") or [] if not _cites_private(c)]}
        context_md = render_context(context)
    brief = build_brief(task, context_md, source, tools=tools)
    if egress:  # it runs no git (see PRIVATE_PATHS)
        brief += ("\nThis run can reach the web, so it runs no git at all: leave your work uncommitted; "
                  "the harness commits it.\n")
    if brief_prefix:
        brief = brief_prefix.rstrip() + "\n\n" + brief
    if extra_rules:
        brief = brief.rstrip() + "\n\n" + extra_rules.strip() + "\n"
    repo = Path(_git(repo, "rev-parse", "--show-toplevel"))  # a subdirectory still means the repo's root
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M%S")
    branch = f"praxis/{slug(task)}-{stamp}-{uuid.uuid4().hex[:6]}"
    base_sha = _git(repo, "rev-parse", "HEAD")
    worktree = worktree_add(repo, branch, base_sha)
    meta: Dict[str, Any] = {"task": task, "source": source, "branch": branch, "worktree": str(worktree),
                            "base_sha": base_sha, "gitdir": "", "profiles": list(profiles), "tools": tools, "bot": bot}
    try:
        meta["gitdir"] = _git(worktree, "rev-parse", "--path-format=absolute", "--git-dir")  # before the run can touch it
        started = RunResult(ok=False, report="started: claude is working on it", cost_known=False,
                            at=datetime.datetime.now(datetime.timezone.utc).isoformat(), **meta)
        if log_path is not None:
            record_run(started, log_path, phase="started")
        if on_start is not None:
            on_start(started)
        settings = _egress_settings(allow, repo, worktree) if egress else None
        result = run_headless(brief, worktree, allow=allow, deny=deny, cancel=cancel, settings=settings, **run_kwargs)
    except Exception as exc:  # noqa: BLE001 — run_headless reports rather than raises; if anything here does, still record
        result = RunResult(ok=False, report=f"harness error: {exc}", error_kind="harness")
    for key, value in meta.items():
        setattr(result, key, value)
    try:
        _finish(result, worktree)
    finally:
        result.at = datetime.datetime.now(datetime.timezone.utc).isoformat()
        if log_path is not None:
            record_run(result, log_path)
    return result


def _harness_failed(result: RunResult, what: str, exc: BaseException) -> None:
    result.ok = False
    result.error_kind = result.error_kind or "harness"
    result.report = f"{result.report.rstrip()}\n\n[harness] {what}: {_git_error(exc)}".lstrip()


def _finish(result: RunResult, worktree: Path) -> None:
    """Check the worktree still points at its own git dir, commit the leftovers, count the branch.
    A git failure here is said in the report, never raised."""
    if result.gitdir and _points_at(worktree) != _norm(result.gitdir):
        try:
            _restore_pointer(worktree, result.gitdir)
            done = "put it back"
        except OSError as exc:
            done = f"could not put it back ({exc})"
        result.ok, result.error_kind = False, result.error_kind or "harness"
        result.report = (f"{result.report.rstrip()}\n\n[harness] The run rewrote this worktree's .git file to point "
                         f"at another git dir; I {done} and used the real one. Read every change on this branch "
                         "before trusting any of it.").lstrip()
    # A run that did not finish cleanly has an error, not a report, to say (a usage limit's "…limit reached|<epoch>").
    body = result.report if result.ok else (f"The run did not finish cleanly ({result.error_kind or 'error'}): this is "
                                            "the work it left, possibly incomplete.")
    try:
        result.held = commit_leftovers(worktree, result.task, body, gitdir=result.gitdir)
        if result.held:
            result.report += ("\n\nLeft uncommitted because they look like secrets (still in the worktree): "
                              + ", ".join(result.held))
    except Exception as exc:  # noqa: BLE001 — a paid run's report outlives a failed commit
        _harness_failed(result, "could not commit the run's leftover work", exc)
    try:
        result.commits = commits_ahead(worktree, result.base_sha, gitdir=result.gitdir)
    except Exception as exc:  # noqa: BLE001
        _harness_failed(result, "could not count the branch's commits", exc)


def record_run(result: RunResult, log_path: Path, *, phase: str = "finished") -> None:
    """One JSON row per phase: 'started' before claude starts, 'finished' after. A run with no 'finished' row was cut short."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({**asdict(result), "phase": phase}) + "\n")


def render_report(result: RunResult) -> str:
    status = "finished" if result.ok else "FAILED"
    cost = f"${result.cost_usd:.2f}" if result.cost_known else "cost unknown"
    head = f"**Teammate run {status}** — branch `{result.branch}`, {result.commits} commit(s), " \
           f"{result.turns} turn(s), {cost}"
    if result.denials:
        head += f", {result.denials} tool call(s) denied (allow-list them with --allow)"
    return f"{head}\n\n{result.report.strip()}\n\n_session {result.session_id}_" if result.session_id \
        else f"{head}\n\n{result.report.strip()}"


def _main_clone(result: RunResult) -> Path:
    """The main clone's git dir, where a run's fetch and push happen. A worktree's git dir is
    `<main git dir>/worktrees/<id>`, so it is found without reading anything the run could have
    written (its `.git` file, its git dir's commondir or config.worktree), once the `.git` file is
    checked to still name the git dir recorded before the run."""
    admin = Path(result.gitdir)
    if not result.gitdir or admin.parent.name != "worktrees":
        raise ValueError("This run has no recorded git dir, so I cannot tell which clone it belongs to. "
                         "Push the branch yourself.")
    _check_pointer(Path(result.worktree), result.gitdir)
    return admin.parent.parent


def _main_git(result: RunResult, *args: str, creds: bool = False) -> str:
    main = _main_clone(result)
    return _git(main, f"--git-dir={main}", *args, creds=creds)


def _is_private(path: str) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in PRIVATE_PATHS)


def _refuse_unpushed_base(result: RunResult, base: str) -> None:
    """The run's branch was cut from the local checkout's HEAD: it carries every commit the founder has not pushed."""
    if not result.base_sha:
        raise ValueError("This run has no recorded base commit, so I cannot tell what else a push would publish. "
                         "Push the branch yourself, or approve with force.")
    span = f"refs/remotes/origin/{base}..{result.base_sha}"
    try:
        _main_git(result, "fetch", "-q", "origin", f"+refs/heads/{base}:refs/remotes/origin/{base}", creds=True)
        extra = int(_main_git(result, "rev-list", "--count", span) or 0)
        touched = _main_git(result, "log", "--format=", "--name-only", "-z", span).split("\0") if extra else []
    except (subprocess.CalledProcessError, OSError, ValueError) as exc:
        raise ValueError(f"Could not compare this run with origin/{base}: {_git_error(exc)}") from exc
    if extra:
        private = sorted({p.strip() for p in touched if p.strip() and _is_private(p.strip())})
        named = (f", including private files: {', '.join(private[:10])}"
                 + (f" and {len(private) - 10} more" if len(private) > 10 else "")) if private else ""
        raise ValueError(f"Your local branch has {extra} commit(s) not on origin/{base}; pushing this run would "
                         f"publish them too{named}. Push them first, or approve with force.")


def push_and_open_pr(repo_slug: str, result: RunResult, base: str, token: str, *,
                     allow_unpushed_base: bool = False) -> str:
    """Push the run's branch and open the PR, on an explicit approval only. Returns the PR URL.

    ValueError: nothing was pushed (unpushed local commits under the branch, a worktree whose
    `.git` file was rewritten, or the push failed). RuntimeError('PUSHED_NO_PR: …'): the branch
    IS on origin but the PR is not open. The push runs from the main clone (`_main_clone`).
    """
    import urllib.error
    import urllib.request

    _main_clone(result)  # no recorded git dir, or a rewritten `.git` file: said before anything else
    if not allow_unpushed_base:
        _refuse_unpushed_base(result, base)
    try:
        _main_git(result, "push", "-u", "origin", result.branch, creds=True)
    except (subprocess.CalledProcessError, OSError) as exc:
        raise ValueError(f"git push failed: {_git_error(exc)}") from exc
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
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8")).get("html_url", "")
    except (urllib.error.URLError, OSError, ValueError) as exc:
        detail = str(exc)
        if isinstance(exc, urllib.error.HTTPError):
            try:
                detail = f"{exc.code} {exc.read().decode('utf-8', 'replace')}"
            except OSError:
                pass
        raise RuntimeError(f"PUSHED_NO_PR: branch {result.branch} is on origin, but opening the PR failed: "
                           f"{detail[:500]}") from exc
