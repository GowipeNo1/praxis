"""`praxis update` — upgrade the CLI to the latest version.

Proprietary, not on PyPI: the default source is the GitHub repo it ships
from. Override with --source for a private index, a pinned ref, or a local
checkout (e.g. `--source .` in a dev clone, `--source git+…@v0.2.0`).
"""
from __future__ import annotations

import subprocess
import sys

import typer

# The repo praxis ships from. `pip install --upgrade` pulls the latest commit.
DEFAULT_SOURCE = "git+https://github.com/GowipeNo1/praxis.git"


def update(
    source: str = typer.Option(
        DEFAULT_SOURCE, "--source", "-s",
        help="Where to install from (git URL, index spec, or local path).",
    ),
    pre: bool = typer.Option(False, "--pre", help="Allow pre-release versions."),
) -> None:
    """Upgrade praxis to the newest version, then show it."""
    from praxis import __version__

    typer.echo(f"praxis {__version__} → upgrading from {source} ...")
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade"]
    if pre:
        cmd.append("--pre")
    cmd.append(source)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        typer.echo("Update failed — see pip output above.", err=True)
        raise typer.Exit(result.returncode)
    typer.echo("Updated. Run `praxis --version` to confirm.")
