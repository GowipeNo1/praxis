"""praxis bot — Eldrion's @grok, and the teammate behind it (ADR-0030).

    praxis bot ask "who approves a migration?"             # answer from the local brain
    praxis bot do "add a --json flag to verify" --repo-path .   # a teammate does it on a fresh branch
    praxis bot watch owner/repo                            # answer members' @praxis questions (printed here)
    praxis bot watch owner/repo --repo-path ~/src/repo --allow-tasks   # and run the owner's @praxis do: tasks
    praxis bot watch owner/repo ... --reply                # and post the answers / run reports as comments

Answers run on this machine: the local brain artifact, optional local Ollama for phrasing.
A `do` run is headless `claude -p` on your own subscription, so its brief (the task and its
brain context) and every file the run reads go to Anthropic; --no-brain-context keeps the brain
out of the brief. Nothing is posted without --reply, and watch never pushes: a run's branch
waits on this machine until you review and push it.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import time
import urllib.parse
from pathlib import Path
from typing import List, Optional

import typer

from praxis.brain import bot as _bot
from praxis.brain import teammate as _tm

app = typer.Typer(help="The company brain answering when tagged in a thread, and the teammate that does the work.")

_MODEL = typer.Option(None, "--model", envvar="PRAXIS_BOT_MODEL",
                      help="Local Ollama model for phrasing answers (optional).")
_REPO_PATH = typer.Option(None, "--repo-path", help="Local clone a teammate works in (needed for do: tasks).")
_BUDGET = typer.Option(5.0, "--budget", help="Soft cap in USD per teammate run: Claude Code checks it between "
                                                "turns, so one turn can take a run over it.")
_TIMEOUT = typer.Option(1800, "--timeout", help="Max seconds per teammate run.")
_ALLOW = typer.Option(None, "--allow", help='Extra tools a run may use without prompting, e.g. "Bash(pytest*)".')
_PROFILE = typer.Option(None, "--profile", help="Tool profile for runs (repeatable): web, scrape, ecc, mcp.")
_NO_BRAIN = typer.Option(False, "--no-brain-context",
                         help="Keep the compiled brain out of a run's brief. The task and the files it reads still "
                              "go to Anthropic.")


def _server():
    from praxis.brain.artifact import load_artifact
    from praxis.brain.mcp_server import BrainMCPServer
    from praxis.errors import BrainError
    from praxis.paths import get_brain_dir

    try:
        brain = load_artifact(get_brain_dir(), verify=True)
    except BrainError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"[praxis-bot] brain: {brain.manifest.claims} claims", err=True)
    return BrainMCPServer(brain)


def _runs_log() -> Path:
    from praxis.paths import get_brain_dir
    return get_brain_dir().parent / "teammate_runs.jsonl"


@app.command()
def ask(question: str, model: Optional[str] = _MODEL) -> None:
    """Answer one question from the local brain, evidence cited."""
    server = _server()
    typer.echo(_bot.render(question, server.call_tool("ask", {"question": question}), model))


@app.command()
def do(
    task: str,
    repo_path: Path = typer.Option(Path("."), "--repo-path"),
    budget: float = _BUDGET,
    timeout: int = _TIMEOUT,
    allow: Optional[List[str]] = _ALLOW,
    profile: Optional[List[str]] = _PROFILE,
    no_brain_context: bool = _NO_BRAIN,
) -> None:
    """Hand one task to a teammate: fresh branch in this repo, headless run, report. Never pushes.

    The run is headless `claude -p`: its brief and every file it reads go to Anthropic.
    """
    result = _tm.run_task(_server(), task, repo_path.resolve(), log_path=_runs_log(),
                          budget_usd=budget, timeout_s=timeout, allow=allow or [], profiles=profile or [],
                          brain_context=not no_brain_context)
    typer.echo(_tm.render_report(result))
    typer.echo(f"\nReview it:  git -C {result.worktree} log --stat", err=True)
    raise typer.Exit(0 if result.ok else 1)


@app.command()
def ui(
    port: int = typer.Option(8787, "--port"),
    repo_path: Optional[Path] = _REPO_PATH,
    model: Optional[str] = _MODEL,
    budget: float = _BUDGET,
    timeout: int = _TIMEOUT,
    allow: Optional[List[str]] = _ALLOW,
    profile: Optional[List[str]] = _PROFILE,
    base: str = typer.Option("main", "--base", help="PR base branch for approved runs."),
    daily_cap: float = typer.Option(20.0, "--daily-cap", min=0.0,
                                    help="No new run starts once today's spend reaches this many USD."),
    max_concurrent: int = typer.Option(2, "--max-concurrent", min=1, help="Runs at once; the rest wait queued."),
    gate: Optional[str] = typer.Option(None, "--gate",
                                       help='Command that must pass in a run\'s worktree before Approve pushes it, '
                                            'e.g. "pytest -q".'),
    run_model: Optional[str] = typer.Option(None, "--run-model",
                                            help="Claude model for the UI's runs, e.g. sonnet."),
    no_routines: bool = typer.Option(False, "--no-routines", help="Start with every routine paused."),
    no_brain_context: bool = _NO_BRAIN,
) -> None:
    """Open the local web UI: bots with jobs, a thread per bot, live feeds, approvals, routines, and the brain."""
    from praxis.brain.ui_server import serve

    serve(_server(), port=port, repo_path=repo_path.resolve() if repo_path else None, model=model,
          runs_log=_runs_log(), base_branch=base,
          daily_cap_usd=daily_cap, max_concurrent=max_concurrent, gate_cmd=gate,
          run_model=run_model, routines_paused=no_routines,
          run_kwargs={"budget_usd": budget, "timeout_s": timeout, "allow": allow or [], "profiles": profile or [],
                      "brain_context": not no_brain_context})


_REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
_ASKERS = {"OWNER", "MEMBER", "COLLABORATOR"}
_PER_PAGE = 100  # GitHub's max; every page is read
# Each poll re-reads the minute before it started: clock skew can't drop a comment, `seen` dedupes the overlap.
_OVERLAP = datetime.timedelta(seconds=60)


def _utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


def _cursor(when: datetime.datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def _state_path(repo: str) -> Path:
    from praxis.paths import get_brain_dir
    return get_brain_dir().parent / f"bot_state.{repo.replace('/', '__')}.json"


def _load_state(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, ValueError) as exc:  # starting from now replays nothing, which is the safe side
        typer.echo(f"[praxis-bot] unreadable {path.name} ({exc}); watching from now", err=True)
        return {}


def _save_state(path: Path, seen: set, since: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"seen": sorted(seen)[-5000:], "since": since}), encoding="utf-8")
    os.replace(tmp, path)  # atomic: a restart never reads half a file


def _fetch_comments(repo: str, since: str, token: Optional[str]) -> list:
    """The repo-wide comments feed updated since the cursor, oldest first, every page, each comment once.

    Pages by cursor (the next page starts at the last comment's updated_at), not by offset: a
    comment edited mid-fetch moves to the end of the feed, so offsets would read it twice and skip
    the one that slid onto a page already read. The overlap is deduped by id; the newest copy wins.
    """
    from praxis.connectors.github_threads import GITHUB_API, _get

    by_id, page = {}, 1
    while True:
        query = urllib.parse.urlencode({"sort": "updated", "direction": "asc", "since": since,
                                        "per_page": _PER_PAGE, "page": page})
        batch = _get(f"{GITHUB_API}/repos/{repo}/issues/comments?{query}", token)
        for comment in batch:
            by_id.pop(comment.get("id"), None)
            by_id[comment.get("id")] = comment
        if len(batch) < _PER_PAGE:
            return list(by_id.values())
        last = batch[-1].get("updated_at") or since
        # ponytail: a full page stamped in one second can't move the cursor; offsets only then.
        page, since = (page + 1 if last == since else 1), last


def _skip_reason(mention: dict, trusted: set, allow_tasks: bool) -> str:
    """'' when this author may do this; otherwise why not. Deny by default: on a public repo, commenters are strangers."""
    vouched = mention["author"].lower() in trusted
    if mention["kind"] == "do":
        if not allow_tasks:
            return "do: tasks are off (start watch with --allow-tasks)"
        if mention["edited"]:  # GitHub names the author, not whoever with write access edited the comment
            return "do: tasks never run from an edited comment; post the task as a new comment"
        if not (vouched or mention["association"] == "OWNER"):
            return "do: tasks run only for the repo owner or --allow-author logins"
        return ""
    if not (vouched or mention["association"] in _ASKERS):
        return "questions are answered only for owners, members, collaborators or --allow-author logins"
    return ""


@app.command()
def watch(
    repo: str = typer.Argument(..., help="owner/repo to watch for mentions."),
    handle: str = typer.Option(_bot.DEFAULT_HANDLE, "--handle"),
    reply: bool = typer.Option(False, "--reply", help="Post answers and run reports as comments. Never pushes."),
    interval: int = typer.Option(60, "--interval", help="Poll seconds."),
    once: bool = typer.Option(False, "--once", help="One poll, then exit."),
    allow_tasks: bool = typer.Option(False, "--allow-tasks",
                                     help="Run `@praxis do:` tasks (paid Claude runs) for the owner / --allow-author."),
    allow_author: Optional[List[str]] = typer.Option(None, "--allow-author",
                                                     help="GitHub login trusted like the repo owner (repeatable)."),
    model: Optional[str] = _MODEL,
    repo_path: Optional[Path] = _REPO_PATH,
    budget: float = _BUDGET,
    timeout: int = _TIMEOUT,
    allow: Optional[List[str]] = _ALLOW,
    profile: Optional[List[str]] = _PROFILE,
    no_brain_context: bool = _NO_BRAIN,
) -> None:
    """Poll a repo's issue/PR comments: answer members' `@praxis <question>`, run the owner's `@praxis do: <task>`.

    Questions are answered for OWNER / MEMBER / COLLABORATOR; `do:` runs only with --allow-tasks
    and only for OWNER (or --allow-author). Anyone else is skipped with a note on stderr.
    """
    if not _REPO.match(repo):
        typer.echo("repo must look like owner/name.", err=True)
        raise typer.Exit(1)
    if not re.fullmatch(r"@[\w-]+", handle):  # replies quiet @mentions, so they can never read back as one
        typer.echo("--handle must be an @mention like @praxis.", err=True)
        raise typer.Exit(1)
    token = os.environ.get("GITHUB_TOKEN")
    if reply and not token:
        typer.echo("--reply needs GITHUB_TOKEN in the environment.", err=True)
        raise typer.Exit(1)

    state_path = _state_path(repo)
    state = _load_state(state_path)
    seen = set(state.get("seen", []))
    since = state.get("since") or _cursor(_utcnow())
    trusted = {a.lower() for a in allow_author or []}
    server = _server()

    while True:
        poll_started = _utcnow()  # the next cursor: whatever lands while we work is read next poll
        try:
            comments = _fetch_comments(repo, since, token)
        except Exception as exc:  # noqa: BLE001 — a network blip must not kill the daemon; the cursor stays put
            typer.echo(f"[praxis-bot] poll failed, retrying from the same cursor: {exc}", err=True)
            if once:
                raise typer.Exit(1)
            time.sleep(interval)
            continue
        # ponytail: one run at a time, in arrival order; a queue when two people tag it in the same minute.
        for mention in _bot.find_mentions(comments, handle, seen):
            # Claim before working: a crash, a failed reply or a restart never pays for one comment twice.
            seen.add(mention["id"])
            _save_state(state_path, seen, since)
            reason = _skip_reason(mention, trusted, allow_tasks)
            if reason:
                typer.echo(f"[praxis-bot] skipped comment {mention['id']} by @{mention['author']} "
                           f"({mention['association']}): {reason}", err=True)
                continue
            try:
                number = int(mention["issue_url"].rsplit("/", 1)[-1])
                if mention["kind"] == "do":
                    body = _run(server, mention["question"], repo_path, f"https://github.com/{repo}/issues/{number}",
                                budget, timeout, allow or [], profile or [], brain_context=not no_brain_context)
                else:
                    body = _bot.render(mention["question"],
                                       server.call_tool("ask", {"question": mention["question"]}), model)
                typer.echo(f"\n--- #{number} @{mention['author']} [{mention['kind']}]: {mention['question']}\n{body}")
                if reply:
                    posted = _bot.post_comment(repo, number, body, token)
                    if posted.get("id") is not None:  # posted as the founder (a User): never read back as a mention
                        seen.add(posted["id"])
                        _save_state(state_path, seen, since)
                    typer.echo(f"[praxis-bot] replied on #{number}", err=True)
            except Exception as exc:  # noqa: BLE001 — one bad comment must not stop the rest
                typer.echo(f"[praxis-bot] comment {mention['id']} failed: {exc}", err=True)
        since = _cursor(poll_started - _OVERLAP)
        _save_state(state_path, seen, since)
        if once:
            return
        time.sleep(interval)


def _run(server, task, repo_path, source, budget, timeout, allow, profiles=(), brain_context=True) -> str:
    """One teammate run for a mention. Never pushes: the branch waits on this machine for review."""
    if repo_path is None:
        return "I can answer questions here, but running tasks needs `praxis bot watch --repo-path <clone>`."
    result = _tm.run_task(server, task, repo_path.resolve(), source=source, log_path=_runs_log(),
                          budget_usd=budget, timeout_s=timeout, allow=allow, profiles=list(profiles),
                          brain_context=brain_context)
    body = _tm.render_report(result)
    if result.commits:
        # The worktree path (OS username included) stays on this machine; the public reply names only the branch.
        typer.echo(f"[praxis-bot] review: git -C {result.worktree} log --stat ; "
                   f"ship it yourself: git -C {result.worktree} push -u origin {result.branch}", err=True)
        outcome = "" if result.ok else "The run did not finish cleanly. "
        body += f"\n\n{outcome}Branch `{result.branch}` is waiting locally for review by the maintainer; nothing was pushed."
    return body + "\n\n" + (_bot.TEAMMATE_FOOTER if brain_context else _bot.TEAMMATE_FOOTER_NO_BRAIN)
