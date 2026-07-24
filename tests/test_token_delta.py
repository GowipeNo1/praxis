"""B2 token-delta harness (eval/token_delta.py) — schema + determinism.

The harness MEASURES bytes-served; it never asserts brain < baseline (that's the
measurement, published as-is). We check the report shape and that it's deterministic
given a fixed `at`."""
from __future__ import annotations

from pathlib import Path

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract
from praxis.eval.token_delta import measure


def _brain(brain_dir: Path):
    ent = EntityContract(id="e1", name="release", kind="Process", repository="r",
                         document="CONTRIBUTING.md", chunk="c1", evidence_id="ev1", metadata={})
    claim = ClaimContract(id="cl1", subject="release", predicate="requires",
                          object="tag before publishing", confidence=0.8, evidence="ev1",
                          metadata={"human_readable": "tag the release before publishing",
                                    "evidence_url": "https://x/CONTRIBUTING.md#L1"})
    write_artifact(brain_dir, workspace_id="w", workspace_name="p", repositories=[],
                   entities=[ent], claims=[claim], relationships=[],
                   skills={"release.md": "# Release\n- tag before publishing"})
    return load_artifact(brain_dir, verify=True)


def test_report_has_expected_schema(tmp_path):
    _brain(tmp_path / "brain")
    baseline = tmp_path / "CONTRIBUTING.md"
    baseline.write_text("x" * 500, encoding="utf-8")
    report = tmp_path / "report.json"
    out = measure(tmp_path / "brain", "how do we release?", [baseline],
                  report_path=report, at="2026-07-24T00:00:00Z")
    for key in ("question", "brain_bytes", "baseline_bytes", "ratio_baseline_over_brain",
                "skills_read", "measure", "at"):
        assert key in out
    assert out["brain_bytes"] > 0 and out["baseline_bytes"] == 500
    assert report.exists()
    assert "proxy" in out["measure"].lower()  # honesty label present


def test_deterministic_minus_timestamp(tmp_path):
    _brain(tmp_path / "brain")
    base = tmp_path / "f.md"
    base.write_text("hello", encoding="utf-8")
    a = measure(tmp_path / "brain", "release?", [base], at="T1")
    b = measure(tmp_path / "brain", "release?", [base], at="T2")
    a.pop("at"); b.pop("at")
    assert a == b, "measurement must be deterministic modulo the injected timestamp"


def test_missing_baseline_file_counts_zero(tmp_path):
    _brain(tmp_path / "brain")
    out = measure(tmp_path / "brain", "release?", [tmp_path / "nope.md"], at="T")
    assert out["baseline_bytes"] == 0
