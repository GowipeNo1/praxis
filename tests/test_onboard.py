"""S6 onboarding wedge — brain/onboarding.py + the get_context MCP tool.

Tiny-brain fixture asserts the brief cites its evidence; a skipif-cache test checks
the brief renders non-empty on the real ruff corpus.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.brain.onboarding import get_context, project_area, render_brief
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract

RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"
URL = "https://example.com/repo/blob/main/CONTRIBUTING.md#L10-L14"


def _brain(brain_dir: Path):
    ent = EntityContract(
        id="e1", name="release process", kind="Process", repository="partner/repo",
        document="CONTRIBUTING.md", chunk="c1", evidence_id="ev1", metadata={},
    )
    claim = ClaimContract(
        id="cl1", subject="release process", predicate="requires",
        object="tag the release before publishing", confidence=0.85, evidence="ev1",
        metadata={"human_readable": "You must tag the release before publishing",
                  "evidence_url": URL, "author": "alice", "thread_title": "release process"},
    )
    write_artifact(brain_dir, workspace_id="w", workspace_name="partner", repositories=[],
                   entities=[ent], claims=[claim], relationships=[], skills={})
    return load_artifact(brain_dir, verify=True)


def test_project_area_buckets_rules_and_captures_metadata(tmp_path):
    brain = _brain(tmp_path / "brain")
    proj = project_area(brain, "release")
    assert proj["n_claims"] == 1
    assert proj["rules"] and not proj["decisions"]
    rule = proj["rules"][0]
    assert rule["statement"] == "You must tag the release before publishing"
    assert rule["citation"]["url"] == URL
    assert "CONTRIBUTING.md" in proj["files"]
    assert proj["people"] == ["alice"]


def test_render_brief_cites_every_rule(tmp_path):
    brain = _brain(tmp_path / "brain")
    brief = render_brief(project_area(brain, "release"), "release")
    assert "# Onboarding brief: release" in brief
    assert "You must tag the release before publishing" in brief
    assert URL in brief          # the evidence link is present
    assert "CONTRIBUTING.md" in brief
    assert "alice" in brief


def test_get_context_returns_claims_with_citations(tmp_path):
    brain = _brain(tmp_path / "brain")
    ctx = get_context(brain, "release", limit=5)
    assert ctx["query"] == "release"
    assert ctx["claims"] and ctx["claims"][0]["statement"].startswith("You must tag")
    assert ctx["citations"] and ctx["citations"][0]["url"] == URL
    assert ctx["confidence"] == 0.85


def test_empty_area_renders_honest_placeholder(tmp_path):
    brain = _brain(tmp_path / "brain")
    brief = render_brief(project_area(brain, "kubernetes helm charts"), "kubernetes helm charts")
    assert "No compiled claims match" in brief


def test_get_context_tool_listed_and_served(tmp_path):
    brain = _brain(tmp_path / "brain")
    server = BrainMCPServer(brain)
    assert any(t["name"] == "get_context" for t in server.list_tools())
    result = server.call_tool("get_context", {"task": "release"})
    assert result["claims"][0]["citation"]["url"] == URL


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_brief_renders_on_real_ruff_corpus(tmp_path):
    from praxis.connectors.github_threads import ingest
    from praxis.compiler.providers.conversation import ConversationCompiler

    _, chunks = ingest(RUFF_CACHE, "ws", "astral-sh/ruff")
    entities, claims, rels = [], [], []
    compiler = ConversationCompiler()
    for ch in chunks:
        e, c, r = compiler.compile_chunk(ch, "ws")
        entities += e; claims += c; rels += r
    brain_dir = tmp_path / "brain"
    write_artifact(brain_dir, workspace_id="ws", workspace_name="ruff", repositories=[],
                   entities=entities, claims=claims, relationships=rels, skills={})
    brain = load_artifact(brain_dir, verify=True)
    brief = render_brief(project_area(brain, "release"), "release")
    assert brief.strip() and "# Onboarding brief: release" in brief
    assert "http" in brief  # at least one real evidence permalink surfaced
