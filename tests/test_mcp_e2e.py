"""End-to-end MCP gate: build a brain artifact, load it, drive the stdio server's
handle_request with a real JSON-RPC search call, assert it returns a hit.

This is the Part-1 verification gate for the port: proves the engine + brain +
MCP surface work together on the new `praxis` package, not just in isolation.
"""
from __future__ import annotations

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.brain_manifest_contract import RepositorySource
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.relationship_contract import RelationshipContract


def _build_brain(brain_dir):
    write_artifact(
        brain_dir,
        workspace_id="ws1",
        workspace_name="Fixture",
        repositories=[RepositorySource(id="backend", source_commit="abc123")],
        entities=[EntityContract(id="ent-1", name="RefundService", kind="Class",
                                 repository="backend", document="refund.py", chunk="c1",
                                 evidence_id="ev1", metadata={})],
        claims=[ClaimContract(id="claim-1", subject="RefundService", predicate="handles",
                              object="refund approval", confidence=0.9, evidence="ev1",
                              metadata={"human_readable": "RefundService handles refund approval"})],
        relationships=[RelationshipContract(id="rel-1", source="ent-1", target="ent-1",
                                            type="contains", evidence_id="ev1", metadata={})],
        skills={"SKILLS.md": "# Skills\n"},
    )
    return load_artifact(brain_dir, verify=True)


def test_mcp_search_returns_hit(tmp_path):
    brain = _build_brain(tmp_path / "brain")
    server = BrainMCPServer(brain)

    req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "search", "arguments": {"query": "refund", "limit": 5}},
    }
    resp = server.handle_request(req)

    assert resp["id"] == 1
    assert "error" not in resp, resp
    # The refund claim must surface somewhere in the tool result payload.
    assert "refund" in str(resp["result"]).lower()


def test_mcp_initialize_handshake(tmp_path):
    brain = _build_brain(tmp_path / "brain")
    server = BrainMCPServer(brain)
    resp = server.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}})
    assert resp["result"]["serverInfo"]["name"] == "praxis-brain"
