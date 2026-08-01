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

import time
from pathlib import Path
from typing import List

import typer

from praxis.brain.artifact import write_artifact
from praxis.brain.attestation import (
    build_attestation,
    digest_inputs,
    digest_texts,
)
from praxis.commands.skills import (
    DEFAULT_CACHE,
    DEFAULT_REPO,
    certified_log,
    collect_certified,
    compile_source,
    select_source,
    skills_store,
)
from praxis.connectors.sources import SOURCES
from praxis.eval.corpus_shape import (
    CALIBRATED_SOURCES,
    MEASURED_REFERENCE,
    Assessment,
    assess,
)
from praxis.paths import get_brain_dir

app = typer.Typer(help="Compile a corpus into a served brain artifact.")


def _format_ttfcs(elapsed_seconds: float) -> str:
    """Render a TTFCS (time-to-first-certified-skill) wall-clock delta as a
    `built in X.Xs` line for the build success output.

    Pure formatter over an already-measured `time.perf_counter()` delta, so the
    real metric can be unit-tested without touching the clock. Timing is PRINTED
    only — it never enters the brain artifact or its manifest, so `brain_hash`
    stays independent of wall-clock and rebuilds remain byte-identical."""
    return f"built in {elapsed_seconds:.1f}s"


@app.callback(invoke_without_command=True)
def build(
    ctx: typer.Context,
    docs: Path = typer.Option(None, "--docs", help=SOURCES["docs"].help),
    slack: Path = typer.Option(None, "--slack", help=SOURCES["slack"].help),
    code: Path = typer.Option(None, "--code", help=SOURCES["code"].help),
    confluence: Path = typer.Option(None, "--confluence", help=SOURCES["confluence"].help),
    jira: Path = typer.Option(None, "--jira", help=SOURCES["jira"].help),
    cache: Path = typer.Option(DEFAULT_CACHE, "--cache", help=SOURCES["cache"].help),
    repo: str = typer.Option(DEFAULT_REPO, "--repo", help="Repo slug (or source label)."),
    team_domain: str = typer.Option(None, "--team-domain", help="Slack team domain for --slack archive links."),
) -> None:
    """Compile a corpus + certified skills into the served brain.

    Default: the cached spike threads. Every registered ingest connector is
    selectable instead — `--docs` (a repo's markdown), `--slack` (an export ZIP),
    `--code` (the repo's own source comments), `--confluence` (a fetched wiki
    space), `--jira` (a fetched project cache) — each deterministic and third-party-LLM-free (ADR-0005). Compile ->
    fold -> seal is identical."""
    if ctx.invoked_subcommand is not None:
        return

    # Monotonic TTFCS clock across compile -> fold certified skills -> seal.
    start = time.perf_counter()
    src, source, repo = select_source(
        cache=cache, repo=repo, docs=docs, slack=slack, code=code,
        confluence=confluence, jira=jira)
    # S-ICP1: assess corpus shape off the chunks the compile already ingested, so
    # a partner outside the ICP is told here rather than only if they happen to run
    # `praxis precheck`. Never blocks the build — ADR-0025 §4 warns, never refuses.
    shape: List[Assessment] = []
    entities, claims = compile_source(
        src, source, repo, link=team_domain,
        on_chunks=lambda chunks: shape.append(assess(chunks)),
    )
    kind = src.name
    skills = collect_certified(skills_store())
    brain_dir = get_brain_dir()
    # Certified skills are folded into the artifact, so they are compilation
    # inputs exactly like the source corpus is (ADR-0020).
    inputs = {**digest_inputs(kind, source), **digest_texts(skills, prefix="skills/")}
    transparency = certified_log()
    manifest = write_artifact(
        brain_dir,
        workspace_id="spike",
        workspace_name=repo,
        repositories=[],
        entities=entities,
        claims=claims,
        relationships=[],
        skills=skills,
        transparency=transparency,
        attestation=build_attestation(
            kind=kind, source=source, repo=repo, inputs=inputs,
            link=team_domain if not src.takes_repo else None,
        ),
    )
    elapsed = time.perf_counter() - start
    typer.echo(
        f"Built brain -> {brain_dir}\n"
        f"  {manifest.knowledge_nodes} entities, {manifest.claims} claims, "
        f"{len(skills)} certified skill(s)\n"
        f"  brain_hash {manifest.brain_hash[:12]}…  (serve with: praxis mcp)\n"
        f"  {_format_ttfcs(elapsed)}"
    )
    if not skills:
        typer.echo("  note: no certified skills yet — run `praxis skills approve` first.", err=True)
    if src.name not in CALIBRATED_SOURCES:
        # Saying nothing would read as a pass. The check inverts off the connector
        # it was baselined on (see corpus_shape.CALIBRATED_SOURCES), so the honest
        # report is that it did not run, not a verdict it cannot support.
        typer.echo(
            f"  note: corpus-shape pre-check not calibrated for --{src.name} — not run.\n"
            "    Its reference corpora are forge threads; it inverts on document-structured\n"
            "    prose, so a verdict here would be unfounded either way (ADR-0025 / S-ICP1).",
            err=True,
        )
    elif shape and not shape[0].in_measured_good_region:
        a, ref = shape[0], MEASURED_REFERENCE["astral-sh/ruff"][0]
        typer.echo(
            f"  ⚠ corpus shape: normative-rationale density {a.density:.3f}, below the "
            f"{ref:.3f} of the one corpus\n"
            "    whose extraction precision we measured at a usable level. This corpus reads as\n"
            "    casual discussion rather than structured normative rationale (ADR-0025) — expect\n"
            "    low precision, i.e. a certifier rejecting most drafted claims. Built anyway: this\n"
            "    is a warning, not a refusal. Three labelled corpora are the whole evidence base,\n"
            "    so it is a hypothesis about corpus shape, not a proven predictor.\n"
            f"    Full report: praxis precheck {source}",
            err=True,
        )
