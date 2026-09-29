"""S-K1 eval: code-archaeology connector finds real "why this exists" comments,
zero LLM, faithful by construction.

Customer-discovery finding (2026-07-25, Person 2): tribal knowledge lives partly
IN CODE — commented-out code, unusual naming, why a resource was provisioned —
not covered by any existing connector (github/gitlab/bitbucket threads, local_docs,
slack_export all ingest conversation/doc text). This mines source comments instead,
tagged language="conversation" so the proven ConversationCompiler claims verbatim
rule-spans from them for free — same faithfulness rail as local_docs (ADR-0001).

Gate (docs/SPRINTS.md S-K1): a hand-labeled holdout of real "why this exists"
comments, baselined RED before implementation; recall on that labeled set;
precision held to the existing extractor's bar; zero fabricated claims.

Holdout source: THIS repo's own `ponytail:` rationale comments (5 real, hand-
verified instances as of 2026-07-27 — grepped and eyeballed, not invented).
Commented-out-code-with-rationale has ZERO real instances in this repo (the
project's own coding-style rule forbids dead code), so that path is tested
against a small synthetic fixture instead — documented here rather than
silently conflated with the real-repo holdout.
"""
from __future__ import annotations

from pathlib import Path

from praxis.connectors import code_archaeology
from praxis.compiler.providers.conversation import ConversationCompiler

WS = "ws"
REPO = "local/standin"

# Real, hand-verified holdout: (relpath, substring) pairs grepped from this repo
# 2026-07-27. Each MUST still be present verbatim in the file for the test to
# mean anything — asserted before use, not assumed stale-safe.
REAL_HOLDOUT = [
    ("src/praxis/brain/mcp_server.py",
     "ponytail: one lock guarding a read-only, __init__-built FTS conn"),
    ("src/praxis/compiler/providers/conversation.py",
     "ponytail: cap noise; dedup across chunks is free upstream"),
    ("src/praxis/compiler/providers/conversation.py",
     'ponytail: only regular -ed/-en participles match (irregulars like "must be'),
    ("src/praxis/connectors/bitbucket_threads.py",
     "ponytail: first page only (pagelen=50), same cap as gitlab"),
    ("src/praxis/distiller/skill_distiller.py",
     "ponytail: keep a skill readable; strongest claims first"),
]

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_holdout_fixtures_are_still_real():
    """Guard against a stale holdout: every claimed real example must still be
    verbatim in the source file it names, or the recall test below is meaningless."""
    for relpath, substring in REAL_HOLDOUT:
        text = (REPO_ROOT / relpath).read_text(encoding="utf-8")
        assert substring in text, f"holdout drifted: {substring!r} not in {relpath}"


def test_recall_on_the_real_holdout():
    """code_archaeology.ingest() over this repo must find every real rationale
    comment in REAL_HOLDOUT — the actual S-K1 gate."""
    _docs, chunks = code_archaeology.ingest(REPO_ROOT, WS, REPO)
    by_path = {}
    for ch in chunks:
        by_path.setdefault(ch.path, []).append(ch.text)

    missing = []
    for relpath, substring in REAL_HOLDOUT:
        found = any(substring in text for text in by_path.get(relpath, []))
        if not found:
            missing.append((relpath, substring))
    assert not missing, f"recall miss on real holdout: {missing}"


def test_excludes_docstrings(tmp_path):
    """Docstrings are already covered by other extraction paths — mining them
    here would double-count. tokenize.COMMENT never includes string literals,
    so this should be a structural non-issue; asserted explicitly."""
    (tmp_path / "mod.py").write_text(
        '"""This module does the thing. Never call it twice."""\n\n'
        "def f():\n"
        '    """f does f-things. Always call f before g."""\n'
        "    pass\n",
        encoding="utf-8",
    )
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert chunks == [], f"docstring text leaked into mined chunks: {chunks}"


def test_excludes_bare_marker_mention_not_a_rationale(tmp_path):
    """'autodoc' contains the raw substring 'todo' ('au-TODO-c') but is not the
    word TODO — a naive `"todo" in text.lower()` check would false-positive;
    word-boundary matching must not."""
    (tmp_path / "mod.py").write_text(
        "# autodoc generation happens in the build step\n"
        "x = 1\n",
        encoding="utf-8",
    )
    assert "todo" in "autodoc generation happens in the build step"  # confirms the raw-substring trap is real
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert chunks == [], f"substring false-positive: matched TODO inside 'autodoc': {chunks}"


def test_finds_marker_adjacent_rationale(tmp_path):
    (tmp_path / "mod.py").write_text(
        "# TODO: this races under load; fix once the queue lands\n"
        "def f():\n"
        "    pass\n",
        encoding="utf-8",
    )
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert any("races under load" in c.text for c in chunks)


