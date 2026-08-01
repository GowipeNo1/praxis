"""praxis precheck <cache-dir> — is this corpus the shape the extractor handles?

    praxis precheck data/cache/ruff

Run at onboarding, before deciding to build. Reads a fetched thread cache and
reports its normative-rationale density against the three corpora whose extraction
precision was directly measured (ADR-0025 / S-ICP1).

WARNS, NEVER REFUSES (ADR-0025 §4): a partner may knowingly proceed on a
casual-discussion corpus. What is unacceptable is proceeding uninformed. Exit code
is 0 either way — a non-zero exit would be a refusal.

Offline and deterministic: ingest + regex, no claims, no judge, no LLM, no network.
"""
from __future__ import annotations

from pathlib import Path

import typer

from praxis.connectors import github_threads
from praxis.eval.corpus_shape import assess, render


def precheck(
    cache: Path = typer.Argument(..., help="A fetched thread cache (see `praxis fetch`)."),
    repo: str = typer.Option("unknown/repo", "--repo", help="Repo slug, for permalinks only."),
) -> None:
    """Report a corpus's shape against the measured reference corpora."""
    if not (Path(cache) / "threads").exists():
        typer.echo(f"No thread cache at {cache}. Run `praxis fetch` first.", err=True)
        raise typer.Exit(1)
    _, chunks = github_threads.ingest(Path(cache), "ws", repo)
    if not chunks:
        typer.echo(f"No authored turns in {cache} — nothing to assess.", err=True)
        raise typer.Exit(1)
    typer.echo(render(assess(chunks)))
