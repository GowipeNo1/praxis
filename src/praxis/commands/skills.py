"""praxis skills — distill claims into certified SKILL.md files.

    praxis skills draft     cluster surviving claims -> draft one SKILL.md per topic
    praxis skills list      show drafts and certified skills
    praxis skills approve   promote a draft to certified (refuses any [uncited] step)

Drafts live under <store>/drafts, certified under <store>/certified, where <store>
is $PRAXIS_SKILLS_DIR or ./.praxis/skills. S3 serves the certified store through
brain/mcp_server.py's `skills` tool. Claims are sourced from the cached ruff
threads (the spike corpus); with PRAXIS_LLM_JUDGE=1 + GEMINI_API_KEY they are
precision-filtered first, otherwise the raw deterministic candidates are used
(faithful either way — precision is the judge's job, not the drafter's).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional

import typer

from praxis.brain import quorum
from praxis.brain.transparency import append_event, log_path, read_log, sealed_bytes
from praxis.connectors.sources import SOURCES, Source
from praxis.contracts.chunk_contract import ChunkContract
from praxis.distiller.skill_distiller import (
    SkillDraft,
    distill,
    is_certifiable,
    render_skill,
)

app = typer.Typer(help="Distill claims into certified, evidence-cited skills.")

DEFAULT_CACHE = Path("data/cache/ruff")
DEFAULT_REPO = "astral-sh/ruff"


# ── store layout (pure, testable) ──────────────────────────────────────────────

def skills_store() -> Path:
    env = os.environ.get("PRAXIS_SKILLS_DIR")
    return Path(env) if env else Path.cwd() / ".praxis" / "skills"


def _drafts_dir(store: Path) -> Path:
    return store / "drafts"


def _certified_dir(store: Path) -> Path:
    return store / "certified"


def write_drafts(drafts: List[SkillDraft], store: Path) -> List[str]:
    """Render each draft to <store>/drafts/<name>.md. Returns the filenames."""
    out = _drafts_dir(store)
    out.mkdir(parents=True, exist_ok=True)
    names = []
    for d in drafts:
        fname = f"{d.name}.md"
        (out / fname).write_text(render_skill(d), encoding="utf-8")
        names.append(fname)
    return names


def list_skills(store: Path) -> Dict[str, List[str]]:
    def _md(p: Path) -> List[str]:
        return sorted(f.name for f in p.glob("*.md")) if p.exists() else []
    return {"drafts": _md(_drafts_dir(store)), "certified": _md(_certified_dir(store))}


def collect_certified(store: Path) -> Dict[str, str]:
    """Every certified skill as {filename: content}, ready to fold into a brain
    artifact's `skills/` namespace via write_artifact (S3 serving bridge). Empty
    if nothing is certified yet."""
    cert = _certified_dir(store)
    if not cert.exists():
        return {}
    return {f.name: f.read_text(encoding="utf-8") for f in sorted(cert.glob("*.md"))}


def certified_log() -> Optional[bytes]:
    """The transparency log to seal into the artifact, or exit with a usable
    message if the chain is broken — a traceback in the agent's server log is not
    an audit finding (S-R10 precedent)."""
    try:
        return sealed_bytes(skills_store())
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)


def _record_approval(
    name: str, src: Path, md: str, store: Path, certifier: Optional[str]
) -> List[Dict]:
    """Log one m-of-n approval and return every approval standing for these bytes.

    Refuses before logging, never after: an anonymous approver cannot be counted
    as one distinct person, and an approver outside the declared set was never
    part of the n. Both would otherwise land a permanent entry in an append-only
    log to record something that must not count (ADR-0024)."""
    who = certifier or os.environ.get("PRAXIS_IDENTITY")
    if not who:
        raise ValueError(
            f"{name} requires {quorum.required(md)} approvals — set PRAXIS_IDENTITY: "
            f"quorum counts distinct identities, so an anonymous approval cannot count."
        )
    named = quorum.named_certifiers(md)
    if named is not None and who not in named:
        raise ValueError(
            f"{who} is not a named certifier for {name} (declared: {', '.join(named)})."
        )
    digest = quorum.content_hash(src.read_bytes())
    if any(a.get("certifier") == who for a in quorum.standing_approvals(store, name, digest)):
        raise ValueError(f"{name} is already approved by {who} — quorum needs distinct approvers.")
    append_event(store, event="approve", skill=name, content=src.read_bytes(), certifier=who)
    return quorum.standing_approvals(store, name, digest)


def draft_path(name: str, store: Path) -> Path:
    """<store>/drafts/<name>.md — the one place a draft filename is resolved."""
    if not name.endswith(".md"):
        name = f"{name}.md"
    return _drafts_dir(store) / name


def approve_skill(name: str, store: Path, certifier: Optional[str] = None) -> Optional[Path]:
    """Promote <store>/drafts/<name> to <store>/certified/<name>. Refuses any draft
    with an [uncited] step (ADR-0002). Raises ValueError on missing/uncited.

    The approval is recorded in the transparency log (ADR-0023) — certification is
    a governance act, and an act nobody recorded is an act nobody can audit.

    Under an ADR-0024 `quorum:` frontmatter the draft needs m distinct named
    approvers: each call records one `approve` event, and only the m-th promotes
    the file. Returns None while the quorum is still short — pending is a success,
    not an error. A draft without `quorum:` is the unchanged ADR-0009 path."""
    src = draft_path(name, store)
    name = src.name
    if src.parent != _drafts_dir(store) or not src.exists():
        raise ValueError(f"no such draft: {name}")
    md = src.read_text(encoding="utf-8")
    if not is_certifiable(md):
        raise ValueError(
            f"{name} has an [uncited] step — fix its source evidence before approving; "
            f"certification refuses unsourced steps (ADR-0002)."
        )
    approvals: List[Dict] = []
    if quorum.required(md) > 1:
        approvals = _record_approval(name, src, md, store, certifier)
        if len(approvals) < quorum.required(md):
            return None
        md = quorum.stamp_approvals(md, approvals)
    dst = _certified_dir(store)
    dst.mkdir(parents=True, exist_ok=True)
    target = dst / name
    target.write_text(md, encoding="utf-8")
    src.unlink()
    # Hash the bytes as they landed on disk, not the string we wrote: on Windows
    # `write_text` translates newlines, so hashing `md` would make the certify and
    # revoke events disagree about the same unchanged file.
    append_event(store, event="certify", skill=name,
                 content=target.read_bytes(), certifier=certifier)
    return target


def revoke_skill(name: str, store: Path, certifier: Optional[str] = None) -> str:
    """Withdraw <store>/certified/<name>: the file goes, the act is logged.

    The next `praxis build` then serves a brain without it AND carrying the
    revocation — an absence nobody recorded is indistinguishable from a skill
    that never existed (ADR-0023)."""
    if not name.endswith(".md"):
        name = f"{name}.md"
    target = _certified_dir(store) / name
    if target.parent != _certified_dir(store) or not target.exists():
        raise ValueError(f"no such certified skill: {name}")
    content = target.read_bytes()
    target.unlink()
    append_event(store, event="revoke", skill=name, content=content, certifier=certifier)
    return name


# ── the four-link audit chain (S-M1) ───────────────────────────────────────────

_EVIDENCE_LINK = re.compile(r"\[evidence\]\(([^)]+)\)")


def _skill_sources(name: str, store: Path, brain_dir: Path) -> List[str]:
    """The source permalinks a skill's steps cite, in order, deduped.

    Certified store first, sealed brain second: a revoked skill is gone from the
    store but its past executions still name it, and the brain copy is what was
    actually served."""
    for candidate in (_certified_dir(store) / name, Path(brain_dir) / "skills" / name):
        if candidate.exists():
            urls = _EVIDENCE_LINK.findall(candidate.read_text(encoding="utf-8"))
            return list(dict.fromkeys(urls))
    return []


def execution_chain(
    store: Path, brain_dir: Path, skill: Optional[str] = None, limit: Optional[int] = None
) -> List[Dict]:
    """One row per recorded execution: who ran it -> which certified skill ->
    the source lines it cites -> the humans who approved it.

    The two halves were built a sprint apart and never joined: approvals live in
    the ADR-0023 transparency log, executions in `skill_reads.jsonl`. This reads
    both and nothing else — no network, no aggregation, no new store.

    A skill with no recorded certification yields `approvers: []` rather than
    being dropped: an execution of something nobody approved is the finding.
    """
    meter = Path(brain_dir).parent / "skill_reads.jsonl"
    if not meter.exists():
        return []
    approvers: Dict[str, List[str]] = {}
    for e in read_log(store):
        if e.get("event") in ("certify", "approve") and e.get("certifier"):
            named = approvers.setdefault(e["skill"], [])
            if e["certifier"] not in named:
                named.append(e["certifier"])
        elif e.get("event") == "revoke":
            approvers.pop(e["skill"], None)

    rows: List[Dict] = []
    for line in meter.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue  # a malformed row is not a chain; skip it rather than guess
        if skill is not None and rec.get("skill") != skill:
            continue
        rows.append({
            "actor": rec.get("actor"),
            "at": rec.get("at"),
            "skill": rec.get("skill"),
            "sources": _skill_sources(rec.get("skill", ""), store, brain_dir),
            "approvers": approvers.get(rec.get("skill"), []),
        })
    return rows[-limit:] if limit else rows


# ── claim sourcing (every registered ingest connector) ──────────────────────────

def compile_source(
    source: Source,
    path: Path,
    label: str,
    link: Optional[str] = None,
    on_chunks: Optional[Callable[[List[ChunkContract]], None]] = None,
):
    """Compile one source -> (entities, claims). Entities deduped by id.

    `on_chunks`, if given, is handed the ingested chunks before extraction runs —
    the seam the S-ICP1 corpus-shape pre-check needs. It is a callback rather than
    a third return value because eight call sites unpack this as a 2-tuple, and it
    is here rather than a second `source.ingest(...)` in the caller because ingest
    walks and parses the whole corpus (tree-sitter, for `--code`) and doing that
    twice to compute one ratio is not a trade worth making.

    Every connector feeds the identical ConversationCompiler, so faithfulness and
    permalinks (ADR-0001) hold the same way whichever source the user picked, and
    the partner path stays third-party-LLM-free (ADR-0005).

    Extraction is git-diff-scoped (S-G3): when `path` is a git worktree and a
    prior compilation of this same (source, path, label) is cached, the chunks of
    files git reports as unchanged are not re-extracted — their rows are replayed
    from the cache at the position a full rebuild would have produced them, so the
    result is identical row-for-row and in order. Where git cannot answer,
    `incremental.plan` reuses nothing and this is the original full compile.

    Note the scope, so nobody reads more into it: this skips *extraction*, not
    ingest — `source.ingest` still walks and chunks the whole corpus, because the
    connector protocol has no per-file entry point. Adding one is the upgrade
    path if walking ever dominates."""
    from praxis.compiler import incremental
    from praxis.compiler.providers.conversation import ConversationCompiler
    from praxis.contracts.claim_contract import ClaimContract
    from praxis.contracts.entity_contract import EntityContract

    _, chunks = source.ingest(path, "ws", label if source.takes_repo else link)
    if on_chunks is not None:
        on_chunks(chunks)
    reuse = incremental.plan(source.name, Path(path), label)
    comp = ConversationCompiler()

    entities, claims = {}, []
    rows: incremental.Rows = {}
    replayed = set()
    for ch in chunks:
        if ch.path in reuse.paths:
            # A path's chunks are contiguous, and its cached rows were recorded
            # in that same chunk order — so replaying them all at its first chunk
            # reproduces the full-rebuild sequence exactly.
            if ch.path in replayed:
                continue
            replayed.add(ch.path)
            row = reuse.rows[ch.path]
            rows[ch.path] = row
            ents = [EntityContract.from_dict(d) for d in row["entities"]]
            cl = [ClaimContract.from_dict(d) for d in row["claims"]]
        else:
            ents, cl, _ = comp.compile_chunk(ch, "ws")
            row = rows.setdefault(ch.path, {"entities": [], "claims": []})
            row["entities"].extend(e.to_dict() for e in ents)
            row["claims"].extend(c.to_dict() for c in cl)
        for e in ents:
            entities[e.id] = e
        claims.extend(cl)

    # `rows` is built from the chunks that actually appeared, so a file deleted
    # since the cached commit drops out of it — and its claims with it.
    incremental.save(reuse, rows)
    return list(entities.values()), claims


def compile_cached_threads(cache: Path, repo: str):
    """Compile cached forge threads -> (entities, claims)."""
    return compile_source(SOURCES["cache"], cache, repo)


def compile_repo_docs(repo_path, repo: str):
    """Compile a repo's own markdown docs -> (entities, claims), fully offline."""
    return compile_source(SOURCES["docs"], repo_path, repo)