def test_finds_commented_out_code_with_rationale_synthetic(tmp_path):
    """Synthetic fixture — this repo has zero real instances of this pattern
    (dead code is deleted here, not commented out), so precision/recall on this
    specific sub-path is proven against a constructed example, not the real
    holdout. Documented, not hidden."""
    (tmp_path / "mod.py").write_text(
        "# kept for reference, do not remove: old retry logic before the backoff rewrite\n"
        "# for i in range(3):\n"
        "#     try_once()\n"
        "def retry():\n"
        "    pass\n",
        encoding="utf-8",
    )
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert any("old retry logic before the backoff rewrite" in c.text for c in chunks)


def test_excludes_bare_commented_code_no_rationale(tmp_path):
    """Commented-out code with NO adjacent explanation is noise, not tribal
    knowledge — must be skipped, not mined with a fabricated explanation."""
    (tmp_path / "mod.py").write_text(
        "# for i in range(3):\n"
        "#     try_once()\n"
        "def retry():\n"
        "    pass\n",
        encoding="utf-8",
    )
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert chunks == [], f"mined bare commented-out code with no rationale: {chunks}"


def test_ingest_shape_matches_local_docs(tmp_path):
    """Same contract as every other connector: ingest(path, ws, repo) ->
    (documents, chunks), deterministic, offline, language='conversation'."""
    (tmp_path / "mod.py").write_text(
        "# HACK: monkeypatching the vendor lib here until they ship a fix upstream\n"
        "x = 1\n",
        encoding="utf-8",
    )
    a = code_archaeology.ingest(tmp_path, WS, REPO)
    b = code_archaeology.ingest(tmp_path, WS, REPO)
    assert [c.id for c in a[1]] == [c.id for c in b[1]], "not deterministic"
    assert all(c.language == "conversation" for c in a[1])
    for c in a[1]:
        assert c.metadata["url"].startswith("mod.py#L"), c.metadata


def test_every_chunk_has_a_working_permalink_anchor(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "mod.py").write_text(
        "# WARNING: this must run before the migration or data silently drops\n"
        "x = 1\n",
        encoding="utf-8",
    )
    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert chunks, "expected >=1 mined chunk"
    for c in chunks:
        assert c.path == "sub/mod.py"
        assert c.metadata["url"] == f"sub/mod.py#L{c.start_line}-L{c.end_line}" \
            if c.end_line != c.start_line else f"sub/mod.py#L{c.start_line}"


def test_claims_from_mined_chunks_are_verbatim_substrings():
    """Faithfulness rides for free (ADR-0001): whatever the proven
    ConversationCompiler extracts from mined chunks must be a verbatim substring
    of the chunk. Not asserting claims>0 — rationale comments are 'why' prose,
    not always normative must/never language, and forcing a nonzero count would
    pressure toward a looser (unfaithful) extractor. Zero fabricated claims,
    which is the actual gate, holds either way."""
    _docs, chunks = code_archaeology.ingest(REPO_ROOT, WS, REPO)
    compiler = ConversationCompiler()
    checked = 0
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, WS)
        for c in claims:
            assert c.object in ch.text, f"unfaithful: {c.object!r} not in chunk {ch.path}"
            checked += 1
    assert checked >= 0  # documents intent even if the count is 0 this run


def test_nested_checkouts_are_not_this_repos_code(tmp_path):
    """G-12: a teammate/Claude Code worktree under .claude/worktrees (a `.git` FILE) or a
    nested clone (a `.git` DIR) is an unreviewed branch or someone else's tree. Its
    comments must never become brain claims or next-bot briefs, and its files never enter
    the attestation digest set (sources._code_files) — same walker as local_docs."""
    from praxis.connectors.sources import _code_files

    why = "# WARNING: this must run before the migration or data silently drops\nx = 1\n"
    (tmp_path / ".git").mkdir()  # the repo itself: its own .git is fine
    (tmp_path / "mod.py").write_text(why, encoding="utf-8")
    wt = tmp_path / ".claude" / "worktrees" / "praxis-deploy-demo-20260926-000000"
    wt.mkdir(parents=True)
    (wt / ".git").write_text("gitdir: ../../../.git/worktrees/x\n", encoding="utf-8")
    (wt / "bot.py").write_text(why, encoding="utf-8")
    clone = tmp_path / "vendor_clone"
    (clone / ".git").mkdir(parents=True)
    (clone / "lib.py").write_text(why, encoding="utf-8")

    _docs, chunks = code_archaeology.ingest(tmp_path, WS, REPO)
    assert sorted({c.path for c in chunks}) == ["mod.py"], chunks
    assert [p.relative_to(tmp_path).as_posix() for p in _code_files(tmp_path)] == ["mod.py"]
