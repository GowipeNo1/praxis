"""S2 distiller evals — faithfulness of drafted skills + [uncited] gating.

The distiller clusters surviving claims by topic and drafts one SKILL.md per
cluster. Per ADR-0002 it COMPOSES and CITES; it never authors normative content:
every step is a verbatim claim `object` with its permalink. This suite is the
drafter faithfulness gate (alongside test_conversation_faithfulness.py):

  - clustering is deterministic and topic-coherent;
  - near-duplicate spans are merged (stdlib difflib);
  - every rendered step is verbatim in its evidence chunk AND carries a real
    permalink — no [uncited] leaks on real ruff data;
  - an uncited step blocks `approve`;
  - approve promotes a clean draft from drafts/ to certified/.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from praxis.contracts.claim_contract import ClaimContract
from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.github_threads import ingest

from praxis.distiller.skill_distiller import (
    UNCITED,
    cluster_claims,
    draft_skill,
    render_skill,
    is_certifiable,
    distill,
)

WS = "ws"
REPO = "astral-sh/ruff"
RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"

_FRONTMATTER = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
_STEP_URL = re.compile(r"\]\((https?://[^\s)]+)\)")


def _claim(subject: str, predicate: str, obj: str, url: str) -> ClaimContract:
    return ClaimContract(
        id=f"{subject}|{predicate}|{obj}",
        subject=subject, predicate=predicate, object=obj,
        confidence=0.7, evidence="ev",
        metadata={"evidence_url": url, "human_readable": obj, "thread_title": subject},
    )


def _ruff_claims():
    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    comp = ConversationCompiler()
    claims, by_url = [], {}
    for ch in chunks:
        by_url.setdefault(ch.metadata.get("url", ""), []).append(ch)
        _, cl, _ = comp.compile_chunk(ch, WS)
        claims.extend(cl)
    return claims, by_url


# ── clustering ────────────────────────────────────────────────────────────────

def test_cluster_is_deterministic_and_topic_coherent():
    claims = [
        _claim("Release process", "requires", "We always tag from main.", "u1"),
        _claim("Release process", "prohibits", "We never merge a red build.", "u2"),
        _claim("Lint rules", "requires", "Every rule ships with a test.", "u3"),
        _claim("Lint rules", "requires", "Every rule ships with a test case.", "u4"),
    ]
    a = cluster_claims(claims)
    b = cluster_claims(list(reversed(claims)))
    keys_a = [c.topic for c in a]
    keys_b = [c.topic for c in b]
    assert keys_a == keys_b, "clustering must be order-independent / deterministic"
    # each cluster's claims share one topic
    for cl in a:
        assert len({cc.subject for cc in cl.claims}) == 1


def test_thin_clusters_dropped():
    claims = [_claim("Solo topic", "requires", "We always X here.", "u1")]  # 1 claim
    assert cluster_claims(claims) == [], "a single-claim topic is not skill-worthy"


def test_near_duplicate_spans_merged():
    claims = [
        _claim("Lint rules", "requires", "Every new rule must land with a test.", "u1"),
        _claim("Lint rules", "requires", "Every new rule must land with a test!", "u2"),
        _claim("Lint rules", "prohibits", "We never skip the CHANGELOG entry.", "u3"),
    ]
    [cluster] = cluster_claims(claims)
    draft = draft_skill(cluster)
    objs = [s.object for s in draft.steps]
    assert len(objs) == 2, f"near-dup rule should collapse to one step, got {objs}"


# ── SKILL.md shape (agentskills.io spec) ────────────────────────────────────────

def test_render_has_valid_frontmatter():
    claims = [
        _claim("Release process", "requires", "We always tag from main.", "u1"),
        _claim("Release process", "prohibits", "We never merge a red build.", "u2"),
    ]
    [cluster] = cluster_claims(claims)
    md = render_skill(draft_skill(cluster))
    fm = _FRONTMATTER.match(md)
    assert fm, "SKILL.md must open with --- frontmatter ---"
    body = fm.group(1)
    name = re.search(r"^name:\s*(.+)$", body, re.MULTILINE).group(1).strip()
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name), f"name not kebab-case: {name}"
    assert re.search(r"^description:\s*\S", body, re.MULTILINE), "description required"


# ── [uncited] gating ────────────────────────────────────────────────────────────

def test_uncited_step_blocks_certification():
    claims = [
        _claim("Release process", "requires", "We always tag from main.", "u1"),
        _claim("Release process", "prohibits", "We never merge a red build.", ""),  # no url
    ]
    [cluster] = cluster_claims(claims)
    md = render_skill(draft_skill(cluster))
    assert UNCITED in md, "a step with no permalink must render [uncited]"
    assert not is_certifiable(md), "[uncited] must block certification"


def test_fully_cited_draft_is_certifiable():
    claims = [
        _claim("Release process", "requires", "We always tag from main.", "u1"),
        _claim("Release process", "prohibits", "We never merge a red build.", "u2"),
    ]
    [cluster] = cluster_claims(claims)
    md = render_skill(draft_skill(cluster))
    assert UNCITED not in md
    assert is_certifiable(md)


# ── THE drafter faithfulness gate — on real ruff claims ─────────────────────────

# ── CLI approve wiring: enforces the gate end-to-end ────────────────────────────

def test_approve_promotes_clean_and_refuses_uncited(tmp_path):
    from praxis.commands.skills import write_drafts, approve_skill, list_skills

    clean = draft_skill(cluster_claims([
        _claim("Release process", "requires", "We always tag from main.", "u1"),
        _claim("Release process", "prohibits", "We never merge a red build.", "u2"),
    ])[0])
    dirty = draft_skill(cluster_claims([
        _claim("Lint rules", "requires", "Every rule ships with a test.", "u3"),
        _claim("Lint rules", "prohibits", "We never skip the CHANGELOG.", ""),  # uncited
    ])[0])
    write_drafts([clean, dirty], tmp_path)

    approve_skill(clean.name, tmp_path)
    assert f"{clean.name}.md" in list_skills(tmp_path)["certified"]
    assert f"{clean.name}.md" not in list_skills(tmp_path)["drafts"]

    with pytest.raises(ValueError):
        approve_skill(dirty.name, tmp_path)
    assert f"{dirty.name}.md" not in list_skills(tmp_path)["certified"], "uncited never certified"


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_drafter_faithfulness_on_real_ruff():
    """Every rendered step is a verbatim substring of its cited turn AND carries a
    real ruff permalink; nothing on real data renders [uncited]. This is the S2
    gate: skills inherit ADR-0001 by construction, end-to-end through the render."""
    claims, by_url = _ruff_claims()
    drafts = distill(claims)
    assert drafts, "gate: >=1 SKILL.md distilled from the ruff corpus"

    for draft in drafts:
        md = render_skill(draft)
        assert UNCITED not in md, f"real ruff claim rendered uncited in {draft.name}"
        for step in draft.steps:
            assert step.evidence_url, "every step must carry a permalink"
            assert step.evidence_url.startswith("https://github.com/astral-sh/ruff/"), \
                f"not a real ruff permalink: {step.evidence_url}"
            # faithfulness: the step's object is verbatim in some turn at that url
            turns = by_url.get(step.evidence_url, [])
            assert any(step.object in ch.text for ch in turns), \
                f"step object not verbatim in its evidence turn: {step.object[:60]!r}"
            # and the render didn't mangle it
            assert step.object in md and step.evidence_url in md
