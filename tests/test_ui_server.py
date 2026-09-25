"""The local UI server: ask/evidence/refusal payloads, runs in threads, and the paid-action guard."""
import http.client
import json
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

from praxis.brain import teammate as tm
from praxis.brain import ui_server
from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract


@pytest.fixture
def server(tmp_path):
    claims = [
        ClaimContract(id="c1", subject="migrations", predicate="require", object="approval from the DBA",
                      confidence=0.9, evidence="ev1",
                      metadata={"human_readable": "Schema migrations require approval from the DBA before merge.",
                                "evidence_url": "docs/handbook.md#L12"}),
    ]
    brain_dir = tmp_path / "brain"
    write_artifact(brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
                   entities=[], claims=claims, relationships=[], skills={}, decisions={})
    return BrainMCPServer(load_artifact(brain_dir))


def test_ask_payload_has_answer_evidence_and_sweep(server):
    state = ui_server.UIState(server)
    out = state.ask("who approves schema migrations?", evidence=True)
    assert not out["refused"]
    assert out["evidence"][0]["object"] == "approval from the DBA"
    assert out["evidence"][0]["evidence_url"] == "docs/handbook.md#L12"
    assert out["sweep"] and out["sweep"][0]["id"] == "c1"


def test_refusal_is_explicit_and_carries_no_answer(server):
    out = ui_server.UIState(server).ask("what is our refund policy?")
    assert out["refused"] and out["answer"] == "" and out["evidence"] == []
    assert "no evidence" in out["refusal"]


def test_a_task_runs_in_a_thread_and_reports_its_result(server, tmp_path):
    def fake_runner(srv, task, repo, **kw):
        return tm.RunResult(ok=True, report=f"did {task}", branch="praxis/x", commits=1, cost_usd=0.1)

    state = ui_server.UIState(server, repo_path=tmp_path, runner=fake_runner)
    run = state.start_run("fix it")
    assert run["status"] in ("running", "done")  # a fake runner can finish before start_run returns
    for _ in range(50):
        if state.runs[run["id"]]["status"] != "running":
            break
        time.sleep(0.05)
    done = state.runs[run["id"]]
    assert done["status"] == "done" and done["result"]["report"] == "did fix it"
    assert state.list_runs()[0]["id"] == run["id"]


def test_tasks_are_off_without_a_repo(server):
    with pytest.raises(ValueError, match="repo-path"):
        ui_server.UIState(server).start_run("anything")


@pytest.fixture
def live(server, tmp_path):
    ui_server.Handler.state = ui_server.UIState(server, repo_path=tmp_path,
                                                runner=lambda *a, **k: tm.RunResult(ok=True, report="ok"))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), ui_server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd.server_address[1]
    httpd.shutdown()


def _req(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request(method, path, body=json.dumps(body) if body is not None else None,
                 headers={"Content-Type": "application/json", **(headers or {})})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, data


def test_the_paid_action_needs_the_header_a_stray_tab_cannot_send(live):
    status, _ = _req(live, "POST", "/api/do", {"task": "x"})
    assert status == 403
    status, data = _req(live, "POST", "/api/do", {"task": "x"}, {"X-Praxis": "1"})
    assert status == 202 and json.loads(data)["id"]


def test_page_and_brain_info_are_served(live):
    status, page = _req(live, "GET", "/")
    assert status == 200 and b"<title>praxis</title>" in page
    status, info = _req(live, "GET", "/api/brain")
    assert status == 200 and json.loads(info)["claims"] == 1 and json.loads(info)["tasks_enabled"]


def test_ask_streams_status_answer_done(live):
    status, body = _req(live, "GET", "/api/ask?q=who+approves+schema+migrations&evidence=1")
    text = body.decode("utf-8")
    assert status == 200
    assert text.index("event: status") < text.index("event: answer") < text.index("event: done")
    assert "approval from the DBA" in text
