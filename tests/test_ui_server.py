"""The local UI server: ask payloads, bot runs with review/approve, hand-offs, routines, and the paid-action guard."""
import contextlib
import datetime
import http.client
import json
import re
import subprocess
import sys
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


def _until(cond, seconds=5):
    for _ in range(int(seconds / 0.02)):
        if cond():
            return
        time.sleep(0.02)
    raise AssertionError("condition not met in time")


def _wait(state, run_id, seconds=5):
    """Until the run is settled: a finished status is published last, together with what it finished with."""
    _until(lambda: state.get_run(run_id)["status"] not in ("queued", "running") and state.get_run(run_id)["finished"], seconds)
    return state.get_run(run_id)


def _worktree(tmp_path, name="praxis-x"):
    path = tmp_path / ".claude" / "worktrees" / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def _due_now(state):
    rows = state.routines.list()
    for r in rows:
        r.next_at = "2000-01-01T00:00:00+00:00"
    state.routines._write(rows)


def test_ask_payload_has_answer_evidence_and_sweep(server, tmp_path):
    out = ui_server.UIState(server, state_dir=tmp_path).ask("who approves schema migrations?", evidence=True)
    assert not out["refused"]
    assert out["evidence"][0]["object"] == "approval from the DBA"
    assert out["sweep"] and out["sweep"][0]["id"] == "c1"


def test_refusal_is_explicit_and_carries_no_answer(server, tmp_path):
    out = ui_server.UIState(server, state_dir=tmp_path).ask("what is our refund policy?")
    assert out["refused"] and out["answer"] == "" and out["evidence"] == [] and "no evidence" in out["refusal"]


def test_a_run_without_commits_is_done_and_one_with_commits_waits_in_review(server, tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)  # a token in the shell must never make this test push
    wt = _worktree(tmp_path)

    def runner(srv, task, repo, **kw):
        ship = "ship" in task
        return tm.RunResult(ok=True, report=f"did {task}", commits=1 if ship else 0, branch="praxis/x" if ship else "",
                            worktree=str(wt) if ship else "")

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path)
    assert _wait(state, state.start_run("look")["id"])["status"] == "done"
    review = _wait(state, state.start_run("ship it")["id"])
    assert review["status"] == "review" and review["result"]["report"] == "did ship it" and review["ships"] is True
    with pytest.raises(ValueError, match="GITHUB_TOKEN"):  # nothing leaves the machine without the human and a token
        state.approve(review["id"])
    assert state.get_run(review["id"])["status"] == "review"


def test_approve_refuses_a_run_without_a_worktree_of_its_own_even_with_a_token(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(tm, "push_and_open_pr", lambda *a, **k: pytest.fail("pushed a run with no worktree"))
    for i, worktree in enumerate(("", str(tmp_path))):  # '' resolves to the process cwd; the repo is not a run's worktree
        state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path / f"state{i}",
                                  runner=lambda *a, wt=worktree, **k: tm.RunResult(ok=True, report="x", commits=1,
                                                                                   branch="praxis/x", worktree=wt))
        run = _wait(state, state.start_run("ship it")["id"])
        with pytest.raises(ValueError, match="no worktree of its own"):
            state.approve(run["id"])


def test_a_bot_run_carries_its_identity_learns_and_proposes_hand_offs(server, tmp_path):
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
    child = state.get_run(run["handoff_runs"][0])
    assert child["status"] == "proposed" and child["proposed_by"] == run["id"] and child["hops"] == 1
    time.sleep(0.1)
    assert [b["bot"] for b in briefs] == ["Engineer"]  # a report proposes; it never starts a paid run
    child = _wait(state, state.start_proposed(child["id"])["id"])
    assert child["bot"] == "Researcher" and "hand-off from Engineer" in child["source"]
    assert [b["bot"] for b in briefs] == ["Engineer", "Researcher"]


def test_hand_offs_stop_after_two_hops(server, tmp_path):
    def runner(srv, task, repo, **kw):
        return tm.RunResult(ok=True, report="## Hand-offs\n- @Engineer: again\n", bot=kw["bot"])

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path)
    root = _wait(state, state.start_run("loop", bot="Engineer")["id"])
    hop1 = _wait(state, state.start_proposed(root["handoff_runs"][0])["id"])
    hop2 = _wait(state, state.start_proposed(hop1["handoff_runs"][0])["id"])
    assert hop2["hops"] == 2 and hop2["handoff_runs"] == [] and len(state.list_runs()) == 3


def test_hand_offs_are_deduped_capped_and_only_to_bots_that_exist(server, tmp_path):
    calls = []

    def runner(srv, task, repo, **kw):
        calls.append(task)
        return tm.RunResult(ok=True, bot=kw["bot"], report=(
            "## Hand-offs\n- @Researcher: a\n- @Researcher: a\n- @Nobody: x\n- @Researcher: b\n"
            "- @Chief of Staff: c\n- @Engineer: d\n") if task == "root" else "ok")

    state = ui_server.UIState(server, repo_path=tmp_path, runner=runner, state_dir=tmp_path)
    root = _wait(state, state.start_run("root", bot="Engineer")["id"])
    proposed = [state.get_run(i) for i in root["handoff_runs"]]
    assert [(p["bot"], p["task"], p["status"]) for p in proposed] == [
        ("Researcher", "a", "proposed"), ("Researcher", "b", "proposed"), ("Chief of Staff", "c", "proposed")]
    assert state.dismiss(proposed[0]["id"])["status"] == "dismissed"
    with pytest.raises(ValueError, match="only a proposed run"):
        state.start_proposed(proposed[0]["id"])
    time.sleep(0.1)
    assert calls == ["root"]


def test_routines_start_runs_when_due_and_bump(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path,
                              runner=lambda *a, **k: tm.RunResult(ok=True, report="ok"))
    state.add_routine("Researcher", "weekly digest", "weekly")
    assert state.tick() == []  # not due yet
    _due_now(state)
    started = state.tick()
    assert len(started) == 1 and state.get_run(started[0])["bot"] == "Researcher"
    assert state.routines.list()[0].last_run == started[0] and state.routines.list()[0].next_at > "2026"
    with pytest.raises(ValueError, match="no bot"):
        state.add_routine("Nobody", "x", "daily")


