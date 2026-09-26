"""S-B eval: local-docs ingestion yields faithful, permalinked rule-claims — zero LLM.

The partner path (ADR-0005) must extract a team's conventions from its OWN repo
docs (CONTRIBUTING/ADRs/README) with NO third-party model call. This eval encodes
the S-B gate: every doc-derived claim's `object` is a verbatim substring of its
chunk, carries a resolvable file+line `evidence_url`, and is produced entirely
offline/deterministically. Faithfulness rides for free by reusing the proven
ConversationCompiler over doc prose.
"""
from __future__ import annotations

from praxis.connectors import local_docs
from praxis.compiler.providers.conversation import ConversationCompiler

WS = "ws"
REPO = "local/standin"

DOC = """# Contributing

We always run the formatter before committing.

Every new lint rule must land with a test.

Thanks for reading — open a PR when ready!
"""


def _claims_from(tmp_path):
    (tmp_path / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    out = []
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, WS)
        out.extend((ch, c) for c in claims)
    return out


def test_docs_yield_faithful_permalinked_claims(tmp_path):
    pairs = _claims_from(tmp_path)
    assert pairs, "expected >=1 convention claim from the doc"
    for ch, c in pairs:
        assert c.object in ch.text, f"unfaithful: {c.object!r} not in chunk"
        url = c.metadata["evidence_url"]
        assert url, "claim missing evidence_url (permalink)"
        assert "CONTRIBUTING.md#L" in url, f"expected file+line permalink, got {url!r}"
        assert c.metadata["human_readable"] == c.object


def test_docs_ingestion_offline_deterministic(tmp_path):
    (tmp_path / "README.md").write_text("We never merge with failing CI.\n", encoding="utf-8")
    a = local_docs.ingest(tmp_path, WS, REPO)[1]
    b = local_docs.ingest(tmp_path, WS, REPO)[1]
    assert [c.id for c in a] == [c.id for c in b]
    assert all(c.language == "conversation" for c in a)


def test_docs_distill_to_a_certifiable_skill(tmp_path):
    """docs -> faithful claims -> a certifiable (fully permalinked) SKILL.md, zero LLM."""
    from praxis.distiller.skill_distiller import distill, render_skill, is_certifiable

    (tmp_path / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    claims = [c for ch in chunks for c in compiler.compile_chunk(ch, WS)[1]]
    drafts = distill(claims)
    assert drafts, "expected >=1 skill draft from doc conventions"

    certifiable = [d for d in drafts if is_certifiable(render_skill(d))]
    assert certifiable, "expected >=1 certifiable (fully permalinked) skill"
    md = render_skill(certifiable[0])
    assert "[uncited]" not in md
    assert ".md#L" in md, "skill steps must carry file+line doc permalinks"


def test_build_seals_a_brain_from_repo_docs(tmp_path):
    """S-C enabler: compile_repo_docs -> a sealed, verifiable brain from a repo's docs."""
    from praxis.commands.skills import compile_repo_docs
    from praxis.brain.artifact import write_artifact, load_artifact

    repo = tmp_path / "his_repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    (repo / "docs" / "ADR-1.md").write_text(
        "# ADR-1\n\nWe never merge a PR with failing CI.\n", encoding="utf-8"
    )

    entities, claims = compile_repo_docs(repo, "local/his_repo")
    assert claims, "expected convention claims from the repo docs"
    assert all(c.metadata["evidence_url"] for c in claims), "every claim must be permalinked"

    brain = tmp_path / "brain"
    write_artifact(
        brain, workspace_id="p", workspace_name="local/his_repo", repositories=[],
        entities=entities, claims=claims, relationships=[], skills={},
    )
    loaded = load_artifact(brain, verify=True)  # seal holds
    assert loaded.manifest.claims == len(claims)


def test_draft_cli_accepts_docs_source(tmp_path, monkeypatch):
    """S-C onboarding gap: `praxis skills draft` must accept --docs, mirroring
    `build --docs` — otherwise a partner's repo can be sealed into a brain
    (compile_repo_docs) but never distilled into a draft skill to certify."""
    from typer.testing import CliRunner
    from praxis.commands.skills import app as skills_app

    repo = tmp_path / "his_repo"
    repo.mkdir()
    (repo / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    store = tmp_path / "store"
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(store))

    result = CliRunner().invoke(skills_app, ["draft", "--docs", str(repo)])
    assert result.exit_code == 0, result.output
    assert "Drafted" in result.output
    assert any((store / "drafts").glob("*.md")), "expected >=1 draft written from docs"


def test_prose_without_conventions_yields_nothing(tmp_path):
    (tmp_path / "NOTES.md").write_text(
        "# Notes\n\nThis project is really cool. Thanks everyone!\n", encoding="utf-8"
    )
    _docs, chunks = local_docs.ingest(tmp_path, WS, REPO)
    compiler = ConversationCompiler()
    claims = [c for ch in chunks for c in compiler.compile_chunk(ch, WS)[1]]
    assert claims == [], f"hallucinated a convention from non-normative prose: {claims}"


def test_nested_checkouts_are_not_this_repos_docs(tmp_path):
    """A teammate/Claude Code worktree under .claude/worktrees (a `.git` FILE) or a
    nested clone/submodule (a `.git` DIR) is an unreviewed branch or someone else's
    tree. Its docs must never become brain claims, briefs or public citations — and
    never enter the attestation digest set, which reuses the same walker."""
    from praxis.connectors.sources import _doc_files

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)  # the repo itself: its own .git is fine
    (repo / "docs").mkdir()
    (repo / "docs" / "a.md").write_text(
        "We always run the full test suite before every deploy.\n", encoding="utf-8")
    wt = repo / ".claude" / "worktrees" / "praxis-deploy-demo-20260926-000000"
    (wt / "docs").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: ../../../.git/worktrees/x\n", encoding="utf-8")
    (wt / "docs" / "b.md").write_text(
        "We always deploy to production on Fridays without review.\n", encoding="utf-8")
    clone = repo / "vendor_clone"
    (clone / ".git").mkdir(parents=True)
    (clone / "README.md").write_text("We never write tests.\n", encoding="utf-8")
    (repo / ".claude" / "NOTES.md").write_text("We always pair on releases.\n", encoding="utf-8")

    _docs, chunks = local_docs.ingest(repo, WS, REPO)
    paths = sorted({c.path for c in chunks})
    assert paths == [".claude/NOTES.md", "docs/a.md"], paths
    assert [p.relative_to(repo).as_posix() for p in _doc_files(repo)] == paths


def test_a_worktree_is_still_ingestible_as_its_own_root(tmp_path):
    """Building FROM a worktree (its root holds a `.git` file) still reads its docs."""
    (tmp_path / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("We never merge with failing CI.\n", encoding="utf-8")
    assert [c.path for c in local_docs.ingest(tmp_path, WS, REPO)[1]] == ["README.md"]


def test_the_nested_checkout_walker_takes_any_suffix(tmp_path):
    """One walker for every repo connector: code_archaeology's `.py` walk can reuse it, so
    a worktree's code never becomes a claim or an attestation digest either."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "m.py").write_text("x = 1\n", encoding="utf-8")
    wt = tmp_path / ".claude" / "worktrees" / "praxis-deploy-demo-20260926-000000"
    (wt / "src").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    (wt / "src" / "hack.py").write_text("x = 2\n", encoding="utf-8")
    found = local_docs.iter_repo_files(tmp_path, {".py"})
    assert [p.relative_to(tmp_path).as_posix() for p in found] == ["src/m.py"]
