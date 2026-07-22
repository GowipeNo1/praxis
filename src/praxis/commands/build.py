"""praxis build — compile the cached spike corpus into a served brain artifact.

    praxis build            compile ruff threads -> claims + certified skills -> brain

Writes a deterministic, hash-sealed brain to get_brain_dir() (PRAXIS_BRAIN_DIR or
./.praxis/brain), folding every certified skill from the skills store into the
artifact's skills/ namespace. `praxis mcp` then serves it; the `skills` MCP tool
reads exactly those certified files. Because they are inside brain_hash, a served
skill is provably the one a human certified — nothing can be added post-build
without failing load_artifact's integrity check (S3 accountability seal).

Spike-scoped: the connector is the cached ruff threads (data/cache/ruff). Real
connectors land in later sprints; the compile -> fold -> seal path is identical.
"""
from __future__ import annotations

from pathlib import Path

import typer

from praxis.brain.artifact import write_artifact
from praxis.commands.skills import (
    DEFAULT_CACHE,
    DEFAULT_REPO,
    collect_certified,
    compile_cached_threads,
    skills_store,
)
from praxis.paths import get_brain_dir

app = typer.Typer(help="Compile the spike corpus into a served brain artifact.")


@app.callback(invoke_without_command=True)
def build(
    ctx: typer.Context,
    cache: Path = typer.Option(DEFAULT_CACHE, help="Cached threads dir to compile."),
    repo: str = typer.Option(DEFAULT_REPO, help="Repo slug for the cached threads."),
) -> None:
    """Compile cached threads + certified skills into the served brain."""
    if ctx.invoked_subcommand is not None:
        return
    if not cache.exists():
        typer.echo(f"No cache at {cache} — run the connector fetch first.", err=True)
        raise typer.Exit(1)

    entities, claims = compile_cached_threads(cache, repo)
    skills = collect_certified(skills_store())
    brain_dir = get_brain_dir()
    manifest = write_artifact(
        brain_dir,
        workspace_id="spike",
        workspace_name=repo,
        repositories=[],
        entities=entities,
        claims=claims,
        relationships=[],
        skills=skills,
    )
    typer.echo(
        f"Built brain -> {brain_dir}\n"
        f"  {manifest.knowledge_nodes} entities, {manifest.claims} claims, "
        f"{len(skills)} certified skill(s)\n"
        f"  brain_hash {manifest.brain_hash[:12]}…  (serve with: praxis mcp)"
    )
    if not skills:
        typer.echo("  note: no certified skills yet — run `praxis skills approve` first.", err=True)
