"""praxis slack fetch — cache a live Slack workspace as an export-layout ZIP (S-K4).

    export SLACK_TOKEN=xoxb-...        # install + scopes: docs/connectors/slack-app.md
    praxis slack fetch --out data/cache/slack.zip
    praxis build --slack data/cache/slack.zip --team-domain acme

Replaces the manual "admin exports the workspace and emails you a ZIP" step. The
compile half is unchanged and offline: the fetched ZIP is the same input a manual
export is, which is what makes the two byte-for-byte comparable.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import typer

from praxis.connectors.slack_export import (
    SlackError, fetch_workspace, read_fetch_meta, read_team_domain,
)

app = typer.Typer(help="Fetch a live Slack workspace into an export-layout ZIP.")


@app.command()
def fetch(
    out: Path = typer.Option(Path("data/cache/slack.zip"), "--out", help="ZIP to write."),
    channel: Optional[List[str]] = typer.Option(
        None, "--channel", help="Restrict to these channel names (repeatable)."),
    max_messages: int = typer.Option(5000, "--max-messages", help="Max messages per channel."),
) -> None:
    """Fetch every listed channel. Re-reading the ZIP never hits the network.

    There is deliberately no `--api-base`: that is the host the bot token is sent
    to, so it is not something a pasted command line can redirect.
    """
    try:
        fetch_workspace(out, channels=list(channel) if channel else None,
                        max_messages=max_messages)
    except SlackError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    meta = read_fetch_meta(out)
    domain = read_team_domain(out)
    typer.echo(f"Fetched {meta.get('channel_count', 0)} channel(s) -> {out}")
    skipped = meta.get("skipped_not_in_channel") or []
    if skipped:
        # Never a silent drop: a corpus missing channels must say which.
        typer.echo(f"  skipped (bot not a member, /invite it): {', '.join(skipped)}")
    typer.echo(f"  compile with: praxis build --slack {out}"
               + (f" --team-domain {domain}" if domain else ""))
