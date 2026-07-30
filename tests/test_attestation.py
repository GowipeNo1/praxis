"""S-X4 — reproducible-compilation attestation.

`praxis build` records what it compiled (input digests + toolchain + config) and
what came out (`brain_hash`); `praxis verify --recompute` re-runs the compiler
and byte-compares. These are the sprint's three gate clauses:

1. two independent compiles of the same pinned inputs -> identical `brain_hash`;
2. a one-byte input change -> mismatch caught by `verify --recompute`;
3. the attestation schema is documented (every top-level key appears in
   `docs/attestation-schema.md`, so the patent disclosure cites a real doc).

**Honest limit on clause 1.** A genuinely separate physical machine is not
available to the suite, so `test_independent_compiles_agree` runs each compile in
its OWN subprocess, with its own cwd, HOME/TMP, brain dir, skills store, and a
DIFFERENT absolute source path — i.e. everything machine-local that could leak
into the hash is varied. Same OS and same interpreter build are NOT varied: that
residual (a Windows-vs-Linux or CPython-version difference) is untested here and
is recorded as such in `SHARED_TASK_NOTES.md`.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

DOC = """# Contributing

Every pull request must be reviewed by a maintainer before merge.

We always run the formatter before committing.

Every new lint rule must land with a test.
"""

PINNED_REPO = "pinned/fixture"


def _fixture_repo(root: Path, name: str) -> Path:
    """The pinned input corpus, at a caller-chosen absolute path."""
    repo = root / name
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    return repo


def _build(tmp_path: Path, monkeypatch, *, source: Path, brain_name: str = "brain"):
    from praxis.commands.build import app as build_app

    brain_dir = tmp_path / brain_name
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain_dir))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "store"))
    monkeypatch.delenv("PRAXIS_LLM_JUDGE", raising=False)
    monkeypatch.delenv("PRAXIS_LLM_BACKUP", raising=False)
    result = CliRunner().invoke(build_app, ["--docs", str(source), "--repo", PINNED_REPO])
    assert result.exit_code == 0, result.output
    return brain_dir


def _manifest(brain_dir: Path) -> dict:
    return json.loads((brain_dir / "manifest.json").read_text(encoding="utf-8"))


def _verify(tmp_path: Path, monkeypatch, brain_dir: Path, *, source: Path):
    from praxis.commands.verify import app as verify_app

    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain_dir))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "store"))
    return CliRunner().invoke(verify_app, ["--recompute", "--source", str(source)])


# ── clause 1: independent compiles of the same pinned inputs agree ──────────────

def _subprocess_build(root: Path, tag: str, doc_root: Path) -> dict:
    """Compile in a fresh process with its own cwd/HOME/TMP/stores. Returns the manifest."""
    home = root / f"home-{tag}"
    tmp = root / f"tmp-{tag}"
    cwd = root / f"cwd-{tag}"
    brain = root / f"brain-{tag}"
    for d in (home, tmp, cwd):
        d.mkdir(parents=True, exist_ok=True)

    env = {
        k: v for k, v in os.environ.items()
        if k in {"PATH", "SYSTEMROOT", "SystemRoot", "COMSPEC", "PATHEXT", "WINDIR"}
    }
    env.update({
        "HOME": str(home), "USERPROFILE": str(home),
        "TMP": str(tmp), "TEMP": str(tmp), "TMPDIR": str(tmp),
        "PRAXIS_BRAIN_DIR": str(brain),
        "PRAXIS_SKILLS_DIR": str(root / f"store-{tag}"),
        "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
        "PYTHONHASHSEED": "random",  # a shared seed would hide dict-order leaks
    })
    proc = subprocess.run(
        [sys.executable, "-m", "praxis.main", "build",
         "--docs", str(doc_root), "--repo", PINNED_REPO],
        cwd=cwd, env=env, capture_output=True, text=True, timeout=300,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return _manifest(brain)


def test_independent_compiles_agree(tmp_path):
    """Same pinned inputs, two isolated processes at different absolute paths ->
    identical brain_hash and identical recorded input digests."""
    a = _subprocess_build(tmp_path, "a", _fixture_repo(tmp_path, "src-alpha"))
    b = _subprocess_build(tmp_path, "b", _fixture_repo(tmp_path, "source-beta-renamed"))

    assert a["brainHash"] == b["brainHash"], "compilation is not reproducible across processes"
    assert a["attestation"]["inputDigests"] == b["attestation"]["inputDigests"]
    assert a["attestation"]["outputHash"] == a["brainHash"]
    # Machine-local paths are RECORDED but must not be part of what agrees.
    assert a["attestation"]["source"]["path"] != b["attestation"]["source"]["path"]


# ── clause 2: a one-byte input change is caught ─────────────────────────────────

def test_verify_recompute_passes_on_untouched_source(tmp_path, monkeypatch):
    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    result = _verify(tmp_path, monkeypatch, brain, source=source)
    assert result.exit_code == 0, result.output
    assert "reproduced" in result.output.lower()


def test_one_byte_input_change_is_caught(tmp_path, monkeypatch):
    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)

    doc = source / "CONTRIBUTING.md"
    doc.write_text(DOC.replace("must be reviewed", "must bo reviewed"), encoding="utf-8")

    result = _verify(tmp_path, monkeypatch, brain, source=source)
    assert result.exit_code == 1, result.output
    assert "CONTRIBUTING.md" in result.output


def test_added_input_file_is_caught(tmp_path, monkeypatch):
    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    (source / "EXTRA.md").write_text("# Extra\n\nEvery deploy must be approved.\n", encoding="utf-8")

    result = _verify(tmp_path, monkeypatch, brain, source=source)
    assert result.exit_code == 1, result.output
    assert "EXTRA.md" in result.output


def test_verify_without_recompute_still_checks_the_seal(tmp_path, monkeypatch):
    """`praxis verify` alone is the ADR-0003 seal check; tampering fails closed."""
    from praxis.commands.verify import app as verify_app

    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain))

    ok = CliRunner().invoke(verify_app, [])
    assert ok.exit_code == 0, ok.output

    claims = brain / "claims" / "claims.jsonl"
    claims.write_bytes(claims.read_bytes() + b'{"tampered":true}\n')
    bad = CliRunner().invoke(verify_app, [])
    assert bad.exit_code == 1, bad.output


# ── the attestation itself: honest, and outside the seal ────────────────────────

def test_attestation_does_not_change_brain_hash(tmp_path, monkeypatch):
    """The attestation lives in manifest.json, which brain_hash excludes — so
    recording it cannot alter the sealed content it describes."""
    from praxis.brain.artifact import _collect_hashable_files, _compute_hash

    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    manifest = _manifest(brain)
    assert manifest["attestation"] is not None
    assert _compute_hash(_collect_hashable_files(brain)) == manifest["brainHash"]


def test_attestation_records_deterministic_config_when_no_llm(tmp_path, monkeypatch):
    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    config = _manifest(brain)["attestation"]["config"]
    assert config["deterministic"] is True
    assert config["llmJudge"] is False and config["llmBackup"] is False


def test_attestation_marks_llm_build_non_deterministic(tmp_path, monkeypatch):
    """An LLM tier in the loop means the compile is NOT reproducible — the
    attestation must say so rather than claim determinism it cannot deliver."""
    from praxis.brain.attestation import current_config

    monkeypatch.setenv("PRAXIS_LLM_JUDGE", "1")
    assert current_config()["deterministic"] is False


def test_certified_skills_are_inputs_too(tmp_path, monkeypatch):
    """Certified skills are folded into the artifact, so they are compilation
    inputs: changing one must be visible in the attestation."""
    source = _fixture_repo(tmp_path, "repo")
    store = tmp_path / "store" / "certified"
    store.mkdir(parents=True)
    (store / "rule.md").write_text("# Rule\n\n- step [src](http://x#L1)\n", encoding="utf-8")

    brain = _build(tmp_path, monkeypatch, source=source)
    digests = _manifest(brain)["attestation"]["inputDigests"]
    assert any(k.startswith("skills/") for k in digests), digests


# ── clause 3: the schema is documented ─────────────────────────────────────────

SCHEMA_DOC = Path(__file__).resolve().parents[1] / "docs" / "attestation-schema.md"


def test_attestation_schema_is_documented(tmp_path, monkeypatch):
    assert SCHEMA_DOC.exists(), f"missing {SCHEMA_DOC}"
    text = SCHEMA_DOC.read_text(encoding="utf-8")

    source = _fixture_repo(tmp_path, "repo")
    brain = _build(tmp_path, monkeypatch, source=source)
    attestation = _manifest(brain)["attestation"]

    undocumented = [k for k in attestation if k not in text]
    assert not undocumented, f"attestation keys missing from the schema doc: {undocumented}"
    for key in ("source", "toolchain", "config", "inputDigests", "outputHash"):
        for sub in attestation.get(key, {}) if isinstance(attestation.get(key), dict) else []:
            assert sub in text, f"{key}.{sub} undocumented"
