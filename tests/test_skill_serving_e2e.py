"""S3 e2e gate — THE spike go/no-go (docs/SPRINTS.md S3).

Messy public ruff threads -> a certified, evidence-cited skill -> served over the
*real* MCP `skills` tool -> citations are clickable ruff permalinks. And the skill
is sealed inside the tamper-evident brain: you cannot smuggle an unhashed skill
into the served set (verify() catches it), so "served" implies "certified + hashed".

This drives the whole path an agent hits at execution time — certify, fold into a
hashed artifact, load with integrity verification, call the JSON-RPC `skills` tool
— on real public data, not fixtures. Green here = the spike works end to end.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.commands.skills import write_drafts, approve_skill, collect_certified
from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.github_threads import ingest
from praxis.distiller.skill_distiller import distill, UNCITED, is_certifiable
from praxis.errors import BrainError

REPO = "astral-sh/ruff"
RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"
RUFF_PERMALINK = "https://github.com/astral-sh/ruff/"

pytestmark = pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")


def _ruff_entities_claims():
    _, chunks = ingest(RUFF_CACHE, "ws", REPO)
    comp = ConversationCompiler()
    ents, claims = {}, []
    for ch in chunks:
        e, cl, _ = comp.compile_chunk(ch, "ws")
        for ent in e:
            ents[ent.id] = ent      # dedup Process entities by id
        claims.extend(cl)
    return list(ents.values()), claims


def _certify_one(store: Path) -> str:
    """Distill ruff -> certify the strongest cluster. Returns the certified filename."""
    _, claims = _ruff_entities_claims()
    drafts = distill(claims)
    assert drafts, "gate: >=1 skill distilled from messy ruff threads"
    write_drafts(drafts, store)
    approve_skill(drafts[0].name, store)          # refuses [uncited]; ruff drafts are clean
    return f"{drafts[0].name}.md"


def _served_brain(brain_dir: Path, store: Path):
    ents, claims = _ruff_entities_claims()
    name = _certify_one(store)
    write_artifact(
        brain_dir, workspace_id="ws", workspace_name="ruff-spike", repositories=[],
        entities=ents, claims=claims, relationships=[], skills=collect_certified(store),
    )
    return load_artifact(brain_dir, verify=True), name


# ── THE gate: certified skill is served over MCP with clickable citations ────────

def test_certified_skill_served_over_mcp_with_clickable_citations(tmp_path):
    brain, name = _served_brain(tmp_path / "brain", tmp_path / "store")
    server = BrainMCPServer(brain)

    # 1. the `skills` tool lists the certified skill
    listing = server.call_tool("skills", {})
    assert name in listing["files"], f"{name} not served; got {listing['files']}"

    # 2. reading it returns the certified content, citations intact
    served = server.call_tool("skills", {"name": name})["content"]
    assert UNCITED not in served, "a served skill must never be uncited"
    assert "[evidence](" in served, "steps must render as clickable evidence links"
    assert RUFF_PERMALINK in served, "citations must be real ruff permalinks"
    assert is_certifiable(served)

    # 3. every evidence link is a real, clickable ruff URL
    urls = [seg.split(")")[0] for seg in served.split("[evidence](")[1:]]
    assert urls, "certified skill has at least one cited step"
    assert all(u.startswith(RUFF_PERMALINK) for u in urls), urls


def test_served_skill_survives_the_full_jsonrpc_request_surface(tmp_path):
    """The path an agent actually calls: tools/call over handle_request, not the
    in-process shortcut. Proves the citation survives JSON serialization framing."""
    brain, name = _served_brain(tmp_path / "brain", tmp_path / "store")
    server = BrainMCPServer(brain)

    resp = server.handle_request({
        "jsonrpc": "2.0", "id": 7, "method": "tools/call",
        "params": {"name": "skills", "arguments": {"name": name}},
    })
    assert "error" not in resp, resp
    payload = json.loads(resp["result"]["content"][0]["text"])
    assert RUFF_PERMALINK in payload["content"]


# ── the seal: served <=> certified-and-hashed ───────────────────────────────────

def test_unhashed_skill_cannot_be_smuggled_into_a_served_brain(tmp_path):
    """A skill dropped into a built brain_dir post-hoc breaks integrity — so the
    served set is exactly the certified-and-hashed set (the accountability moat)."""
    brain_dir = tmp_path / "brain"
    _served_brain(brain_dir, tmp_path / "store")

    (brain_dir / "skills" / "rogue.md").write_text("# not certified\n", encoding="utf-8")
    with pytest.raises(BrainError):
        load_artifact(brain_dir, verify=True)


def test_certified_skill_is_folded_into_the_brain_hash(tmp_path):
    """Editing a served skill's bytes must break the hash — the citation an agent
    reads is provably the one a human certified, not a later substitution."""
    brain_dir = tmp_path / "brain"
    _, name = _served_brain(brain_dir, tmp_path / "store")

    target = brain_dir / "skills" / name
    target.write_text(target.read_text(encoding="utf-8") + "\n- tampered\n", encoding="utf-8")
    with pytest.raises(BrainError):
        load_artifact(brain_dir, verify=True)


# ── `praxis build` CLI wiring: certify -> build -> serve, env-driven paths ───────

def test_build_command_produces_a_served_brain(tmp_path, monkeypatch):
    from typer.testing import CliRunner
    from praxis.commands.build import app as build_app

    store, brain_dir = tmp_path / "store", tmp_path / "brain"
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(store))
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain_dir))
    name = _certify_one(store)

    result = CliRunner().invoke(build_app, [])
    assert result.exit_code == 0, result.output
    assert "certified skill(s)" in result.output

    brain = load_artifact(brain_dir, verify=True)
    assert name in BrainMCPServer(brain).call_tool("skills", {})["files"]
