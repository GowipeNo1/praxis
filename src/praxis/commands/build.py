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
    compile_repo_docs,
    skills_store,
)
from praxis.paths import get_brain_dir

app = typer.Typer(help="Compile a corpus into a served brain artifact.")


@app.callback(invoke_without_command=True)
def build(
    ctx: typer.Context,
    docs: Path = typer.Option(
        None, help="Build from a repo's own markdown docs (offline, no LLM) instead of cached threads."
    ),
    cache: Path = typer.Option(DEFAULT_CACHE, help="Cached threads dir to compile."),
    repo: str = typer.Option(DEFAULT_REPO, help="Repo slug (or docs source label)."),
) -> None:
    """Compile a corpus + certified skills into the served brain.

    Default: the cached spike threads. `--docs <repo>`: the repo's own markdown
    (CONTRIBUTING/ADRs/README) via local_docs — the deterministic, third-party-LLM-free
    partner path (ADR-0005). Compile -> fold certified skills -> seal is identical."""
    if ctx.invoked_subcommand is not None:
        return

    if docs is not None:
        if not docs.exists():
            typer.echo(f"No repo at {docs}", err=True)
            raise typer.Exit(1)
        source_repo = repo if repo != DEFAULT_REPO else f"local/{docs.resolve().name}"
        entities, claims = compile_repo_docs(docs, source_repo)
        repo = source_repo
    else:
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
