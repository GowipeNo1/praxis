"""praxis bot — Eldrion's @grok: tag the company brain in a thread, get a cited answer.

    praxis bot ask "who approves a migration?"            # one-shot, from the local brain
    praxis bot watch owner/repo                           # print replies to new @praxis mentions
    praxis bot watch owner/repo --reply                   # actually post them (needs GITHUB_TOKEN)
    PRAXIS_BOT_MODEL=gemma4:31b praxis bot ask "..."      # add a local-Ollama phrasing pass

Runs entirely on this machine: local brain artifact, optional local Ollama over
loopback. GitHub is polled read-only unless --reply is given.
"""
from __future__ import annotations

import datetime
import json
import os
import time
from pathlib import Path
from typing import Optional

import typer

from praxis.brain import bot as _bot

app = typer.Typer(help="The company brain answering when tagged in a thread — run locally.")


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


@app.command()
def ask(
    question: str,
    model: Optional[str] = typer.Option(None, "--model", envvar="PRAXIS_BOT_MODEL",
                                        help="Local Ollama model for a phrasing pass (optional)."),
) -> None:
    """Answer one question from the local brain, evidence cited."""
    server = _server()
    typer.echo(_bot.render(question, server.call_tool("ask", {"question": question}), model))


@app.command()
def watch(
    repo: str = typer.Argument(..., help="owner/repo to watch for mentions."),
    handle: str = typer.Option(_bot.DEFAULT_HANDLE, "--handle"),
    reply: bool = typer.Option(False, "--reply", help="Post replies (default: print only)."),
    interval: int = typer.Option(60, "--interval", help="Poll seconds."),
    once: bool = typer.Option(False, "--once", help="One poll, then exit."),
    model: Optional[str] = typer.Option(None, "--model", envvar="PRAXIS_BOT_MODEL"),
) -> None:
    """Poll a repo's new issue/PR comments for `@praxis <question>` and answer each."""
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
        for mention in _bot.find_mentions(comments, handle, seen):
            number = int(mention["issue_url"].rsplit("/", 1)[-1])
            body = _bot.render(mention["question"],
                               server.call_tool("ask", {"question": mention["question"]}), model)
            typer.echo(f"\n--- #{number} @{mention['author']}: {mention['question']}\n{body}")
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