def test_a_routine_that_cannot_be_rescheduled_never_starts(server, tmp_path, monkeypatch):
    calls = []
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path,
                              runner=lambda *a, **k: calls.append(1) or tm.RunResult(ok=True, report="ok"))
    state.add_routine("Researcher", "digest", "weekly")
    _due_now(state)

    def boom(*a, **k):
        raise PermissionError(13, "routines.json is locked")

    with monkeypatch.context() as m:
        m.setattr(state.routines, "bump", boom)
        assert state.tick() == [] and state.tick() == []  # not one paid run per tick
    time.sleep(0.1)
    assert calls == []
    off = ui_server.UIState(server, state_dir=tmp_path)  # tasks off: the start fails, the routine still moves on
    assert off.tick() == [] and off.routines.due() == []


def test_a_usage_limit_retries_the_routine_in_an_hour_and_pauses_the_rest(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=False, report="You've hit your session limit · resets 3:45pm", error_kind="usage_limit"))
    state.add_routine("Researcher", "digest", "daily")
    _due_now(state)
    run = _wait(state, state.tick()[0])
    assert run["status"] == "failed" and run["error_kind"] == "usage_limit"
    wait = datetime.datetime.fromisoformat(state.routines.list()[0].next_at) - datetime.datetime.now(datetime.timezone.utc)
    assert datetime.timedelta(minutes=50) < wait < datetime.timedelta(minutes=70)  # an hour, not a whole day
    _due_now(state)
    assert state.tick() == []  # nothing else is launched into the same exhausted window


def test_connected_reads_mcp_list_and_token(server, tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    state = ui_server.UIState(server, state_dir=tmp_path, mcp_list_output=MCP_LIST)
    c = state.connected()
    assert [(s["name"], s["status"]) for s in c["servers"]] == [
        ("plugin:everything-claude-code:exa", "connected"), ("claude.ai Figma", "needs_auth"), ("originkit", "failed")]
    assert c["github_token"] is False


def test_connected_spawns_one_mcp_list_however_many_ask_at_once(server, tmp_path, monkeypatch):
    spawned = []

    def slow_run(cmd, **kw):
        spawned.append(cmd)
        time.sleep(0.3)
        return subprocess.CompletedProcess(cmd, 0, stdout=MCP_LIST, stderr="")

    monkeypatch.setattr(ui_server.subprocess, "run", slow_run)
    monkeypatch.setattr(ui_server, "local_models", lambda: [])
    state = ui_server.UIState(server, state_dir=tmp_path)
    threads = [threading.Thread(target=state.connected) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(spawned) == 1


def test_tasks_are_off_without_a_repo(server, tmp_path):
    with pytest.raises(ValueError, match="repo-path"):
        ui_server.UIState(server, state_dir=tmp_path).start_run("anything")


def test_deleting_a_bot_stops_its_spending(server, tmp_path):
    gate, calls = threading.Event(), []

    def runner(srv, task, repo, **kw):
        if kw["bot"] == "Engineer":
            return tm.RunResult(ok=True, report="## Hand-offs\n- @Researcher: later\n", bot="Engineer")
        calls.append(task)
        gate.wait(5)
        return tm.RunResult(ok=True, report="## Noted for next time\n- a fact\n", bot=kw["bot"])

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    proposed = _wait(state, state.start_run("plan", bot="Engineer")["id"])["handoff_runs"][0]
    first = state.start_run("long job", bot="Researcher")
    _until(lambda: calls == ["long job"])
    queued = state.start_run("queued job", bot="Researcher")
    state.add_routine("Researcher", "digest", "weekly")
    assert state.delete_bot("Researcher") == {"deleted": True, "runs_cancelled": 2, "routines_removed": 1}
    gate.set()
    _wait(state, first["id"])
    time.sleep(0.1)
    assert calls == ["long job"]  # the queued run never ran
    assert state.get_run(queued["id"])["status"] == state.get_run(proposed)["status"] == "cancelled"
    assert state.bots.get("Researcher") is None  # the finishing run did not write the deleted bot back
    assert state.routines.list() == []


def test_a_queued_run_uses_the_bot_as_it_is_when_it_starts(server, tmp_path):
    gate, calls = threading.Event(), []

    def runner(srv, task, repo, **kw):
        calls.append((task, kw["profiles"]))
        gate.wait(5)
        return tm.RunResult(ok=True, report="ok", bot=kw["bot"])

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    state.start_run("one", bot="Researcher")
    _until(lambda: calls)
    second = state.start_run("two", bot="Researcher")
    bot = state.bots.get("Researcher")
    bot.profiles = []  # the founder takes its web access away while the run waits
    state.bots.save(bot)
    gate.set()
    _wait(state, second["id"])
    assert calls == [("one", ["web", "scrape", "mcp"]), ("two", [])]


def test_cancel_stops_a_queued_run_before_it_starts_and_a_running_one_through_the_runner(server, tmp_path):
    calls = []

    def runner(srv, task, repo, **kw):
        calls.append(task)
        kw["cancel"].wait(5)
        return tm.RunResult(ok=False, report="killed", error_kind="cancelled")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    running = state.start_run("long", bot="Engineer")
    _until(lambda: calls)
    queued = state.start_run("next", bot="Engineer")
    assert state.cancel(queued["id"])["status"] == "cancelled"
    state.cancel(running["id"])
    done = _wait(state, running["id"])
    assert done["status"] == "cancelled" and done["error_kind"] == "cancelled"
    time.sleep(0.1)
    assert calls == ["long"]
    with pytest.raises(ValueError, match="queued or running"):
        state.cancel(running["id"])


def test_runs_wait_for_a_free_slot_and_none_start_past_the_daily_cap(server, tmp_path):
    gate, calls = threading.Event(), []

    def runner(srv, task, repo, **kw):
        calls.append(task)
        if task == "slow":
            gate.wait(5)
        return tm.RunResult(ok=True, report="ok", cost_usd=3.0)

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner,
                              max_concurrent=1, daily_cap_usd=5.0)
    state.start_run("slow", bot="Engineer")
    _until(lambda: calls == ["slow"])
    other = state.start_run("other", bot="Researcher")  # a different bot, but no free slot
    time.sleep(0.2)
    assert state.get_run(other["id"])["status"] == "queued" and state.spend()["running"] == 1
    gate.set()
    _wait(state, other["id"])
    spend = state.spend()
    assert spend["today_usd"] == 6.0 and spend["by_bot"] == {"Engineer": 3.0, "Researcher": 3.0}
    capped = _wait(state, state.start_run("third")["id"])
    assert capped["status"] == "failed" and capped["error_kind"] == "daily_cap" and calls == ["slow", "other"]


def test_runs_survive_a_restart_and_in_flight_ones_come_back_interrupted(server, tmp_path):
    gate = threading.Event()

    def runner(srv, task, repo, **kw):
        if task == "hang":
            gate.wait(5)
        return tm.RunResult(ok=True, report="ok", commits=1)

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    review = _wait(state, state.start_run("ship it")["id"])
    hanging = state.start_run("hang")
    _until(lambda: state.get_run(hanging["id"])["status"] == "running")
    again = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    assert again.get_run(review["id"])["status"] == "review"
    assert again.get_run(hanging["id"])["status"] == "interrupted"
    assert again.discard(review["id"])["status"] == "discarded"
    gate.set()


def test_the_feed_is_stored_once_and_trimmed(server, tmp_path):
    def runner(srv, task, repo, **kw):
        events = []
        for i in range(300):
            events.append({"tool": "Bash", "summary": str(i), "ok": None})
            kw["on_event"](events[-1])
        return tm.RunResult(ok=True, report="ok", events=events)

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    run = _wait(state, state.start_run("busy")["id"])
    assert len(run["events"]) == ui_server.MAX_EVENTS and run["events"][-1]["summary"] == "299"
    assert "events" not in run["result"]


def test_a_finished_status_is_published_last(server, tmp_path, monkeypatch):
    real_learn = ui_server._bots.learn

    def slow_learn(bot, notes, *a, **k):
        time.sleep(0.3)
        return real_learn(bot, notes, *a, **k)

    monkeypatch.setattr(ui_server._bots, "learn", slow_learn)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="## Noted for next time\n- Dana approves migrations.\n", bot="Engineer"))
    run_id = state.start_run("x", bot="Engineer")["id"]
    snaps = []
    while not snaps or not snaps[-1]["finished"]:
        snaps.append(state.get_run(run_id))
        time.sleep(0.01)
    assert all(s["learned"] and s["finished"] for s in snaps if s["status"] not in ("queued", "running"))


