"""Teach by watching: transcripts become playbooks — prompts and working calls in, looking-around out."""
import datetime
import json

import pytest

from praxis.brain import teammate as tm
from praxis.brain import ui_server, watch
from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer

T0 = datetime.datetime(2026, 9, 26, 10, 0, tzinfo=datetime.timezone.utc)


def _line(kind, content, minutes, **extra):
    return json.dumps({"type": kind, "timestamp": (T0 + datetime.timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z"),
                       "cwd": "F:\\\\Desktop\\\\acme", "message": {"role": kind, "content": content}, **extra})


def _write_session(root, project, sid, lines):
    d = root / project
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{sid}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return d / f"{sid}.jsonl"


FOUNDER = [
    _line("user", "Do the weekly report. Pull numbers, write the note.", 0),
    _line("assistant", [{"type": "tool_use", "name": "Read", "input": {"file_path": "data/metrics.csv"}},
                        {"type": "tool_use", "name": "Bash", "input": {"command": "ls data", "description": "List data"}}], 1),
    _line("user", [{"type": "tool_result", "content": "ok"}], 1),
    _line("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "python scripts/totals.py --week", "description": "Compute weekly totals"}}], 2),
    _line("assistant", [{"type": "tool_use", "name": "Write", "input": {"file_path": "reports/weekly.md", "content": "..."}}], 3),
    _line("assistant", [{"type": "tool_use", "name": "Write", "input": {"file_path": "reports/weekly.md", "content": "..."}}], 3),
    _line("assistant", [{"type": "tool_use", "name": "WebFetch", "input": {"url": "https://example.com/rates"}}], 4),
    _line("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "git status"}}], 4),
    _line("user", "<command-name>/clear</command-name>", 5),
    _line("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "git commit -am 'weekly report'"}}], 6),
    _line("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "rm -rf everything"}}], 7, isSidechain=True),
]


def test_prompts_and_working_calls_become_steps_and_noise_does_not(tmp_path):
    path = _write_session(tmp_path, "F--Desktop-acme", "aaaa1111-0000-0000-0000-000000000001", FOUNDER)
    session = watch.parse_session(path)
    assert session["cwd"].endswith("acme") and session["prompts"] == ["Do the weekly report. Pull numbers, write the note."]
    name, steps = watch.distill([session])
    assert name == "Do the weekly report."
    assert steps == [
        "Goal: Do the weekly report. Pull numbers, write the note.",
        "Run `python scripts/totals.py --week` — Compute weekly totals",
        "Write `reports/weekly.md`",
        "Look up https://example.com/rates",
        "Run `git commit -am 'weekly report'`",
    ]  # Read/ls/git status dropped, duplicate Write collapsed, slash-command noise dropped, sidechain never read


def test_a_watch_window_keeps_only_what_happened_inside_it(tmp_path):
    path = _write_session(tmp_path, "F--Desktop-acme", "aaaa1111-0000-0000-0000-000000000002", FOUNDER)
    session = watch.parse_session(path, since=T0 + datetime.timedelta(minutes=3, seconds=30))
    assert [s["text"] for s in session["steps"]] == ["Look up https://example.com/rates", "Run `git commit -am 'weekly report'`"]


def test_listing_excludes_bot_runs_and_the_cap_is_said(tmp_path):
    _write_session(tmp_path, "F--Desktop-acme", "aaaa1111-0000-0000-0000-000000000003", FOUNDER)
    _write_session(tmp_path, "F--Desktop-acme", "bbbb2222-0000-0000-0000-000000000004", FOUNDER)
    listed = watch.list_sessions(root=tmp_path, exclude_ids={"bbbb2222-0000-0000-0000-000000000004"})
    assert [s["id"] for s in listed] == ["aaaa1111-0000-0000-0000-000000000003"]
    assert listed[0]["project"] == "acme" and listed[0]["actions"] == 4 and listed[0]["first_prompt"].startswith("Do the weekly")
    many = {"id": "x", "cwd": "", "prompts": [], "steps": [{"kind": "action", "text": f"Run `step {i}`"} for i in range(50)]}
    _, steps = watch.distill([many], max_steps=40)
    assert len(steps) == 41 and steps[-1].startswith("(… 10 more actions")


@pytest.fixture
def state(tmp_path):
    brain_dir = tmp_path / "brain"
    write_artifact(brain_dir, workspace_id="ws", workspace_name="WS", repositories=[], entities=[], claims=[], relationships=[], skills={}, decisions={})
    st = ui_server.UIState(BrainMCPServer(load_artifact(brain_dir)), repo_path=tmp_path, state_dir=tmp_path / "state",
                           runner=lambda *a, **k: tm.RunResult(ok=True, report="ok", session_id="bbbb2222-0000-0000-0000-000000000009"))
    st.transcripts_root = tmp_path / "transcripts"
    return st


def test_watch_start_stop_hands_back_an_editable_playbook_from_the_window(state, tmp_path):
    root = state.transcripts_root
    _write_session(root, "F--Desktop-acme", "cccc3333-0000-0000-0000-000000000005", FOUNDER)  # old: before the watch
    started = state.start_watch("Engineer")
    assert started["bot"] == "Engineer" and state.watches["Engineer"]
    since = datetime.datetime.fromisoformat(started["started"])
    fresh = [
        json.dumps({"type": "user", "timestamp": (since + datetime.timedelta(seconds=5)).isoformat(), "cwd": "F:\\\\Desktop\\\\acme",
                    "message": {"role": "user", "content": "Ship the changelog"}}),
        json.dumps({"type": "assistant", "timestamp": (since + datetime.timedelta(seconds=9)).isoformat(),
                    "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Bash", "input": {"command": "npm run changelog"}}]}}),
    ]
    _write_session(root, "F--Desktop-acme", "dddd4444-0000-0000-0000-000000000006", fresh)
    out = state.stop_watch("Engineer")
    assert "Engineer" not in state.watches
    assert out["name"] == "Ship the changelog" and out["steps"] == ["Goal: Ship the changelog", "Run `npm run changelog`"]
    assert [s["id"] for s in out["sessions"]] == ["dddd4444-0000-0000-0000-000000000006"]
    with pytest.raises(ValueError, match="not watching"):
        state.stop_watch("Engineer")


def test_playbook_from_a_past_session_but_never_from_a_bot_run(state):
    root = state.transcripts_root
    _write_session(root, "F--Desktop-acme", "eeee5555-0000-0000-0000-000000000007", FOUNDER)
    out = state.playbook_from_session("eeee5555-0000-0000-0000-000000000007")
    assert out["steps"][0].startswith("Goal:") and out["sessions"][0]["actions"] == 4
    run = state.start_run("x", bot="Engineer")
    for _ in range(50):
        if state.runs[run["id"]]["status"] != "running":
            break
        import time; time.sleep(0.05)
    _write_session(root, "F--Desktop-acme", "bbbb2222-0000-0000-0000-000000000009", FOUNDER)
    with pytest.raises(ValueError, match="no such session"):
        state.playbook_from_session("bbbb2222-0000-0000-0000-000000000009")
    assert "bbbb2222-0000-0000-0000-000000000009" not in {s["id"] for s in state.sessions()}
