"""Praxis CLI — thin Typer shell over the engine.

Command auto-load (pattern from eldrion-os core/registry.py): every module in
praxis/commands/ either exposes `app` (a typer.Typer, mounted as a subgroup
named after the file) or a top-level callable named after the file (registered
as a single command). Drop a file in commands/ — no registration list.
"""
from __future__ import annotations

import importlib
from pathlib import Path

import typer

app = typer.Typer(
    name="praxis",
    help="Compile a company into evidence-cited skills its AI agents execute.",
    no_args_is_help=True,
)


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
