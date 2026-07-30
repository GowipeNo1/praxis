"""praxis jira fetch <PROJECT> — cache a tracker project's tickets (S-K5).

    praxis auth login --provider atlassian      # scope: read:jira-work
    praxis jira fetch ENG --cache data/cache/eng-jira
    praxis build --jira data/cache/eng-jira

Separate from `praxis fetch`, which takes a forge repo slug and routes by host —
a project key and an OAuth grant are a different shape, not another forge. The
network call happens here; compiling the cache is offline and deterministic.

Jira only, deliberately: Linear carries the same class of content but needs a
new OAuth provider profile and a GraphQL client, so it is not implemented.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from praxis.connectors.jira import JiraError, fetch_project
from praxis.connectors.oauth_core import OAuthError
from praxis.paths import get_config_dir

app = typer.Typer(help="Fetch a Jira project into a local cache.")


@app.command()
def fetch(
    project: str = typer.Argument(..., help="Jira project key, e.g. ENG."),
    cache: Path = typer.Option(Path("data/cache/jira"), "--cache", help="Cache dir to write."),
    site: Optional[str] = typer.Option(
        None, "--site", help="Pick one site when the token can reach several."),
    max_issues: int = typer.Option(500, "--max-issues", help="Max issues to cache."),
    max_comments: int = typer.Option(
        200, "--max-comments", help="Max comments cached per issue."),
) -> None:
    """Cache every issue of one project, comments included. Re-reading never hits the network."""
    try:
        fetch_project(project, cache, site_url=site, max_issues=max_issues,
                      max_comments=max_comments, config_dir=get_config_dir())
    except (JiraError, OAuthError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"Fetched jira:{project} -> {cache}  "
               f"(compile with: praxis build --jira {cache})")
