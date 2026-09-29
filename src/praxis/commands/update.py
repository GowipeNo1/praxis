"""`praxis update` — upgrade the CLI to the latest version.

Upgrades the installed distribution in place: `pip install --upgrade praxis-core`
picks up a newer wheel from whatever index / find-links the environment is
configured with. Override --source for a specific wheel path, a private
index spec, or git (`--source git+…@v0.2.0`, `--source .` in a dev clone).
"""
from __future__ import annotations

import subprocess
import sys

import typer

# The installed distribution name ([project].name) — pip resolves a newer wheel via the
# environment's configured index/find-links, upgrading in place. Never the bare "praxis":
# that name on PyPI is an unrelated project, and pip would install it over this one.
DEFAULT_SOURCE = "praxis-core"


def update(
    source: str = typer.Option(
        DEFAULT_SOURCE, "--source", "-s",
        help="Where to install from (git URL, index spec, or local path).",
    ),
    pre: bool = typer.Option(False, "--pre", help="Allow pre-release versions."),
) -> None:
    """Upgrade praxis to the newest version, then show it."""
    from praxis import __version__

    typer.echo(f"praxis {__version__} → upgrading ({source}) ...")
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade"]
    if pre:
        cmd.append("--pre")
    cmd.append(source)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        typer.echo("Update failed — see pip output above.", err=True)
        raise typer.Exit(result.returncode)
    typer.echo("Updated. Run `praxis --version` to confirm.")
