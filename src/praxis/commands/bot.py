"""praxis bot — Eldrion's @grok, and the teammate behind it (ADR-0030).

    praxis bot ask "who approves a migration?"             # answer from the local brain
    praxis bot do "add a --json flag to verify" --repo-path .   # a teammate does it on a fresh branch
    praxis bot watch owner/repo --repo-path ~/src/repo     # answer @praxis questions, run @praxis do: tasks
    praxis bot watch owner/repo --repo-path ... --reply    # and post answers / push branches / open PRs

Runs entirely on this machine: local brain artifact, headless `claude -p` on your own
subscription, optional local Ollama for phrasing. Nothing is pushed or posted without --reply.
"""
from __future__ import annotations

import datetime
import json
import os
import time
from pathlib import Path
from typing import List, Optional

import typer

from praxis.brain import bot as _bot
from praxis.brain import teammate as _tm

app = typer.Typer(help="The company brain answering when tagged in a thread, and the teammate that does the work.")

_MODEL = typer.Option(None, "--model", envvar="PRAXIS_BOT_MODEL",
                      help="Local Ollama model for phrasing answers (optional).")
_REPO_PATH = typer.Option(None, "--repo-path", help="Local clone a teammate works in (needed for do: tasks).")
_BUDGET = typer.Option(5.0, "--budget", help="Max USD per teammate run.")
_TIMEOUT = typer.Option(1800, "--timeout", help="Max seconds per teammate run.")
_ALLOW = typer.Option(None, "--allow", help='Extra tools a run may use without prompting, e.g. "Bash(pytest*)".')
_PROFILE = typer.Option(None, "--profile", help="Tool profile for runs (repeatable): web, scrape, ecc, mcp.")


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
) -> None:
    """Hand one task to a teammate: fresh branch in this repo, headless run, report. Never pushes."""
    result = _tm.run_task(_server(), task, repo_path.resolve(), log_path=_runs_log(),
                          budget_usd=budget, timeout_s=timeout, allow=allow or [], profiles=profile or [])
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
) -> None:
    """Open the local web UI: bots with jobs, a thread per bot, live feeds, approvals, routines, and the brain."""
    from praxis.brain.ui_server import serve

    serve(_server(), port=port, repo_path=repo_path.resolve() if repo_path else None, model=model,
          runs_log=_runs_log(), base_branch=base,
          run_kwargs={"budget_usd": budget, "timeout_s": timeout, "allow": allow or [], "profiles": profile or []})


@app.command()
def watch(
    repo: str = typer.Argument(..., help="owner/repo to watch for mentions."),
    handle: str = typer.Option(_bot.DEFAULT_HANDLE, "--handle"),
    reply: bool = typer.Option(False, "--reply", help="Post answers, push branches, open PRs."),
    interval: int = typer.Option(60, "--interval", help="Poll seconds."),
    once: bool = typer.Option(False, "--once", help="One poll, then exit."),
    model: Optional[str] = _MODEL,
    repo_path: Optional[Path] = _REPO_PATH,
    base: str = typer.Option("main", "--base", help="PR base branch."),
    budget: float = _BUDGET,
    timeout: int = _TIMEOUT,
    allow: Optional[List[str]] = _ALLOW,
    profile: Optional[List[str]] = _PROFILE,
) -> None:
    """Poll a repo's new issue/PR comments: answer `@praxis <question>`, run `@praxis do: <task>`."""
    from praxis.connectors.github_threads import GITHUB_API, _get
    from praxis.paths import get_brain_dir

    token = os.environ.get("GITHUB_TOKEN")
    if reply and not token:
        typer.echo("--reply needs GITHUB_TOKEN in the environment.", err=True)
        raise typer.Exit(1)

    state_path = get_brain_dir().parent / "bot_state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    seen = set(state.get("seen", []))
    since = state.get("since") or datetime.datetime.now(datetime.timezone.utc).isoformat()
    server = _server()

    while True:
        # One call per poll: the repo-wide comments feed, oldest first since last poll.
        comments = _get(f"{GITHUB_API}/repos/{repo}/issues/comments"
                        f"?sort=updated&direction=asc&since={since}&per_page=100", token)
        # ponytail: one run at a time, in arrival order; a queue when two people tag it in the same minute.
        for mention in _bot.find_mentions(comments, handle, seen):
            number = int(mention["issue_url"].rsplit("/", 1)[-1])
            source = f"https://github.com/{repo}/issues/{number}"
            if mention["kind"] == "do":
                body = _run(server, mention["question"], repo, repo_path, source, base, reply, token,
                            budget, timeout, allow or [], profile or [])
            else:
                body = _bot.render(mention["question"],
                                   server.call_tool("ask", {"question": mention["question"]}), model)
            typer.echo(f"\n--- #{number} @{mention['author']} [{mention['kind']}]: {mention['question']}\n{body}")
            if reply:
                _bot.post_comment(repo, number, body, token)
                typer.echo(f"[praxis-bot] replied on #{number}", err=True)
            seen.add(mention["id"])
        since = datetime.datetime.now(datetime.timezone.utc).isoformat()
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"seen": sorted(seen)[-5000:], "since": since}))
        if once:
            return
        time.sleep(interval)


def _run(server, task, repo, repo_path, source, base, reply, token, budget, timeout, allow, profiles=()) -> str:
    if repo_path is None:
        return "I can answer questions here, but running tasks needs `praxis bot watch --repo-path <clone>`."
    result = _tm.run_task(server, task, repo_path.resolve(), source=source, log_path=_runs_log(),
                          budget_usd=budget, timeout_s=timeout, allow=allow, profiles=list(profiles))
    body = _tm.render_report(result)
    if reply and result.ok and result.commits:
        url = _tm.push_and_open_pr(repo, result, base, token)
        body += f"\n\nOpened {url} — review and merge it; that is the certification."
    elif result.commits:
        body += f"\n\nBranch `{result.branch}` is local at `{result.worktree}` (not pushed: no --reply)."
    return body + f"\n\n{_bot.FOOTER}"