def resolve_source(*, cache: Path, repo: str, **paths: Optional[Path]):
    """(source, path, label) for the CLI's mutually-exclusive source options.

    More than one source is an error rather than a precedence rule — silently
    letting one flag win would compile a corpus the user did not ask for."""
    chosen = [(name, path) for name, path in paths.items() if path is not None]
    if len(chosen) > 1:
        raise ValueError("pick one source: " + ", ".join(f"--{n}" for n, _ in sorted(chosen)))
    if not chosen:
        return SOURCES["cache"], Path(cache), repo
    name, path = chosen[0]
    label = repo if repo != DEFAULT_REPO else f"local/{Path(path).resolve().name}"
    return SOURCES[name], Path(path), label


def select_source(*, cache, repo, **paths):
    """resolve_source for a CLI command — exits with a usable message instead of raising."""
    try:
        source, path, label = resolve_source(cache=cache, repo=repo, **paths)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    if not path.exists():
        hint = " — run `praxis fetch <repo>` first." if source.name == "cache" else ""
        typer.echo(f"No {source.name} source at {path}{hint}", err=True)
        raise typer.Exit(1)
    return source, path, label


# ── CLI commands (thin wrappers over the pure core) ─────────────────────────────

@app.command()
def draft(
    docs: Path = typer.Option(None, "--docs", help=SOURCES["docs"].help),
    slack: Path = typer.Option(None, "--slack", help=SOURCES["slack"].help),
    code: Path = typer.Option(None, "--code", help=SOURCES["code"].help),
    confluence: Path = typer.Option(None, "--confluence", help=SOURCES["confluence"].help),
    jira: Path = typer.Option(None, "--jira", help=SOURCES["jira"].help),
    cache: Path = typer.Option(DEFAULT_CACHE, "--cache", help=SOURCES["cache"].help),
    repo: str = typer.Option(DEFAULT_REPO, "--repo", help="Repo slug for the cached threads (or source label)."),
    team_domain: str = typer.Option(None, "--team-domain", help="Slack team domain for --slack archive links."),
) -> None:
    """Cluster surviving claims and draft one SKILL.md per topic into drafts/.

    Default: the cached spike threads. Every registered ingest connector is
    selectable instead — `--docs` / `--slack` / `--code` / `--confluence` / `--jira` —
    mirroring `praxis build`."""
    source, path, label = select_source(
        cache=cache, repo=repo, docs=docs, slack=slack, code=code,
        confluence=confluence, jira=jira)
    _, claims = compile_source(source, path, label, link=team_domain)
    drafts = distill(claims)
    store = skills_store()
    names = write_drafts(drafts, store)
    typer.echo(f"Drafted {len(names)} skill(s) from {len(claims)} claims -> {_drafts_dir(store)}")
    for d in drafts:
        cited = sum(1 for s in d.steps if s.evidence_url)
        flag = "" if cited == len(d.steps) else f"  [{len(d.steps) - cited} UNCITED]"
        typer.echo(f"  {d.name}.md  ({len(d.steps)} steps, {cited} cited){flag}")


