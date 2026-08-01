"""Praxis CLI — thin Typer shell over the engine.

Command auto-load (pattern from eldrion-os core/registry.py): every module in
praxis/commands/ either exposes `app` (a typer.Typer, mounted as a subgroup
named after the file) or a top-level callable named after the file (registered
as a single command). Drop a file in commands/ — no registration list.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import typer

# Every command's output routes through here, so the encoding guard belongs here
# rather than in each of them. `build`, `update`, `verify` and `precheck` all print
# ✓ / ⚠ / → / …, none of which exist in cp1252: on a legacy Windows console that is
# a UnicodeEncodeError traceback and a non-zero exit, i.e. a command that did its
# work and then reported failure. errors="replace" means a console that genuinely
# cannot render a glyph degrades to "?" instead of crashing — load-bearing for
# `precheck`, where a crash would turn ADR-0025 §4's warning into a refusal.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

app = typer.Typer(
    name="praxis",
    help="Compile a company into evidence-cited skills its AI agents execute.",
    no_args_is_help=True,
)


def _version(value: bool) -> None:
    if value:
        from praxis import __version__

        typer.echo(f"praxis {__version__}")
        raise typer.Exit()


@app.callback()
def _main(
    version: bool = typer.Option(
        False, "--version", "-V", callback=_version, is_eager=True,
        help="Show the praxis CLI version and exit.",
    ),
) -> None:
    """Compile a company into evidence-cited skills its AI agents execute."""


def load_commands(target: typer.Typer) -> None:
    commands_dir = Path(__file__).parent / "commands"
    for path in sorted(commands_dir.glob("*.py")):
        if path.stem.startswith("_"):
            continue
        module = importlib.import_module(f"praxis.commands.{path.stem}")
        sub = getattr(module, "app", None)
        if isinstance(sub, typer.Typer):
            target.add_typer(sub, name=path.stem)
        else:
            func = getattr(module, path.stem, None)
            if callable(func):
                target.command(path.stem)(func)


load_commands(app)
