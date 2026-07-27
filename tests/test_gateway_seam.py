"""The two S-P1 bugs only appear at the seam, so a local suite alone cannot close them.

Both defects lived where the gateway meets the shared core: the gateway serves
the *kernel's* `BrainMCPServer`, which lacked the corpus filter, and it
materializes one brain directory that every workspace member is served from.
These drive a real gateway over HTTP rather than calling the server in-process.
"""
from __future__ import annotations

import json
import urllib.request

import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.cloud import client
from praxis.cloud.gateway import gateway_server
from praxis.cloud.store import BlobStore
from praxis.contracts.claim_contract import ClaimContract

WS = "ws-seam"
TOKEN = "seam-token"


def _claim(i, obj, url):
    return ClaimContract(
        id=f"c{i}", subject="README.md", predicate="prohibits", object=obj,
        confidence=0.9, evidence=f"e{i}",
        metadata={"human_readable": obj, "evidence_url": url},
    )


@pytest.fixture
def brain_dir(tmp_path):
    d = tmp_path / "brain"
    write_artifact(
        d, workspace_id=WS, workspace_name="Seam", repositories=[], entities=[],
        claims=[
            # The shape of the recorded 2026-07-26 demo blocker: marketing prose
            # sitting in the corpus under a deontic predicate.
            _claim(1, "Praxis must be the fastest way to compile your company.", "README.md#L1-L1"),
            _claim(2, "Deploys must be approved by a second engineer.", "docs/h.md#L9-L9"),
            _claim(3, "Migrations must be reviewed before merge.", "docs/h.md#L15-L15"),
        ],
        relationships=[], skills={}, decisions={},
    )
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


def test_the_fabricating_query_refuses_over_the_gateway(brain_dir):
    """`ask` about an absent topic used to return the README line above, joined
    into prose under predicate `prohibits`. Over HTTP, it must refuse."""
    store = BlobStore(brain_dir.parent / "store")
    with gateway_server(store, TOKEN) as base_url:
        client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=False)

        out = _call(base_url, "ask", {"question": "what must the kubernetes ingress do"})
        assert out["evidence"] == []
        assert "no claims" in out["answer"].lower()
        assert "fastest way" not in out["answer"]

        # ...and a real question still answers, with its permalink.
        hit = _call(base_url, "search", {"query": "migrations"}, req_id=2)["results"]
        assert hit and hit[0]["evidence_url"] == "docs/h.md#L15-L15"


def test_a_session_write_survives_a_gateway_restart(brain_dir):
    """A session written through the gateway used to land inside the materialized
    brain dir, so the next `load_artifact(verify=True)` — which a restart forces —
    raised BrainError and the workspace stopped serving entirely."""
    store = BlobStore(brain_dir.parent / "store")

    with gateway_server(store, TOKEN) as base_url:
        client.push(brain_dir, base_url, TOKEN, workspace_id=WS, delete_after=False)
        created = _call(base_url, "session.create", {"title": "seam"})
        assert created["session_id"]
        _call(base_url, "session.add_message",
              {"session_id": created["session_id"], "role": "user", "content": "hi"}, req_id=2)

    # Fresh process-equivalent: new gateway, cold cache, seal re-verified on load.
    with gateway_server(store, TOKEN) as base_url:
        listed = _call(base_url, "session.list", {})
        assert listed["total"] >= 1

    # The artifact itself still verifies — the session never entered the hash.
    load_artifact(store.materialize(store.get_ref(WS)), verify=True)
