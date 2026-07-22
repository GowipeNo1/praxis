"""TTFCS timing on `praxis build` — reported, but never in the hash.

`praxis build` prints a real time-to-first-certified-skill wall-clock number for
the metrics story. This proves two things: the `built in X.Xs` line is emitted,
and the timing is PRINT-ONLY — the brain artifact stays byte-identical across
rebuilds, so `brain_hash` never depends on wall-clock (frozen determinism).
"""
from __future__ import annotations

from praxis.commands.build import _format_ttfcs

DOC = """# Contributing

We always run the formatter before committing.

Every new lint rule must land with a test.
"""


# ── the pure metric: format an already-measured perf_counter delta ───────────────

def test_format_ttfcs_renders_one_decimal_seconds():
    assert _format_ttfcs(1.23) == "built in 1.2s"
    assert _format_ttfcs(0.0) == "built in 0.0s"
    assert _format_ttfcs(12.049) == "built in 12.0s"


def test_format_ttfcs_shape():
    line = _format_ttfcs(3.14159)
    assert line.startswith("built in ")
    assert line.endswith("s")


# ── CLI: timing is reported without breaking determinism ─────────────────────────

def _build_docs_repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    (repo / "CONTRIBUTING.md").write_text(DOC, encoding="utf-8")
    return repo


def _ttfcs_line(output: str) -> str | None:
    """The `built in X.Xs` line, if the build emitted one."""
    for line in output.splitlines():
        stripped = line.strip()
        if stripped.startswith("built in ") and stripped.endswith("s"):
            return stripped
    return None


def _run_build(tmp_path, monkeypatch, brain_name):
    """Offline `--docs` build (no LLM) into an isolated brain dir. Returns result."""
    from typer.testing import CliRunner
    from praxis.commands.build import app as build_app

    repo = _build_docs_repo(tmp_path)
    brain_dir = tmp_path / brain_name
    # Isolate both stores so we never touch ~/.praxis and stay deterministic.
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain_dir))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "store"))
    result = CliRunner().invoke(build_app, ["--docs", str(repo)])
    return result, brain_dir


def test_build_reports_ttfcs(tmp_path, monkeypatch):
    result, _ = _run_build(tmp_path, monkeypatch, "brain")
    assert result.exit_code == 0, result.output
    assert _ttfcs_line(result.output) is not None, result.output


def test_timing_does_not_change_brain_hash(tmp_path, monkeypatch):
    """Two builds of the same source print different timings but must seal an
    identical brain — proof the wall-clock never leaks into `brain_hash`."""
    from praxis.brain.artifact import load_artifact

    r1, brain1 = _run_build(tmp_path, monkeypatch, "brain1")
    r2, brain2 = _run_build(tmp_path, monkeypatch, "brain2")
    assert r1.exit_code == 0 and r2.exit_code == 0, (r1.output, r2.output)
    assert _ttfcs_line(r1.output) is not None and _ttfcs_line(r2.output) is not None

    h1 = load_artifact(brain1, verify=True).manifest.brain_hash
    h2 = load_artifact(brain2, verify=True).manifest.brain_hash
    assert h1 == h2, "timing leaked into the brain hash — rebuild is not byte-identical"

    # And the printed timing is nowhere in the sealed manifest.
    manifest_text = (brain1 / "manifest.json").read_text(encoding="utf-8")
    assert "built in" not in manifest_text