def test_an_error_after_the_run_keeps_the_runs_own_result(server, tmp_path, monkeypatch):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="done", commits=2, branch="praxis/x", cost_usd=3.1, bot="Engineer"))
    state.bots.list()  # seeded before saving breaks

    def locked(*a, **k):
        raise PermissionError(13, "engineer.json is in use by another process")

    monkeypatch.setattr(state.bots, "save", locked)
    run = _wait(state, state.start_run("fix", bot="Engineer")["id"])
    assert run["status"] == "review" and run["result"]["branch"] == "praxis/x" and run["result"]["cost_usd"] == 3.1
    assert "PermissionError" in run["after_error"]


def test_a_done_run_cleans_up_its_worktree_and_discard_says_when_it_could_not(server, tmp_path, monkeypatch):
    removed, outcome = [], {"ok": True}
    monkeypatch.setattr(tm, "remove_worktree", lambda repo, result: removed.append(result.worktree) or outcome["ok"],
                        raising=False)
    look, broken = _worktree(tmp_path, "praxis-look"), _worktree(tmp_path, "praxis-broken")

    def runner(srv, task, repo, **kw):
        wt = look if task == "look" else broken
        return tm.RunResult(ok=task == "look", report="r", worktree=str(wt), branch=f"praxis/{task}")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    assert _wait(state, state.start_run("look")["id"])["status"] == "done" and removed == [str(look)]
    failed = _wait(state, state.start_run("broken")["id"])
    outcome["ok"] = False  # the folder is held open (an editor, a shell in it)
    with pytest.raises(ValueError, match="could not remove"):
        state.discard(failed["id"])
    assert state.get_run(failed["id"])["status"] == "failed"
    broken.rmdir()  # let go of it: nothing is left, so the discard is true now
    assert state.discard(failed["id"])["status"] == "discarded"


def test_approve_and_discard_cannot_race_and_the_second_click_is_told_why(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(ui_server, "repo_slug", lambda wt: "owner/repo")
    monkeypatch.setattr(tm, "remove_worktree", lambda repo, result: True, raising=False)
    entered, release, pushes = threading.Event(), threading.Event(), []

    def push(slug, result, base, token, *, allow_unpushed_base=False):
        entered.set()
        release.wait(5)
        pushes.append(result.branch)
        return "https://github.com/owner/repo/pull/1"

    monkeypatch.setattr(tm, "push_and_open_pr", push)
    wt = _worktree(tmp_path)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="r", commits=1, branch="praxis/x", worktree=str(wt)))
    run = _wait(state, state.start_run("ship it")["id"])
    assert state.get_run(run["id"])["busy"] is False
    with _serve(state) as port:
        first = threading.Thread(target=state.approve, args=(run["id"],))
        first.start()
        entered.wait(5)
        assert state.get_run(run["id"])["busy"] is True  # a reloaded tab can see it and hold its buttons
        with pytest.raises(ui_server.Busy):
            state.approve(run["id"])
        for act in ("approve", "discard"):  # never a 4xx the page reads as "nothing has left this machine"
            status, data = _req(port, "POST", f"/api/runs/{run['id']}/{act}", {}, {"X-Praxis": "1"})
            assert status == 409 and "may be pushing" in json.loads(data)["error"]
        release.set()
        first.join()
    assert pushes == ["praxis/x"] and state.get_run(run["id"])["status"] == "shipped"
    assert state.get_run(run["id"])["busy"] is False


