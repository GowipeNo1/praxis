"""praxis onboard <area> — a compiled handover brief for a task or area (S6).

Projects the served brain onto an area: the conventions, decisions, files, people,
and threads relevant to it, every line carrying its evidence permalink. A read-only
projection over the certified brain — no LLM, no repo scan.

    praxis onboard "release process"
    praxis onboard auth --limit 30
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from praxis.brain.artifact import load_artifact
from praxis.brain.onboarding import project_area, render_brief
from praxis.paths import get_brain_dir

app = typer.Typer(help="Print a compiled onboarding brief for an area.")


@app.callback(invoke_without_command=True)
def onboard(
    ctx: typer.Context,
    area: str = typer.Argument(..., help="The task or area to gather a brief for."),
    brain: Optional[Path] = typer.Option(None, "--brain", help="Brain dir (else PRAXIS_BRAIN_DIR / default)."),
    limit: int = typer.Option(50, "--limit", help="Max claims to project."),
) -> None:
    """Render the onboarding brief to stdout."""
    if ctx.invoked_subcommand is not None:
        return
    brain_dir = Path(brain) if brain else get_brain_dir()
    if not (brain_dir / "manifest.json").exists():
        typer.echo(f"No brain artifact at {brain_dir}. Run `praxis build` first.", err=True)
        raise typer.Exit(1)
    loaded = load_artifact(brain_dir, verify=True)
    typer.echo(render_brief(project_area(loaded, area, limit), area))
