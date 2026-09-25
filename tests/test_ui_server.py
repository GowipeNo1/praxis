"""The local UI server: ask payloads, bot runs with review/approve, hand-offs, routines, and the paid-action guard."""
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

MCP_LIST = """plugin:everything-claude-code:exa: https://mcp.exa.ai/mcp (HTTP) - ✔ Connected
claude.ai Figma: https://mcp.figma.com/mcp - ! Needs authentication
originkit: https://mcp.originkit.dev/mcp (HTTP) - ✘ Failed to connect — 401
"""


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


def _wait(state, run_id, seconds=5):
    for _ in range(int(seconds / 0.05)):
        if state.runs[run_id]["status"] not in ("queued", "running"):
            return state.runs[run_id]
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_ask_payload_has_answer_evidence_and_sweep(server, tmp_path):
    out = ui_server.UIState(server, state_dir=tmp_path).ask("who approves schema migrations?", evidence=True)
    assert not out["refused"]
    assert out["evidence"][0]["object"] == "approval from the DBA"
    assert out["sweep"] and out["sweep"][0]["id"] == "c1"


def test_refusal_is_explicit_and_carries_no_answer(server, tmp_path):
    out = ui_server.UIState(server, state_dir=tmp_path).ask("what is our refund policy?")
    assert out["refused"] and out["answer"] == "" and out["evidence"] == [] and "no evidence" in out["refusal"]


def test_a_run_without_commits_is_done_and_one_with_commits_waits_in_review(server, tmp_path):
    def runner(srv, task, repo, **kw):
        return tm.RunResult(ok=True, report=f"did {task}", commits=1 if "ship" in task else 0, branch="praxis/x")

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path)
    assert _wait(state, state.start_run("look")["id"])["status"] == "done"
    review = _wait(state, state.start_run("ship it")["id"])
    assert review["status"] == "review" and review["result"]["report"] == "did ship it"
    with pytest.raises(ValueError, match="GITHUB_TOKEN"):  # nothing leaves the machine without the human and a token
        state.approve(review["id"])
    assert state.runs[review["id"]]["status"] == "review"


def test_a_bot_run_carries_its_identity_learns_and_hands_off(server, tmp_path):
    briefs = []

    def runner(srv, task, repo, **kw):
        briefs.append(kw)
        report = ("done\n\n## Noted for next time\n- Dana approves migrations.\n\n"
                  "## Hand-offs\n- @Researcher: compare Hex and Sumble\n") if kw["bot"] == "Engineer" else "ok"
        return tm.RunResult(ok=True, report=report, bot=kw["bot"])

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path,
                              run_kwargs={"profiles": ["web"]})
    run = _wait(state, state.start_run("migrate", bot="Engineer")["id"])
    assert run["learned"] == ["Dana approves migrations."]
    assert state.bots.get("Engineer").memory == ["Dana approves migrations."]
    assert briefs[0]["profiles"] == ["web", "ecc"] and briefs[0]["brief_prefix"].startswith("# You are Engineer")
    assert "@Researcher" in briefs[0]["extra_rules"]
    assert run["handoffs"] == [{"bot": "Researcher", "task": "compare Hex and Sumble"}] and len(run["handoff_runs"]) == 1
    child = _wait(state, run["handoff_runs"][0])
    assert child["bot"] == "Researcher" and child["hops"] == 1 and "hand-off from Engineer" in child["source"]


def test_hand_offs_stop_after_two_hops(server, tmp_path):
    def runner(srv, task, repo, **kw):
        return tm.RunResult(ok=True, report="## Hand-offs\n- @Engineer: again\n", bot=kw["bot"])

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path)
    first = _wait(state, state.start_run("loop", bot="Engineer")["id"])
    time.sleep(0.5)
    assert max(r["hops"] for r in state.list_runs()) == 2 and len(state.list_runs()) == 3


def test_routines_start_runs_when_due_and_bump(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path,
                              runner=lambda *a, **k: tm.RunResult(ok=True, report="ok"))
    routine = state.add_routine("Researcher", "weekly digest", "weekly")
    assert state.tick() == []  # not due yet
    r = state.routines.list()[0]
    r.next_at = "2000-01-01T00:00:00+00:00"
    state.routines._write([r])
    started = state.tick()
    assert len(started) == 1 and state.runs[started[0]]["bot"] == "Researcher"
    assert state.routines.list()[0].last_run == started[0] and state.routines.list()[0].next_at > "2026"
    with pytest.raises(ValueError, match="no bot"):
        state.add_routine("Nobody", "x", "daily")


