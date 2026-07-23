"""S5 drift v0 — a certified skill goes stale when a new claim contradicts it.

Drift is a deterministic projection over claims (no LLM, no new object types):
a certified skill step asserts a rule verbatim; a later claim contradicting it
flags the skill stale. Two shallow-feature shapes are caught (de Marneffe et al.
ACL'08 "simpler" contradictions): polarity flip ("PRs must be reviewed" -> "must
NOT be reviewed") and value swap on a functional attribute ("use tabs" -> "use
spaces", "line length 88" -> "100"). Value swap fires only on curated single-
valued attributes (Ritter et al. EMNLP'08 guardrail). Open-paraphrase antonyms
outside the closed sets remain the ceiling (WordNet / NLI, model-backed).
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


def test_value_swap_closed_set_flags_stale():
    # Closed-set functional attribute (indent-style): tabs vs spaces contradicts.
    skills = _skill("indent", "Use tabs for indentation")
    claims = [_claim("indent", "has_convention", "Use spaces for indentation")]
    stale = detect_drift(skills, claims)
    assert [s["skill"] for s in stale] == ["indent"]


def test_value_swap_numeric_flags_stale():
    skills = _skill("line-length", "Set the max line length to 88")
    claims = [_claim("line-length", "has_convention", "Set the max line length to 100")]
    assert [s["skill"] for s in detect_drift(skills, claims)] == ["line-length"]


def test_non_functional_multivalue_does_not_flag():
    # Guardrail (Ritter et al.): naming BOTH values isn't asserting a single one.
    skills = _skill("indent", "Use tabs for indentation")
    claims = [_claim("indent", "has_convention", "Use tabs and spaces are both fine for indentation")]
    assert detect_drift(skills, claims) == []


def test_value_swap_different_rule_does_not_flag():
    # Same exclusive values but DIFFERENT rule (different subject) => not a conflict.
    skills = _skill("indent", "Use tabs for indentation in the Makefile")
    claims = [_claim("editorconfig", "has_convention", "Use spaces to align the changelog columns")]
    assert detect_drift(skills, claims) == []


def test_open_paraphrase_value_swap_is_the_ceiling():
    # Not in any closed set (semantic antonym) — deterministic drift can't catch it;
    # this is the documented WordNet/NLI escalation boundary, asserted as a gap.
    skills = _skill("ci", "Deploys should be gradual")
    claims = [_claim("ci", "has_convention", "Deploys should be immediate")]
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