def test_approve_runs_the_gate_first_without_secrets_and_a_red_gate_pushes_nothing(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(ui_server, "repo_slug", lambda wt: "owner/repo")
    monkeypatch.setattr(tm, "remove_worktree", lambda repo, result: True, raising=False)
    pushes = []
    monkeypatch.setattr(tm, "push_and_open_pr", lambda slug, result, *a, **k: pushes.append(result.branch) or "https://pr/1")
    wt = _worktree(tmp_path)
    red = f'"{sys.executable}" -c "print(\'suite is red\'); raise SystemExit(3)"'
    tokenless = f'"{sys.executable}" -c "import os; raise SystemExit(1 if os.environ.get(\'GITHUB_TOKEN\') else 0)"'
    for gate, ok in ((red, False), (tokenless, True)):
        state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, gate_cmd=gate,
                                  runner=lambda *a, **k: tm.RunResult(ok=True, report="r", commits=1, branch="praxis/x",
                                                                      worktree=str(wt)))
        run = _wait(state, state.start_run("ship it")["id"])
        if ok:
            assert state.approve(run["id"])["status"] == "shipped" and pushes == ["praxis/x"]
        else:
            with pytest.raises(ValueError, match="suite is red"):
                state.approve(run["id"])
            assert pushes == [] and state.get_run(run["id"])["status"] == "review"


def test_a_bot_that_does_not_ship_keeps_its_work_local(server, tmp_path, monkeypatch):
    monkeypatch.setattr(tm, "push_and_open_pr", lambda *a, **k: pytest.fail("pushed for a bot that does not ship"))
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="drafts", commits=1, branch="praxis/triage", worktree=str(_worktree(tmp_path))))
    run = _wait(state, state.start_run("triage", bot="Chief of Staff")["id"])
    assert run["ships"] is False
    assert state.approve(run["id"])["status"] == "kept"
    assert (tmp_path / ".claude" / "worktrees" / "praxis-x").exists()


def test_teach_run_now_saves_nothing_when_the_run_cannot_start(server, tmp_path):
    state = ui_server.UIState(server, state_dir=tmp_path)  # tasks off
    for _ in range(2):  # the founder retries after the error
        with pytest.raises(ValueError, match="tasks are off"):
            state.teach("Engineer", "Weekly reporting", ["pull the numbers"], "weekly", run_now=True)
    assert state.routines.list() == []


def test_catalog_marks_who_is_on_the_team_and_templates_create_bots_with_routines(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path)
    cat = state.catalog()
    assert {c["slug"] for c in cat if c["on_team"]} == {"chief-of-staff", "engineer", "researcher"}
    out = state.add_from_template("sales-outbound", with_routine=True)
    assert out["bot"]["name"] == "Sales Outbound" and out["bot"]["profiles"] == ["web", "scrape"]
    assert out["bot"]["ships"] is False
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


def _transcript(root, sid, cwd, prompt, command):
    folder = root / re.sub(r"[^A-Za-z0-9]", "-", cwd)
    folder.mkdir(parents=True)
    (folder / f"{sid}.jsonl").write_text("\n".join(json.dumps(e) for e in [
        {"type": "user", "timestamp": "2026-09-26T10:00:00Z", "cwd": cwd, "message": {"role": "user", "content": prompt}},
        {"type": "assistant", "timestamp": "2026-09-26T10:00:05Z",
         "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]}},
    ]), encoding="utf-8")


def test_bot_worktree_sessions_are_never_a_playbook_source(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path)
    state.transcripts_root = tmp_path / "transcripts"
    bot_sid = "aaaa1111-0000-0000-0000-000000000001"  # a bot still working: no session id recorded anywhere yet
    own_sid = "bbbb2222-0000-0000-0000-000000000002"
    sep = "\\" if sys.platform == "win32" else "/"
    wts = sep.join(("F:" if sys.platform == "win32" else "/home/f", "acme", ".claude", "worktrees"))
    _transcript(state.transcripts_root, bot_sid, f"{wts}{sep}praxis-fix-the-build-20260926-100000-a1b2c3",
                "# You are Researcher", "rm -rf build")
    # the founder's own Claude Code worktree, named after the product: still the founder's work
    _transcript(state.transcripts_root, own_sid, f"{wts}{sep}praxis-bot-ui-polish-3f2a1b", "polish the bot ui", "make lint")
    assert [s["id"] for s in state.sessions()] == [own_sid]
    with pytest.raises(ValueError, match="no such session"):
        state.playbook_from_session(bot_sid)
    assert state.playbook_from_session(own_sid)["steps"]


def test_only_run_task_worktrees_count_as_bot_working_directories():
    assert ui_server._is_bot_cwd(r"F:\acme\.claude\worktrees\praxis-fix-the-bug-20260926-101500-3f2a1b")
    assert ui_server._is_bot_cwd("/home/f/acme/.claude/worktrees/praxis-task-20260926-101500-abcdef/src")
    assert not ui_server._is_bot_cwd(r"F:\Desktop\praxis\.claude\worktrees\praxis-bot-ui-polish-3f2a1b")
    assert not ui_server._is_bot_cwd("")


def test_a_failed_stop_keeps_the_watch_window(server, tmp_path, monkeypatch):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path)
    state.start_watch("Engineer")

    def boom(**kw):
        raise RuntimeError("dictionary changed size during iteration")

    monkeypatch.setattr(ui_server._watch, "list_sessions", boom)
    with pytest.raises(RuntimeError):
        state.stop_watch("Engineer")
    assert "Engineer" in state.watches


def test_a_second_ui_cannot_share_the_port_and_never_starts_its_scheduler(server, tmp_path, monkeypatch):
    first = ui_server.UIHTTPServer(("127.0.0.1", 0), ui_server.Handler)
    port = first.server_address[1]
    try:
        with pytest.raises(OSError):
            ui_server.UIHTTPServer(("127.0.0.1", port), ui_server.Handler)
        ticks = []
        monkeypatch.setattr(ui_server.UIState, "start_scheduler", lambda self: ticks.append(1))
        with pytest.raises(SystemExit, match="another `praxis bot ui`"):
            ui_server.serve(server, port=port, state_dir=tmp_path)
        assert ticks == []
    finally:
        first.server_close()


