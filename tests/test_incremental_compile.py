"""S-G3 — git-diff-scoped incremental compilation.

Gate (docs/SPRINTS.md): a no-op recompile (no git changes) does zero extraction
work; a single-file diff recompiles only that file's chunks and produces
byte-identical claims to a full rebuild.

Every test drives a real `git init` checkout through the real `compile_source`
path — the scoping decision is made from actual `git diff` output, never from a
stubbed diff, because a diff parser only ever fed its own fixtures proves
nothing about the tool it is parsing.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from praxis.commands.skills import compile_source
from praxis.compiler.providers import conversation as conv_mod
from praxis.connectors.sources import SOURCES

# Claim-yielding fixture prose. The ConversationCompiler only claims from
# structured rule spans, so flat sentences would leave every test with zero
# claims to compare and the byte-identical assertions would hold vacuously.
_AUTH = "# Auth\n\n1. Configure the gateway.\n   - Requests must be signed before the gateway accepts them.\n"
_AUTH_V2 = "# Auth\n\n1. Configure the gateway.\n   - Requests must be signed before the proxy accepts them.\n"
_CACHE = "# Cache\n\n1. Configure the worker.\n   - A failed fetch must be retried twice.\n"
_CACHE_V2 = "# Cache\n\n1. Configure the worker.\n   - A failed fetch must be retried three times.\n"
_LIMITS = "# Limits\n\n1. Configure the proxy.\n   - A request must be capped at ten megabytes.\n"
_DRAFT = "# Draft\n\n1. Configure rotation.\n   - A key must be rotated monthly.\n"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
    ).stdout


@pytest.fixture
def inc_dir(tmp_path: Path, monkeypatch) -> Path:
    d = tmp_path / "inc"
    monkeypatch.setenv("PRAXIS_INCREMENTAL_DIR", str(d))
    return d


@pytest.fixture
def repo(tmp_path: Path, inc_dir: Path) -> Path:
    """A tiny committed git repo of markdown docs the `docs` connector mines."""
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "a.md").write_text(_AUTH, encoding="utf-8")
    (root / "docs" / "b.md").write_text(_CACHE, encoding="utf-8")
    _git(tmp_path, "init", "repo")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "T")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "init")
    return root


class _ExtractionCounter:
    """Counts real compile_chunk calls — 'extraction work' in the Gate's sense."""

    def __init__(self, monkeypatch):
        self.paths: list[str] = []
        real = conv_mod.ConversationCompiler.compile_chunk

        def counted(inner_self, chunk, workspace):
            self.paths.append(chunk.path)
            return real(inner_self, chunk, workspace)

        monkeypatch.setattr(conv_mod.ConversationCompiler, "compile_chunk", counted)

    @property
    def calls(self) -> int:
        return len(self.paths)


def _compile(root: Path, source: str = "docs", label: str = "local/repo"):
    return compile_source(SOURCES[source], root, label)


def _rows(result):
    entities, claims = result
    return (
        sorted(e.to_dict()["id"] for e in entities),
        [c.to_dict() for c in claims],
    )


def _urls(claims) -> set:
    return {c.metadata.get("evidence_url", "") for c in claims}


def _cache_file(inc_dir: Path) -> Path:
    return next(inc_dir.glob("*.json"))


class TestGateClauseOne:
    """A no-op recompile (no git changes) does zero extraction work."""

    def test_second_run_extracts_nothing(self, repo, monkeypatch):
        _compile(repo)  # warms the cache
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert counter.calls == 0

    def test_no_op_recompile_returns_the_same_claims(self, repo):
        first = _rows(_compile(repo))
        assert first[1], "fixture must yield claims or every comparison is vacuous"
        assert _rows(_compile(repo)) == first

    def test_first_run_on_a_cold_cache_extracts_everything(self, repo, monkeypatch):
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert {"docs/a.md", "docs/b.md"} <= set(counter.paths)