@app.command("list")
def list_cmd() -> None:
    """List draft and certified skills."""
    store = skills_store()
    listing = list_skills(store)
    typer.echo(f"store: {store}")
    typer.echo(f"drafts ({len(listing['drafts'])}):")
    for n in listing["drafts"]:
        typer.echo(f"  {n}")
    typer.echo(f"certified ({len(listing['certified'])}):")
    for n in listing["certified"]:
        typer.echo(f"  {n}")


@app.command()
def approve(name: str = typer.Argument(..., help="Draft filename to certify.")) -> None:
    """Promote a draft to certified. Refuses any [uncited] step.

    A draft declaring `quorum: m` needs m distinct named approvers (ADR-0024);
    this records one of them and reports how many are still outstanding."""
    store = skills_store()
    try:
        target = approve_skill(name, store)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    if target is None:
        have, need, who = quorum.status(name, store)
        approvers = ", ".join(str(a.get("certifier")) for a in who)
        typer.echo(f"approval recorded ({have} of {need}: {approvers}) — not yet certified.")
        return
    typer.echo(f"certified -> {target}")


@app.command()
def chain(
    skill: str = typer.Option(None, "--skill", help="Only executions of this skill."),
    limit: int = typer.Option(20, "--limit", help="Show the last N executions."),
) -> None:
    """Who executed what, and who approved it — the four-link audit chain.

    executed by -> certified skill -> the source line it cites -> approving human.
    Local files only (ADR-0008): the execution log beside the brain and the
    ADR-0023 transparency log in the skills store."""
    from praxis.paths import get_brain_dir

    store = skills_store()
    rows = execution_chain(store, get_brain_dir(), skill=skill, limit=limit)
    if not rows:
        typer.echo("No executions recorded yet (a certified skill served over MCP is one).")
        return
    for r in rows:
        typer.echo(f"{r['at']}  {r['actor'] or '<unattributed>'}  executed  {r['skill']}")
        typer.echo(f"    approved by: {', '.join(r['approvers']) or '<no certification recorded>'}")
        for url in r["sources"]:
            typer.echo(f"    cites: {url}")


@app.command()
def revoke(name: str = typer.Argument(..., help="Certified filename to withdraw.")) -> None:
    """Withdraw a certified skill, recording the revocation (ADR-0023)."""
    store = skills_store()
    try:
        revoked = revoke_skill(name, store)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"revoked {revoked} — logged in {log_path(store)}; run `praxis build` to reseal.")
