"""S5 drift v0 — a certified skill goes stale when a new claim contradicts it.

Drift v0 is a deterministic projection over claims (no LLM, no new object types):
a certified skill step asserts a rule verbatim; a later claim that asserts the
SAME rule with opposite polarity ("PRs must be reviewed" -> "PRs must NOT be
reviewed") flags that skill stale. Value-swap contradictions ("use tabs" vs
"use spaces") are an explicit v0 ceiling — polarity flip only.
"""
from __future__ import annotations

from praxis.contracts.claim_contract import ClaimContract
from praxis.distiller.skill_distiller import (
    SkillStep,
    detect_drift,
    parse_skill_steps,
    render_skill,
    draft_skill,
    Cluster,
)


def _claim(subject: str, predicate: str, obj: str) -> ClaimContract:
    return ClaimContract(
        id=f"{subject}/{predicate}/{obj}",
        subject=subject,
        predicate=predicate,
        object=obj,
        confidence=0.9,
        evidence="ev",
        metadata={"evidence_url": "https://example.com/x#L1"},
    )


def _skill(name: str, obj: str) -> dict:
    return {name: [SkillStep(predicate="requires", object=obj, evidence_url="https://example.com/x#L1")]}


def test_polarity_flip_flags_skill_stale():
    skills = _skill("review-policy", "Every PR must be reviewed before merge")
    claims = [_claim("PR review", "prohibits", "Every PR must not be reviewed before merge")]
    stale = detect_drift(skills, claims)
    assert [s["skill"] for s in stale] == ["review-policy"]
    assert "must not be reviewed" in stale[0]["contradicting_claim"]


def test_agreeing_claim_does_not_flag():
    skills = _skill("review-policy", "Every PR must be reviewed before merge")
    claims = [_claim("PR review", "requires", "Every PR must be reviewed before merge")]
    assert detect_drift(skills, claims) == []


def test_unrelated_claim_does_not_flag():
    skills = _skill("review-policy", "Every PR must be reviewed before merge")
    claims = [_claim("formatting", "has_convention", "Use spaces, never tabs")]
    assert detect_drift(skills, claims) == []


def test_value_swap_is_a_known_v0_gap():
    # v0 ceiling: a value swap on the same subject is NOT caught (needs semantics).
    skills = _skill("indent", "Use tabs for indentation")
    claims = [_claim("indent", "has_convention", "Use spaces for indentation")]
    assert detect_drift(skills, claims) == []


def test_parse_skill_steps_roundtrips_a_rendered_skill():
    cluster = Cluster(
        topic="release process",
        claims=[_claim("release process", "requires", "Tag the release before publishing")],
    )
    md = render_skill(draft_skill(cluster))
    steps = parse_skill_steps(md)
    assert any("Tag the release before publishing" in s.object for s in steps)
    assert all(s.evidence_url.startswith("http") for s in steps)


def test_served_governance_skill_drift_flags_stale(tmp_path):
    # Projection over a brain_dir/skills/*.md + claims, as the MCP tool serves it.
    from praxis.brain.artifact import LoadedBrain
    from praxis.brain.governance import skill_drift

    cluster = Cluster(
        topic="release process",
        claims=[_claim("release process", "requires", "Tag the release before publishing")],
    )
    (tmp_path / "skills").mkdir()
    (tmp_path / "skills" / "release-process.md").write_text(
        render_skill(draft_skill(cluster)), encoding="utf-8"
    )
    brain = LoadedBrain(
        manifest=None, entities=[], relationships=[], brain_dir=tmp_path,
        claims=[_claim("release process", "prohibits", "Tag the release before not publishing")],
    )
    out = skill_drift(brain, {})
    assert out["total"] == 1
    assert out["stale_skills"][0]["skill"] == "release-process"


def test_detect_drift_over_parsed_skill_markdown():
    cluster = Cluster(
        topic="release process",
        claims=[_claim("release process", "requires", "Tag the release before publishing")],
    )
    md = render_skill(draft_skill(cluster))
    skills = {"release-process": parse_skill_steps(md)}
    claims = [_claim("release process", "prohibits", "Tag the release before not publishing")]
    stale = detect_drift(skills, claims)
    assert [s["skill"] for s in stale] == ["release-process"]
