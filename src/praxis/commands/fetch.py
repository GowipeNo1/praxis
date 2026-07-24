"""praxis fetch <url-or-slug> — pull MR/PR discussion from any forge into a cache.

Routes by the repo's host (github / gitlab, +bitbucket in S12). The cache is then
compiled by `praxis build` exactly like the ruff spike cache. Tokens come from the
per-host env var (GITHUB_TOKEN / GITLAB_TOKEN) — never a flag, never a file.

    praxis fetch astral-sh/ruff
    praxis fetch https://gitlab.com/acme/widgets --cache data/cache/widgets
    praxis fetch team/repo --host gitlab --api-base https://git.acme.internal
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

import typer

from praxis.connectors.dispatch import fetch_threads, parse_repo

_TOKEN_ENV = {"github": "GITHUB_TOKEN", "gitlab": "GITLAB_TOKEN", "bitbucket": "BITBUCKET_TOKEN"}


def fetch(
    repo: str = typer.Argument(..., help="Forge URL or bare owner/repo slug."),
    host: Optional[str] = typer.Option(None, "--host", help="Force forge host (self-hosted GitLab)."),
    api_base: Optional[str] = typer.Option(None, "--api-base", help="Self-hosted API base URL."),
    cache: Path = typer.Option(Path("data/cache/fetched"), "--cache", help="Cache dir to write."),
    max_threads: int = typer.Option(40, "--max-threads", help="Max threads to cache."),
    min_comments: int = typer.Option(4, "--min-comments", help="Skip threads with fewer comments."),
) -> None:
    """Fetch discussion threads into a cache dir (reproducible; re-reading is offline)."""
    resolved_host, slug = parse_repo(repo, host)
    token = os.environ.get(_TOKEN_ENV.get(resolved_host, ""))
    fetch_threads(
        repo,
        cache,
        host=host,
        api_base=api_base,
        max_threads=max_threads,
        min_comments=min_comments,
        token=token,
    )
    typer.echo(f"Fetched {resolved_host}:{slug} -> {cache}  (compile with: praxis build --cache {cache})")