def test_connected_reads_mcp_list_and_token(server, tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    state = ui_server.UIState(server, state_dir=tmp_path, mcp_list_output=MCP_LIST)
    c = state.connected()
    assert [(s["name"], s["status"]) for s in c["servers"]] == [
        ("plugin:everything-claude-code:exa", "connected"), ("claude.ai Figma", "needs_auth"), ("originkit", "failed")]
    assert c["github_token"] is False


def test_tasks_are_off_without_a_repo(server, tmp_path):
    with pytest.raises(ValueError, match="repo-path"):
        ui_server.UIState(server, state_dir=tmp_path).start_run("anything")


@pytest.fixture
def live(server, tmp_path):
    ui_server.Handler.state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, mcp_list_output=MCP_LIST,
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


def test_every_paid_or_shipping_action_needs_the_header_a_stray_tab_cannot_send(live):
    for path in ("/api/do", "/api/runs/x/approve", "/api/bots", "/api/routines"):
        assert _req(live, "POST", path, {"task": "x"})[0] == 403
    status, data = _req(live, "POST", "/api/do", {"task": "x", "bot": "Engineer"}, {"X-Praxis": "1"})
    assert status == 202 and json.loads(data)["bot"] == "Engineer"


def test_bots_routines_and_connected_over_http(live):
    status, data = _req(live, "GET", "/api/bots")
    assert status == 200 and [b["name"] for b in json.loads(data)] == ["Chief of Staff", "Engineer", "Researcher"]
    status, data = _req(live, "POST", "/api/bots", {"name": "Sales Outbound", "job": "Pipeline.", "profiles": ["web", "nope"]},
                        {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["profiles"] == ["web"]
    status, data = _req(live, "POST", "/api/routines", {"bot": "Sales Outbound", "task": "outbound", "every": "weekly"},
                        {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["every"] == "weekly"
    status, data = _req(live, "GET", "/api/connected")
    assert status == 200 and json.loads(data)["servers"][0]["status"] == "connected"
    status, page = _req(live, "GET", "/")
    assert status == 200 and b"<title>praxis</title>" in page


def test_ask_streams_status_answer_done(live):
    status, body = _req(live, "GET", "/api/ask?q=who+approves+schema+migrations&evidence=1")
    text = body.decode("utf-8")
    assert status == 200
    assert text.index("event: status") < text.index("event: answer") < text.index("event: done")
    assert "approval from the DBA" in text


def test_catalog_marks_who_is_on_the_team_and_templates_create_bots_with_routines(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path)
    cat = state.catalog()
    assert {c["slug"] for c in cat if c["on_team"]} == {"chief-of-staff", "engineer", "researcher"}
    out = state.add_from_template("sales-outbound", with_routine=True)
    assert out["bot"]["name"] == "Sales Outbound" and out["bot"]["profiles"] == ["web", "scrape"]
    assert out["routine"]["every"] == "weekly" and "prospects" in out["routine"]["task"]
    again = state.add_from_template("sales-outbound", with_routine=True)
    assert again["routine"] is None  # idempotent: one bot, one routine
    with pytest.raises(ValueError, match="no template"):
        state.add_from_template("unicorn")


def test_teaching_a_playbook_makes_a_routine_and_can_run_it_now(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path,
                              runner=lambda *a, **k: tm.RunResult(ok=True, report="ok"))
    out = state.teach("Engineer", "Weekly reporting", ["pull the numbers", "write the note"], "weekly", run_now=True)
    assert out["routine"]["bot"] == "Engineer" and "1. pull the numbers" in out["routine"]["task"]
    assert out["run"]["source"].startswith("playbook Weekly reporting")
    with pytest.raises(ValueError, match="at least one step"):
        state.teach("Engineer", "x", ["", " "], "daily")


def test_catalog_and_teach_over_http(live):
    status, data = _req(live, "GET", "/api/catalog")
    assert status == 200 and json.loads(data)["categories"][0] == "Sales"
    status, data = _req(live, "POST", "/api/bots", {"template": "talent-scout", "with_routine": True}, {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["bot"]["name"] == "Talent Scout" and json.loads(data)["routine"]
    status, data = _req(live, "POST", "/api/teach", {"bot": "Talent Scout", "name": "Sourcing", "steps": ["a", "b"], "every": "daily"},
                        {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["routine"]["every"] == "daily"