class TestGateClauseTwo:
    """A single-file diff recompiles only that file's chunks, and the result is
    byte-identical to a full rebuild."""

    def test_only_the_changed_file_is_re_extracted(self, repo, monkeypatch):
        _compile(repo)
        (repo / "docs" / "a.md").write_text(_AUTH_V2, encoding="utf-8")
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert set(counter.paths) == {"docs/a.md"}

    def test_incremental_result_matches_a_full_rebuild(self, repo, tmp_path, monkeypatch):
        _compile(repo)
        (repo / "docs" / "a.md").write_text(_AUTH_V2, encoding="utf-8")
        incremental = _rows(_compile(repo))
        assert incremental[1], "fixture must yield claims or this holds vacuously"

        monkeypatch.setenv("PRAXIS_INCREMENTAL_DIR", str(tmp_path / "cold"))
        assert incremental == _rows(_compile(repo))

    def test_a_committed_change_is_seen_too(self, repo, monkeypatch):
        """The cache pins a commit; a diff against it must span later commits,
        not only the dirty worktree."""
        _compile(repo)
        (repo / "docs" / "b.md").write_text(_CACHE_V2, encoding="utf-8")
        _git(repo, "commit", "-am", "tune retry")
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert set(counter.paths) == {"docs/b.md"}

    def test_a_new_file_is_compiled_and_an_old_one_survives(self, repo, monkeypatch):
        _compile(repo)
        (repo / "docs" / "c.md").write_text(_LIMITS, encoding="utf-8")
        _git(repo, "add", "docs/c.md")
        counter = _ExtractionCounter(monkeypatch)
        _, claims = _compile(repo)
        assert set(counter.paths) == {"docs/c.md"}
        urls = _urls(claims)
        assert any("c.md" in u for u in urls)
        assert any("a.md" in u for u in urls)

    def test_a_deleted_file_drops_its_claims(self, repo):
        _, before = _compile(repo)
        assert any("a.md" in u for u in _urls(before))
        (repo / "docs" / "a.md").unlink()
        _, after = _compile(repo)
        assert not any("a.md" in u for u in _urls(after))
        assert any("b.md" in u for u in _urls(after))


class TestFallsBackRatherThanGuesses:
    """Where git cannot answer, the compiler must do the full work — a wrong
    reuse silently ships a stale brain, which is worse than a slow build."""

    def test_a_non_git_directory_compiles_fully_every_time(self, tmp_path, inc_dir, monkeypatch):
        plain = tmp_path / "plain"
        (plain / "docs").mkdir(parents=True)
        (plain / "docs" / "a.md").write_text(_AUTH, encoding="utf-8")
        _compile(plain, label="local/plain")
        counter = _ExtractionCounter(monkeypatch)
        _compile(plain, label="local/plain")
        assert "docs/a.md" in counter.paths

    def test_an_untracked_file_is_never_reused(self, repo, monkeypatch):
        """git diff says nothing about a file git has never seen, so the cache
        must not conclude it is unchanged."""
        (repo / "docs" / "untracked.md").write_text(_DRAFT, encoding="utf-8")
        _compile(repo)
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert set(counter.paths) == {"docs/untracked.md"}

    def test_an_unreachable_cached_commit_forces_a_full_rebuild(self, repo, inc_dir, monkeypatch):
        _compile(repo)
        f = _cache_file(inc_dir)
        payload = json.loads(f.read_text(encoding="utf-8"))
        payload["commit"] = "0" * 40
        f.write_text(json.dumps(payload), encoding="utf-8")
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert {"docs/a.md", "docs/b.md"} <= set(counter.paths)

    def test_a_corrupt_cache_file_forces_a_full_rebuild(self, repo, inc_dir, monkeypatch):
        _compile(repo)
        _cache_file(inc_dir).write_text("{not json", encoding="utf-8")
        counter = _ExtractionCounter(monkeypatch)
        _compile(repo)
        assert {"docs/a.md", "docs/b.md"} <= set(counter.paths)

    def test_a_different_source_does_not_share_a_cache(self, repo):
        """`--docs` and `--code` mine the same checkout differently, so one
        warming the cache must not let the other reuse its rows."""
        from praxis.compiler.incremental import cache_key

        assert cache_key("docs", repo, "local/repo") != cache_key("code", repo, "local/repo")

    def test_a_different_label_does_not_share_a_cache(self, repo):
        """The label reaches claim ids through the repository field, so two
        labels over one checkout are two different compilations."""
        from praxis.compiler.incremental import cache_key

        assert cache_key("docs", repo, "local/repo") != cache_key("docs", repo, "other/repo")


class TestClaimOrderIsPreserved:
    def test_reused_claims_keep_their_full_rebuild_position(self, repo, tmp_path, monkeypatch):
        """Claim order feeds `skills draft`'s clustering, so reuse must splice
        rows back where a full rebuild would have put them, not append them."""
        _compile(repo)
        (repo / "docs" / "b.md").write_text(_CACHE_V2, encoding="utf-8")
        incremental = [c.id for c in _compile(repo)[1]]
        assert len(incremental) > 1, "need >1 claim or order cannot be asserted"
        monkeypatch.setenv("PRAXIS_INCREMENTAL_DIR", str(tmp_path / "cold2"))
        assert incremental == [c.id for c in _compile(repo)[1]]