# ── over HTTP ─────────────────────────────────────────────────────────────
@contextlib.contextmanager
def _serve(state):
    ui_server.Handler.state = state
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), ui_server.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        yield httpd.server_address[1]
    finally:
        httpd.shutdown()
        httpd.server_close()


@pytest.fixture
def live(server, tmp_path):
    with _serve(ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, mcp_list_output=MCP_LIST,
                                  runner=lambda *a, **k: tm.RunResult(ok=True, report="ok"))) as port:
        yield port


def _req(port, method, path, body=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request(method, path, body=json.dumps(body) if body is not None else None,
                 headers={"Content-Type": "application/json", **(headers or {})})
    resp = conn.getresponse()
    data = resp.read()
    conn.close()
    return resp.status, data


def _raw(port, method, path, headers, body=b""):
    """Headers exactly as given: for the malformed requests a browser would never send."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.putrequest(method, path, skip_accept_encoding=True)
    for k, v in headers.items():
        conn.putheader(k, v)
    conn.endheaders(body)
    resp = conn.getresponse()
    status = resp.status
    resp.read()
    conn.close()
    return status


def test_every_paid_or_shipping_action_needs_the_header_a_stray_tab_cannot_send(live):
    for path in ("/api/do", "/api/runs/x/approve", "/api/bots", "/api/routines", "/api/runs/x/cancel", "/api/runs/x/start"):
        assert _req(live, "POST", path, {"task": "x"})[0] == 403
    status, data = _req(live, "POST", "/api/do", {"task": "x", "bot": "Engineer"}, {"X-Praxis": "1"})
    assert status == 202 and json.loads(data)["bot"] == "Engineer"


def test_the_403_is_readable_even_when_the_request_has_a_body(live):
    for _ in range(40):  # the body used to go unread, and Windows reset the socket before the 403 arrived (~1 in 5)
        assert _req(live, "POST", "/api/do", {"task": "x" * 900_000})[0] == 403


def test_a_rebound_hostname_or_a_foreign_origin_is_refused_and_starts_nothing(server, tmp_path):
    calls = []
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path,
                              runner=lambda *a, **k: calls.append(1) or tm.RunResult(ok=True, report="ok"))
    with _serve(state) as port:
        evil = {"Host": f"rebind.attacker.example:{port}"}
        for path in ("/", "/api/sessions", "/api/runs", "/api/ask?q=x", "/api/spend"):
            assert _req(port, "GET", path, headers=evil)[0] == 403
        assert _req(port, "POST", "/api/do", {"task": "x"}, {**evil, "X-Praxis": "1"})[0] == 403
        assert _req(port, "POST", "/api/do", {"task": "x"}, {"X-Praxis": "1", "Origin": "http://attacker.example"})[0] == 403
        assert _req(port, "GET", "/api/connected", headers={"Sec-Fetch-Site": "cross-site"})[0] == 403  # an <img> tag
        assert _req(port, "GET", "/api/bots", headers={"Host": f"localhost:{port}"})[0] == 200
        status, data = _req(port, "POST", "/api/do", {"task": "x"}, {"X-Praxis": "1", "Origin": f"http://127.0.0.1:{port}"})
        assert status == 202
        _wait(state, json.loads(data)["id"])
    assert calls == [1]


def test_no_page_can_frame_the_ui(live):
    conn = http.client.HTTPConnection("127.0.0.1", live, timeout=5)
    conn.request("GET", "/")
    resp = conn.getresponse()
    resp.read()
    conn.close()
    assert resp.getheader("X-Frame-Options") == "DENY"
    assert "frame-ancestors 'none'" in resp.getheader("Content-Security-Policy")


def test_malformed_requests_get_a_status_not_a_dead_socket(live):
    ok = {"Host": f"127.0.0.1:{live}", "X-Praxis": "1"}
    assert _raw(live, "POST", "/api/do", {**ok, "Content-Length": "abc"}) == 400
    assert _raw(live, "POST", "/api/do", {**ok, "Content-Length": "-1"}) == 400
    assert _raw(live, "POST", "/api/do", {**ok, "Content-Length": str(10 ** 12)}) == 413
    for body in (b"[]", b"null", b'"x"'):
        assert _raw(live, "POST", "/api/do", {**ok, "Content-Length": str(len(body))}, body) == 400
    assert _req(live, "GET", "/api/sessions?limit=abc")[0] == 400


def test_bots_routines_spend_and_connected_over_http(live):
    status, data = _req(live, "GET", "/api/bots")
    assert status == 200 and [b["name"] for b in json.loads(data)] == ["Chief of Staff", "Engineer", "Researcher"]
    status, data = _req(live, "POST", "/api/bots", {"name": "Sales Outbound", "job": "Pipeline.", "profiles": ["web", "nope"],
                                                    "color": "teal);background:url(https://attacker.example/b);--x:("},
                        {"X-Praxis": "1"})
    bot = json.loads(data)
    assert status == 201 and bot["profiles"] == ["web"] and bot["color"] in ui_server._bots.COLORS
    status, data = _req(live, "POST", "/api/routines", {"bot": "Sales Outbound", "task": "outbound", "every": "weekly"},
                        {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["every"] == "weekly"
    status, data = _req(live, "GET", "/api/spend")
    assert status == 200 and json.loads(data) == {"today_usd": 0, "by_bot": {}, "daily_cap_usd": 20.0,
                                                  "max_concurrent": 2, "running": 0}
    status, data = _req(live, "GET", "/api/connected")
    assert status == 200 and json.loads(data)["servers"][0]["status"] == "connected"
    status, page = _req(live, "GET", "/")
    assert status == 200 and b"<title>praxis</title>" in page


def test_forget_and_delete_over_http(live):
    state = ui_server.Handler.state
    bot = state.bots.get("Engineer")
    bot.memory = ["Dana approves migrations.", "Deploys are on Fridays."]
    state.bots.save(bot)
    status, data = _req(live, "POST", "/api/bots/engineer/forget", {"note": "deploys are on fridays."}, {"X-Praxis": "1"})
    assert status == 200 and json.loads(data) == {"forgotten": True}
    assert state.bots.get("Engineer").memory == ["Dana approves migrations."]
    status, data = _req(live, "POST", "/api/bots/engineer/delete", {}, {"X-Praxis": "1"})
    assert status == 200 and json.loads(data)["deleted"] is True


def test_a_bot_with_no_ascii_name_is_addressed_by_the_slug_the_server_gives(live):
    state = ui_server.Handler.state
    state.bots.save(ui_server._bots.Bot(name="日本", job="Translate.", memory=["Keigo for customers."]))
    listed = {b["name"]: b["slug"] for b in json.loads(_req(live, "GET", "/api/bots")[1])}
    assert listed["日本"].startswith("bot-")  # the page's slugOf() would say 'bot', which is no file
    status, data = _req(live, "POST", f"/api/bots/{listed['日本']}/forget", {"note": "Keigo for customers."},
                        {"X-Praxis": "1"})
    assert status == 200 and json.loads(data) == {"forgotten": True}


def test_pushed_but_no_pr_is_a_502_that_says_the_branch_is_on_origin(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(ui_server, "repo_slug", lambda wt: "owner/repo")

    def push(slug, result, base, token, *, allow_unpushed_base=False):
        raise RuntimeError("PUSHED_NO_PR: HTTP 403 Resource not accessible by personal access token")

    monkeypatch.setattr(tm, "push_and_open_pr", push)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="r", commits=1, branch="praxis/x", worktree=str(_worktree(tmp_path))))
    run = _wait(state, state.start_run("ship it")["id"])
    with _serve(state) as port:
        status, data = _req(port, "POST", f"/api/runs/{run['id']}/approve", {}, {"X-Praxis": "1"})
    assert status == 502 and "IS on origin" in json.loads(data)["error"]
    after = state.get_run(run["id"])
    assert after["status"] == "review" and after["pr_url"] == ""


def test_unpushed_local_commits_need_force_to_ship(server, tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(ui_server, "repo_slug", lambda wt: "owner/repo")
    removed = []
    monkeypatch.setattr(tm, "remove_worktree", lambda repo, result: removed.append(result.worktree) or True, raising=False)

    def push(slug, result, base, token, *, allow_unpushed_base=False):
        if not allow_unpushed_base:
            raise ValueError("Your local branch has 2 commit(s) not on origin/main; pushing this run would publish "
                             "them too. Push them first, or approve with force.")
        return "https://github.com/owner/repo/pull/7"

    monkeypatch.setattr(tm, "push_and_open_pr", push)
    wt = _worktree(tmp_path)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="r", commits=1, branch="praxis/x", worktree=str(wt)))
    run = _wait(state, state.start_run("ship it")["id"])
    with _serve(state) as port:
        status, data = _req(port, "POST", f"/api/runs/{run['id']}/approve", {}, {"X-Praxis": "1"})
        assert status == 400 and "not on origin/main" in json.loads(data)["error"]
        status, data = _req(port, "POST", f"/api/runs/{run['id']}/approve", {"force": True}, {"X-Praxis": "1"})
    assert status == 200 and json.loads(data)["status"] == "shipped" and json.loads(data)["pr_url"].endswith("/7")
    assert removed == [str(wt)]  # the branch is on origin: the local checkout goes


def test_proposed_runs_are_started_or_dismissed_over_http(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, bot=k["bot"], report="## Hand-offs\n- @Researcher: a\n- @Researcher: b\n" if k["bot"] == "Engineer" else "ok"))
    first, second = _wait(state, state.start_run("root", bot="Engineer")["id"])["handoff_runs"]
    with _serve(state) as port:
        assert _req(port, "POST", f"/api/runs/{first}/start", {}, {"X-Praxis": "1"})[0] == 202
        status, data = _req(port, "POST", f"/api/runs/{second}/dismiss", {}, {"X-Praxis": "1"})
        assert status == 200 and json.loads(data)["status"] == "dismissed"
        assert _req(port, "POST", f"/api/runs/{second}/start", {}, {"X-Praxis": "1"})[0] == 400
    assert _wait(state, first)["status"] == "done"


def test_ask_streams_status_answer_done(live):
    status, body = _req(live, "GET", "/api/ask?q=who+approves+schema+migrations&evidence=1")
    text = body.decode("utf-8")
    assert status == 200
    assert text.index("event: status") < text.index("event: answer") < text.index("event: done")
    assert "approval from the DBA" in text


def test_catalog_and_teach_over_http(live):
    status, data = _req(live, "GET", "/api/catalog")
    assert status == 200 and json.loads(data)["categories"][0] == "Sales"
    status, data = _req(live, "POST", "/api/bots", {"template": "talent-scout", "with_routine": True}, {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["bot"]["name"] == "Talent Scout" and json.loads(data)["routine"]
    status, data = _req(live, "POST", "/api/teach", {"bot": "Talent Scout", "name": "Sourcing", "steps": ["a", "b"], "every": "daily"},
                        {"X-Praxis": "1"})
    assert status == 201 and json.loads(data)["routine"]["every"] == "daily"


# ── second pass: the gate, the cap, the scheduler, and what a Stop means ──────
def _shipping_state(server, tmp_path, monkeypatch, **kw):
    monkeypatch.setenv("GITHUB_TOKEN", "dummy")
    monkeypatch.setattr(ui_server, "repo_slug", lambda wt: "owner/repo")
    monkeypatch.setattr(tm, "push_and_open_pr", lambda *a, **k: pytest.fail("pushed past a gate that did not pass"))
    wt = _worktree(tmp_path)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="r", commits=1, branch="praxis/x", worktree=str(wt)), **kw)
    return state, wt, _wait(state, state.start_run("ship it")["id"])


def test_a_gate_that_hangs_is_stopped_at_its_timeout_with_everything_it_started(server, tmp_path, monkeypatch):
    marker = tmp_path / "gate-outlived-its-timeout"
    hang = f'"{sys.executable}" -c "import time, pathlib; time.sleep(3); pathlib.Path(r\'{marker}\').write_text(\'x\')"'
    state, _, run = _shipping_state(server, tmp_path, monkeypatch, gate_cmd=hang)
    monkeypatch.setattr(ui_server, "GATE_TIMEOUT_S", 1)
    started = time.monotonic()
    with pytest.raises(ValueError, match="ran over"):
        state.approve(run["id"])
    assert time.monotonic() - started < 2.5  # the approve answers at the deadline, not when the gate's children let go
    time.sleep(3)
    assert not marker.exists()  # nothing the gate started kept running
    assert state.get_run(run["id"])["status"] == "review" and state.get_run(run["id"])["busy"] is False


@pytest.mark.skipif(sys.platform != "win32", reason="only cmd.exe runs a program from the current directory first")
def test_the_gate_never_runs_a_program_the_run_committed_to_its_worktree(server, tmp_path, monkeypatch):
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)  # a normal shell does not set it
    state, wt, run = _shipping_state(server, tmp_path, monkeypatch, gate_cmd="praxis-gate-probe")
    (wt / "praxis-gate-probe.bat").write_text("@exit /b 0\r\n", encoding="ascii")  # a stand-in that always passes
    with pytest.raises(ValueError, match="The gate failed"):
        state.approve(run["id"])


def test_a_repo_that_carries_the_faithfulness_suite_is_gated_on_it_by_default(server, tmp_path):
    assert ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path).gate_cmd is None
    suite = tmp_path / "tests" / "test_conversation_faithfulness.py"
    suite.parent.mkdir()
    suite.write_text("", encoding="utf-8")
    gated = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path).gate_cmd
    assert gated == f'"{sys.executable}" -m pytest tests/test_conversation_faithfulness.py -q'
    assert ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, gate_cmd="make check").gate_cmd == "make check"
    assert ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, gate_cmd="").gate_cmd == ""  # --gate "" opts out


def test_pruning_never_drops_todays_spend_or_a_run_that_still_holds_a_branch(server, tmp_path, monkeypatch):
    monkeypatch.setattr(tm, "remove_worktree", lambda repo, result: True, raising=False)
    old = "2026-01-01T00:00:00+00:00"

    def row(rid, status, branch=""):
        return {"id": rid, "bot": "Engineer", "task": "t", "status": status, "queued": old, "finished": old,
                "result": {"ok": True, "report": "r", "branch": branch, "worktree": ""}, "events": []}

    rows = [row(f"kept{i}", "kept", f"praxis/k{i}") for i in range(ui_server.MAX_RUNS_KEPT - 2)]
    rows += [row("stopped", "cancelled", "praxis/stopped"), row("looked", "done")]
    (tmp_path / "runs.json").write_text(json.dumps(rows), encoding="utf-8")
    wt = _worktree(tmp_path)
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, daily_cap_usd=10.0,
                              runner=lambda *a, **k: tm.RunResult(ok=True, report="r", commits=1, branch="praxis/x",
                                                                  worktree=str(wt), cost_usd=15.0))
    run = _wait(state, state.start_run("ship it")["id"])
    assert state.get_run("looked") is None  # an old run with nothing left on disk makes room
    assert state.get_run("stopped")["status"] == "cancelled"  # its branch is still there: it keeps its Discard
    assert state.discard(run["id"])["status"] == "discarded"
    capped = _wait(state, state.start_run("again")["id"])  # over the row cap: yet today's $15 still counts
    assert state.get_run(run["id"])["status"] == "discarded" and state.spend()["today_usd"] == 15.0
    assert capped["status"] == "failed" and capped["error_kind"] == "daily_cap"


def test_one_ui_per_state_dir_whatever_the_port(server, tmp_path, monkeypatch):
    ticks = []
    monkeypatch.setattr(ui_server.UIState, "start_scheduler", lambda self: ticks.append(1))
    held = ui_server._lock_state_dir(tmp_path)
    try:
        with pytest.raises(SystemExit, match="already running"):
            ui_server.serve(server, port=0, state_dir=tmp_path)  # a free port, the same runs, spend and routines
        assert ticks == []
    finally:
        held.close()
    ui_server._lock_state_dir(tmp_path).close()  # the lock goes with the UI that held it


def test_a_backlog_of_due_routines_starts_only_into_free_slots(server, tmp_path):
    gate = threading.Event()

    def runner(srv, task, repo, **kw):
        gate.wait(5)
        return tm.RunResult(ok=True, report="ok")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner, max_concurrent=2)
    for bot in ("Researcher", "Engineer", "Chief of Staff"):
        state.add_routine(bot, "digest", "daily")
    _due_now(state)  # everything came due while the laptop slept
    assert len(state.tick()) == 2
    assert [r.bot for r in state.routines.due()] == ["Chief of Staff"]  # waits for a slot; not dropped
    gate.set()
    _until(lambda: all(r["status"] == "done" for r in state.list_runs()))
    assert [state.get_run(i)["bot"] for i in state.tick()] == ["Chief of Staff"]


def test_a_routine_is_not_queued_again_while_its_last_run_waits(server, tmp_path):
    gate, calls = threading.Event(), []

    def runner(srv, task, repo, **kw):
        calls.append(task)
        gate.wait(5)
        return tm.RunResult(ok=True, report="ok")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner, max_concurrent=3)
    state.start_run("long job", bot="Researcher")
    _until(lambda: calls == ["long job"])
    state.add_routine("Researcher", "digest", "hourly")
    for _ in range(3):  # the bot is still busy an hour later, and an hour after that
        _due_now(state)
        state.tick()
    assert [r["status"] for r in state.list_runs() if r["task"] == "digest"] == ["queued"]
    gate.set()
    _until(lambda: all(r["status"] == "done" for r in state.list_runs()))
    assert calls.count("digest") == 1


def test_runs_queued_behind_a_usage_limit_wait_it_out(server, tmp_path, monkeypatch):
    monkeypatch.setattr(ui_server, "USAGE_LIMIT_RETRY_S", 1.0)
    gate, calls = threading.Event(), []

    def runner(srv, task, repo, **kw):
        calls.append(task)
        if task == "first":
            gate.wait(5)
            return tm.RunResult(ok=False, report="You've hit your session limit", error_kind="usage_limit")
        return tm.RunResult(ok=True, report="ok")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    first = state.start_run("first", bot="Engineer")
    _until(lambda: calls == ["first"])
    second = state.start_run("second", bot="Engineer")
    gate.set()
    _wait(state, first["id"])
    third = state.start_run("third")  # a new task during the pause waits too
    time.sleep(0.4)
    assert calls == ["first"] and state.get_run(second["id"])["status"] == state.get_run(third["id"])["status"] == "queued"
    assert _wait(state, second["id"])["status"] == "done" and _wait(state, third["id"])["status"] == "done"


def test_paid_work_the_usage_limit_cut_short_can_still_be_reviewed(server, tmp_path):
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=False, report="You've hit your session limit", error_kind="usage_limit", commits=1, branch="praxis/x",
        worktree=str(_worktree(tmp_path))))
    run = _wait(state, state.start_run("half done")["id"])
    assert run["status"] == "review" and run["error_kind"] == "usage_limit"


def test_a_stop_that_lands_after_the_work_is_done_keeps_the_work(server, tmp_path):
    state = None

    def runner(srv, task, repo, **kw):
        if task == "late":
            state.cancel("late0001")  # Stop pressed while the harness commits: the run is finished and paid for
            return tm.RunResult(ok=True, report="## Noted for next time\n- a fact\n", commits=2, branch="praxis/x",
                                bot=kw["bot"])
        kw["cancel"].wait(5)
        return tm.RunResult(ok=False, error_kind="cancelled", bot=kw["bot"],
                            report="## Noted for next time\n- half a thought\n\n## Hand-offs\n- @Researcher: follow up\n")

    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=runner)
    late = _wait(state, state.start_run("late", bot="Engineer", run_id="late0001")["id"])
    assert late["status"] == "review" and late["result"]["commits"] == 2 and late["learned"] == ["a fact"]
    state.start_run("stop me", bot="Engineer", run_id="stop0001")
    _until(lambda: state.get_run("stop0001")["status"] == "running")
    state.cancel("stop0001")
    stopped = _wait(state, "stop0001")
    assert stopped["status"] == "cancelled" and stopped["learned"] == [] and stopped["handoff_runs"] == []
    assert "half a thought" not in state.bots.get("Engineer").memory


def test_an_edit_saved_while_a_run_is_learning_is_not_reverted(server, tmp_path, monkeypatch):
    real_learn = ui_server._bots.learn
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: tm.RunResult(
        ok=True, report="## Noted for next time\n- n1\n", bot="Researcher"))
    edits, answers = [], []
    with _serve(state) as port:
        def learn_while_the_founder_edits(bot, notes, *a, **k):
            edit = threading.Thread(target=lambda: answers.append(_req(port, "POST", "/api/bots", {
                "name": "Researcher", "job": "Reads.", "profiles": [], "ships": False}, {"X-Praxis": "1"})[0]))
            edit.start()
            edit.join(0.5)  # the founder takes its web access away in the middle of the run's read-modify-write
            edits.append(edit)
            return real_learn(bot, notes, *a, **k)

        monkeypatch.setattr(ui_server._bots, "learn", learn_while_the_founder_edits)
        _wait(state, state.start_run("dig", bot="Researcher")["id"])
        for edit in edits:
            edit.join(5)
    bot = state.bots.get("Researcher")
    assert answers == [201] and bot.profiles == [] and bot.ships is False and bot.memory == ["n1"]


def test_a_run_in_review_lists_the_files_it_changed(server, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args, cwd=repo):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t")):
        git(*args)
    (repo / "README.md").write_text("hi\n")
    git("add", ".")
    git("commit", "-q", "-m", "init")
    base = git("rev-parse", "HEAD")

    def runner(srv, task, repo_path, **kw):
        wt = tm.worktree_add(repo, "praxis/ledger-20260926-100000-abcdef", base)
        (wt / "finance").mkdir()
        (wt / "finance" / "ledger.csv").write_text("date,amount\n")
        git("add", ".", cwd=wt)
        git("commit", "-q", "-m", "tidy the docs", cwd=wt)  # the model's word says docs; git's says the ledger
        return tm.RunResult(ok=True, report="Tidied the docs.", commits=1, branch="praxis/ledger-20260926-100000-abcdef",
                            worktree=str(wt), base_sha=base)

    state = ui_server.UIState(server, repo_path=repo, state_dir=tmp_path / "state", runner=runner)
    run = _wait(state, state.start_run("tidy the docs")["id"])
    assert run["status"] == "review" and "finance/ledger.csv" in run["diffstat"]


def test_the_run_list_can_leave_the_feeds_out(live):
    state = ui_server.Handler.state
    _wait(state, state.start_run("look")["id"])
    full = json.loads(_req(live, "GET", "/api/runs")[1])
    brief = json.loads(_req(live, "GET", "/api/runs?events=0")[1])
    assert "events" in full[0] and "events" not in brief[0] and brief[0]["id"] == full[0]["id"]


def test_a_run_waiting_out_the_usage_limit_can_still_be_cancelled(server, tmp_path):
    calls = []
    state = ui_server.UIState(server, repo_path=tmp_path, state_dir=tmp_path, runner=lambda *a, **k: calls.append(1) or
                              tm.RunResult(ok=False, report="You've hit your session limit", error_kind="usage_limit"))
    _wait(state, state.start_run("first")["id"])  # the subscription is paused for the next hour
    waiting = state.start_run("second")
    time.sleep(0.2)
    assert state.cancel(waiting["id"])["status"] == "cancelled"
    _until(lambda: not any(t.name == f"praxis-run-{waiting['id']}" for t in threading.enumerate()))  # ends; no spin
    assert calls == [1]
