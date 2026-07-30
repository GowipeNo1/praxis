"""praxis verify — is this brain the one it says it is?

    praxis verify               check the ADR-0003 seal (brain_hash over the artifact)
    praxis verify --recompute   re-run the compiler over the source and byte-compare

`--recompute` is the reproducible-compilation check (ADR-0020): it re-derives the
input digests, recompiles, and compares the resulting `brain_hash` against the
attestation `praxis build` recorded. A one-byte change to any compiled input
shows up as a named mismatch. It needs source access — verification *without*
source access is what ADR-0015's zkVM probe would have to add.
"""
from __future__ import annotations

from pathlib import Path

import typer

from praxis.brain.artifact import load_artifact, package_artifact_in_memory
from praxis.brain.attestation import (
    compare_attestation,
    digest_inputs,
    digest_texts,
)
from praxis.commands.skills import (
    certified_log,
    collect_certified,
    compile_source,
    skills_store,
)
from praxis.connectors.sources import SOURCES
from praxis.errors import BrainError
from praxis.paths import get_brain_dir

app = typer.Typer(help="Verify a brain artifact's seal, and optionally recompile it.")


@app.callback(invoke_without_command=True)
def verify(
    ctx: typer.Context,
    recompute: bool = typer.Option(
        False, "--recompute", help="Re-run the compiler over the source and compare hashes."
    ),
    source: Path = typer.Option(
        None, help="Source corpus to recompile (default: the path in the attestation)."
    ),
) -> None:
    """Verify the seal; with --recompute, reproduce the compilation."""
    if ctx.invoked_subcommand is not None:
        return

    brain_dir = get_brain_dir()
    try:
        brain = load_artifact(brain_dir, verify=True)
    except BrainError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    manifest = brain.manifest
    typer.echo(f"seal ok  brain_hash {manifest.brain_hash[:12]}…  ({brain_dir})")
    if not recompute:
        return

    attestation = manifest.attestation
    if not attestation:
        typer.echo(
            "This brain carries no attestation (built before ADR-0020) — "
            "re-run `praxis build` to record one.",
            err=True,
        )
        raise typer.Exit(1)

    recorded_source = attestation.get("source") or {}
    kind = recorded_source.get("kind")
    path = Path(source) if source is not None else Path(recorded_source.get("path", ""))
    if not path.exists():
        typer.echo(
            f"Source not found at {path} — pass --source to point at your copy of the "
            f"attested corpus (kind: {kind}).",
            err=True,
        )
        raise typer.Exit(1)

    repo = recorded_source.get("repo", manifest.workspace_name)
    if kind not in SOURCES:
        typer.echo(f"Unknown attested source kind: {kind!r}", err=True)
        raise typer.Exit(1)
    # `link` is the permalink domain a link-bearing connector was built with. It
    # enters the compiled chunks, so recompiling without it would not reproduce;
    # `build` records it for exactly this comparison.
    entities, claims = compile_source(
        SOURCES[kind], path, repo, link=recorded_source.get("link")
    )

    skills = collect_certified(skills_store())
    inputs = {**digest_inputs(kind, path), **digest_texts(skills, prefix="skills/")}
    # Same file set, same hash function as write_artifact — in memory, so
    # verifying never disturbs the artifact under test.
    recompiled, _ = package_artifact_in_memory(
        workspace_id=manifest.workspace_id,
        workspace_name=manifest.workspace_name,
        repositories=manifest.repositories,
        entities=entities,
        claims=claims,
        relationships=[],
        skills=skills,
        # The sealed log is part of what was hashed (ADR-0023), so recomputing
        # without it would report a mismatch that is ours, not the corpus's.
        transparency=certified_log(),
    )
    failures, notes = compare_attestation(
        attestation, inputs=inputs, brain_hash=recompiled.brain_hash
    )
    for note in notes:
        typer.echo(f"  note: {note}")
    if failures:
        typer.echo(f"NOT reproduced from {path}:", err=True)
        for f in failures:
            typer.echo(f"  {f}", err=True)
        raise typer.Exit(1)
    typer.echo(
        f"reproduced  {len(inputs)} input(s) unchanged, "
        f"recompiled brain_hash {recompiled.brain_hash[:12]}… matches the attestation"
    )
