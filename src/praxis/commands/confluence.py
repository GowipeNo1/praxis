"""praxis confluence fetch <SPACE> — cache an engineering wiki space (S-K3).

    praxis auth login --provider atlassian
    praxis confluence fetch ENG --cache data/cache/eng
    praxis build --confluence data/cache/eng

Separate from `praxis fetch`, which takes a forge repo slug and routes by host —
a space key and an OAuth grant are a different shape, not another forge. The
network call happens here; compiling the cache is offline and deterministic.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from praxis.connectors.confluence import ConfluenceError, fetch_space
from praxis.connectors.oauth_core import OAuthError
from praxis.paths import get_config_dir

app = typer.Typer(help="Fetch a Confluence space into a local cache.")


@app.command()
def fetch(
    space: str = typer.Argument(..., help="Confluence space key, e.g. ENG."),
    cache: Path = typer.Option(Path("data/cache/confluence"), "--cache", help="Cache dir to write."),
    site: Optional[str] = typer.Option(
        None, "--site", help="Pick one site when the token can reach several."),
    max_pages: int = typer.Option(500, "--max-pages", help="Max pages to cache."),
) -> None:
    """Cache every page of one space. Re-reading the cache never hits the network."""
    try:
        fetch_space(space, cache, site_url=site, max_pages=max_pages,
                    config_dir=get_config_dir())
    except (ConfluenceError, OAuthError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"Fetched confluence:{space} -> {cache}  "
               f"(compile with: praxis build --confluence {cache})")
