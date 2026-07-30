"""S-X2 — Verifiable answers: every served claim carries its inclusion proof.

S-X1 made the *artifact* partially verifiable. This sprint moves the property
onto the *answer*: an `ask`/`search`/`skills`/`get_context` response carries the
sealed bytes, the Merkle path, the root, and the certifier — so a consumer who
pinned the root once can check that what the gateway just said is what the
compiler sealed, without holding the artifact and without importing praxis.

Trust model under test: the **root is pinned out-of-band**. Everything else in
the response is untrusted and must prove itself against that root.
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.cloud import client
from praxis.cloud.gateway import gateway_server
from praxis.cloud.store import BlobStore
from praxis.contracts.claim_contract import ClaimContract

WS = "ws-x2"
TOKEN = "x2-token"
SKILL = "deploy-gateway.md"
VERIFIER = Path(__file__).resolve().parents[1] / "tools" / "verify_answer.py"


def _claim(i, obj, url):
    return ClaimContract(
        id=f"c{i}", subject="deploys", predicate="requires", object=obj,
        confidence=0.9, evidence=f"e{i}",
        metadata={"human_readable": obj, "evidence_url": url},
    )


def _write(brain_dir):
    return write_artifact(
        brain_dir, workspace_id=WS, workspace_name="X2", repositories=[], entities=[],
        claims=[
            _claim(1, "Deploys must be approved by a second engineer.", "docs/h.md#L9-L9"),
            _claim(2, "Migrations must be reviewed before merge.", "docs/h.md#L15-L15"),
            _claim(3, "Rollbacks must be rehearsed each quarter.", "docs/h.md#L21-L21"),
        ],
        relationships=[],
        skills={SKILL: "# Deploy the gateway\n\n1. praxis push\n"},
        decisions={},
    )


@pytest.fixture
def brain_dir(tmp_path):
    d = tmp_path / "brain"
    _write(d)
    return d


def _call(base_url, tool, arguments, req_id=1):
    body = json.dumps({
        "jsonrpc": "2.0", "id": req_id, "method": "tools/call",
        "params": {"name": tool, "arguments": arguments},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/mcp?workspace_id={WS}", data=body, method="POST",
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        assert resp.status == 200
        payload = json.loads(resp.read())
    return json.loads(payload["result"]["content"][0]["text"])


def _run_verifier(tmp_path, response, root):
    """Run the standalone verifier exactly as a consumer would: a separate
    interpreter, a directory that is not the repo, and no praxis on the path."""
    payload = tmp_path / "response.json"
    payload.write_text(json.dumps(response), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(VERIFIER), "--root", root, str(payload)],
        cwd=str(tmp_path), capture_output=True, text=True,
        env={"PATH": "", "SYSTEMROOT": "C:\\Windows", "PYTHONPATH": "", "PYTHONNOUSERSITE": "1"},
    )


class TestServedAnswersCarryTheirProof:
    def test_ask_response_carries_proof_root_and_certifier(self, brain_dir):
        brain = load_artifact(brain_dir)
        out = BrainMCPServer(brain).call_tool("ask", {"question": "who approves and who reviews"})
        assert out["evidence"], out
        for ev in out["evidence"]:
            assert ev["merkle_path"], "a served claim with no inclusion proof"
            assert ev["root"] == brain.manifest.merkle_root
            assert ev["sealed"], "the exact leaf bytes must be served"
            assert "certifier" in ev

    def test_search_and_get_context_claims_carry_proof(self, brain_dir):
        server = BrainMCPServer(load_artifact(brain_dir))
        for tool, args, key in (
            ("search", {"query": "migrations"}, "results"),
            ("get_context", {"task": "deploys"}, "claims"),
        ):
            items = server.call_tool(tool, args)[key]
            assert items, tool
            assert all(i["merkle_path"] and i["root"] for i in items), tool

    def test_skills_response_carries_its_proof(self, brain_dir):
        out = BrainMCPServer(load_artifact(brain_dir)).call_tool("skills", {"name": SKILL})
        assert out["merkle_path"] and out["root"]

    def test_sealed_bytes_match_the_displayed_claim(self, brain_dir):
        """The proof is over the sealed record; the human-facing fields must be
        that same record, or the proof would attest to something never shown."""
        out = BrainMCPServer(load_artifact(brain_dir)).call_tool("ask", {"question": "approved by a second engineer"})
        for ev in out["evidence"]:
            sealed = json.loads(ev["sealed"])
            assert sealed["object"] == ev["object"]
            assert sealed["metadata"]["evidence_url"] == ev["evidence_url"]


class TestIndependentVerifier:
    def test_verifier_imports_nothing_from_praxis(self):
        src = VERIFIER.read_text(encoding="utf-8")
        assert "praxis" not in src.replace("praxis-cli", ""), "verifier must stand alone"

    def test_live_gateway_response_verifies_end_to_end(self, brain_dir, tmp_path):
        store = BlobStore(tmp_path / "store")
        with gateway_server(store, TOKEN) as base_url:
            client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=False)
            out = _call(base_url, "ask", {"question": "what must migrations have"})
        root = load_artifact(brain_dir).manifest.merkle_root
        result = _run_verifier(tmp_path, out, root)
        assert result.returncode == 0, result.stdout + result.stderr

    def test_verifier_rejects_a_response_whose_root_is_not_the_pinned_one(self, brain_dir, tmp_path):
        out = BrainMCPServer(load_artifact(brain_dir)).call_tool("ask", {"question": "approved by a second engineer"})
        result = _run_verifier(tmp_path, out, "f" * 64)
        assert result.returncode == 1, result.stdout + result.stderr


class TestALyingGatewayIsCaught:
    """The sprint's whole claim: trust moves from the gateway to the proof."""

    def test_gateway_that_alters_one_word_of_a_served_claim_is_caught(
        self, brain_dir, tmp_path, monkeypatch
    ):
        real = BrainMCPServer._claim_view

        def lying_view(self, c):
            view = real(self, c)
            view["object"] = view["object"].replace("second", "any")
            view["statement"] = view["statement"].replace("second", "any")
            return view

        monkeypatch.setattr(BrainMCPServer, "_claim_view", lying_view)

        store = BlobStore(tmp_path / "store")
        with gateway_server(store, TOKEN) as base_url:
            client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=False)
            out = _call(base_url, "ask", {"question": "what must deploys be approved by"})

        assert any("any engineer" in e["object"] for e in out["evidence"]), out
        root = load_artifact(brain_dir).manifest.merkle_root
        result = _run_verifier(tmp_path, out, root)
        assert result.returncode == 1, "the altered claim verified — the proof proves nothing"

    def test_gateway_that_alters_the_sealed_bytes_too_is_caught(self, brain_dir, tmp_path):
        """The thorough lie: rewrite the sealed record as well, so the response is
        self-consistent. Only the pinned root catches this one."""
        out = BrainMCPServer(load_artifact(brain_dir)).call_tool("ask", {"question": "approved by a second engineer"})
        for ev in out["evidence"]:
            ev["sealed"] = ev["sealed"].replace("second", "any")
            ev["object"] = ev["object"].replace("second", "any")
        root = load_artifact(brain_dir).manifest.merkle_root
        assert _run_verifier(tmp_path, out, root).returncode == 1

    def test_gateway_cannot_replay_a_claim_under_another_id(self, brain_dir, tmp_path):
        out = BrainMCPServer(load_artifact(brain_dir)).call_tool("ask", {"question": "approved by a second engineer"})
        ev = out["evidence"][0]
        ev["id"] = "c99"
        root = load_artifact(brain_dir).manifest.merkle_root
        assert _run_verifier(tmp_path, out, root).returncode == 1
