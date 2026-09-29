"""Teach by watching: transcripts become playbooks — prompts and working calls in, looking-around out."""
import datetime
import json
import os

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
    old = _write_session(root, "F--Desktop-acme", "cccc3333-0000-0000-0000-000000000005", FOUNDER)  # old: before the watch
    os.utime(old, (old.stat().st_mtime - 60, old.stat().st_mtime - 60))  # last touched a minute before Watch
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
    for _ in range(200):  # until it settled: a queued run has not recorded its session id yet
        if state.get_run(run["id"])["finished"]:  # under the lock: finished and status land together
            break
        import time; time.sleep(0.05)
    assert state.get_run(run["id"])["status"] == "done"
    _write_session(root, "F--Desktop-acme", "bbbb2222-0000-0000-0000-000000000009", FOUNDER)
    with pytest.raises(ValueError, match="no such session"):
        state.playbook_from_session("bbbb2222-0000-0000-0000-000000000009")
    assert "bbbb2222-0000-0000-0000-000000000009" not in {s["id"] for s in state.sessions()}


# ── review fixes (findings 26, 27, 60, 76, 78, 86) ────────────────────────────
@pytest.mark.parametrize("tool,cmd", [
    ("Bash", "cd /f/work/acme && python scripts/totals.py --week"),
    ("Bash", "env PYTHONPATH=src python -m acme.report"),
    ("Bash", "echo 'total: 42' > reports/weekly.md"),
    ("Bash", "git status && git commit -am 'weekly report'"),
    ("PowerShell", "npm run release"),
    ("PowerShell", "Get-Content a.txt | Set-Content b.txt"),
])
def test_real_work_behind_a_looking_around_word_is_kept(tool, cmd):
    assert watch.step_for(tool, {"command": cmd}) == f"Run `{cmd}`"


@pytest.mark.parametrize("tool,cmd", [
    ("Bash", "ls data"), ("Bash", "cd repo && ls -la | head"), ("Bash", "git status; git log -3"),
    ("Bash", "ls data 2>/dev/null"), ("Bash", "grep '>' notes.md"), ("Bash", "env"),
    ("PowerShell", "Get-ChildItem -Recurse | Select-String foo"), ("PowerShell", "Set-Location src"),
])
def test_looking_around_is_still_noise(tool, cmd):
    assert watch.step_for(tool, {"command": cmd}) is None


def test_a_watch_inside_a_long_session_reads_the_end_and_a_cut_is_said(tmp_path, monkeypatch):
    monkeypatch.setattr(watch, "MAX_LINES", 50)
    filler = [_line("user", f"old prompt {i}", 0) for i in range(80)]
    window = [_line("user", "Ship the changelog", 30),
              _line("assistant", [{"type": "tool_use", "name": "Bash", "input": {"command": "npm run changelog"}}], 31)]
    path = _write_session(tmp_path, "F--Desktop-acme", "ffff6666-0000-0000-0000-000000000010", filler + window)
    s = watch.parse_session(path, since=T0 + datetime.timedelta(minutes=29))
    assert [st["text"] for st in s["steps"]] == ["Ship the changelog", "Run `npm run changelog`"]
    assert s["truncated"] is False and s["lines"] == 82  # the cut lines were all before the window
    whole = watch.parse_session(path)
    assert whole["truncated"] is True and whole["prompts"][-1] == "Ship the changelog"
    assert watch.list_sessions(root=tmp_path)[0]["truncated"] is True


def test_harness_entries_are_not_the_founders_goals(tmp_path):
    lines = [
        _line("user", "<command-message>sprint is running…</command-message>\n<command-name>/sprint</command-name>", 0),
        _line("user", "Base directory for this skill: C:\\skills\\sprint\n\n# Sprint", 0),
        _line("user", "This session is being continued from a previous conversation.", 0,
              isCompactSummary=True, isVisibleInTranscriptOnly=True),
        _line("user", "[Request interrupted by user for tool use]", 1),
        _line("user", "<bash-stdout>ok</bash-stdout>", 1),
        _line("user", "<bash-input>npm run release</bash-input>", 1),
        _line("user", "Ship the release notes", 2),
    ]
    s = watch.parse_session(_write_session(tmp_path, "F--Desktop-acme", "abcd7777-0000-0000-0000-000000000011", lines))
    assert s["prompts"] == ["Ship the release notes"]
    assert [st["text"] for st in s["steps"]] == ["Run `npm run release`", "Ship the release notes"]
    assert watch.distill([s])[0] == "Ship the release notes"


def test_a_session_whose_mtime_lags_the_watch_start_is_still_found(tmp_path):
    lagging = _write_session(tmp_path, "F--Desktop-acme", "abcd8888-0000-0000-0000-000000000012", FOUNDER)
    old = _write_session(tmp_path, "F--Desktop-acme", "abcd9999-0000-0000-0000-000000000013", FOUNDER)
    since = datetime.datetime.now(datetime.timezone.utc)
    os.utime(lagging, (since.timestamp() - 0.5, since.timestamp() - 0.5))  # NTFS mtime can trail now() by ~1 ms
    os.utime(old, (since.timestamp() - 3600, since.timestamp() - 3600))
    assert [s["id"] for s in watch.list_sessions(root=tmp_path, modified_since=since)] == [lagging.stem]


def test_secrets_never_ride_into_a_playbook(tmp_path):
    gh = "ghp_" + "A1b2" * 9
    step = watch.step_for("Bash", {"command": f"export GITHUB_TOKEN={gh} && praxis bot ui"})
    assert gh not in step and step.startswith("Run `export GITHUB_TOKEN=")
    step = watch.step_for("Bash", {"command": 'curl -H "Authorization: Bearer sk-ant-api03-XYZXYZXYZXYZXYZXYZ" https://api.example.com/v1/x'})
    assert "sk-ant" not in step and "api.example.com" in step
    assert "hunter2" not in watch.step_for("WebFetch", {"url": "https://x.example/cb?token=hunter2&a=1"})
    s = watch.parse_session(_write_session(tmp_path, "F--Desktop-acme", "abcdaaaa-0000-0000-0000-000000000014",
                                           [_line("user", f"push with {gh} please", 0)]))
    assert gh not in s["prompts"][0] and gh not in s["steps"][0]["text"]


def test_a_playbook_name_is_one_line():
    assert watch.distill([{"prompts": ["fix the build\nthen deploy it"], "steps": []}])[0] == "fix the build"


def test_sessions_run_inside_a_bot_worktree_are_excluded_by_cwd(tmp_path):
    bot_line = json.dumps({"type": "user", "timestamp": T0.isoformat(), "cwd": "F:\\Desktop\\acme\\.claude\\worktrees\\praxis-run-1",
                           "message": {"role": "user", "content": "do the task"}})
    _write_session(tmp_path, "F--Desktop-acme", "abcdbbbb-0000-0000-0000-000000000015", FOUNDER)
    _write_session(tmp_path, "F--Desktop-acme--claude-worktrees-praxis-run-1", "abcdcccc-0000-0000-0000-000000000016", [bot_line])
    listed = watch.list_sessions(root=tmp_path, exclude_cwd_markers=("/.claude/worktrees/praxis-",))
    assert [s["id"] for s in listed] == ["abcdbbbb-0000-0000-0000-000000000015"]
    assert len(watch.list_sessions(root=tmp_path)) == 2


# ── second pass (findings 27, 78 and the review's regressions) ──────────────────
def test_a_cut_transcript_is_said_in_the_playbook_itself(state, monkeypatch):
    monkeypatch.setattr(watch, "MAX_LINES", 50)
    lines = [_line("user", f"old prompt {i}", 0) for i in range(80)] + [_line("user", "Ship the changelog", 30)]
    path = _write_session(state.transcripts_root, "F--Desktop-acme", "ffff7777-0000-0000-0000-000000000020", lines)
    note = "(Only the last 50 of 81 transcript lines were read; anything done before them is missing)"
    assert watch.distill([watch.parse_session(path)])[1][0] == note
    assert state.playbook_from_session(path.stem)["steps"][0] == note  # what the Teach dialog shows
    assert not watch.distill([watch.parse_session(path, since=T0 + datetime.timedelta(minutes=29))])[1][0].startswith("(Only")


@pytest.mark.parametrize("cmd,secret", [
    ("export STRIPE_KEY=sk_live_abcdefghijklmnopqrstuvwx", "abcdefghijklmnop"),
    ("mytool --token hunter2secret", "hunter2"),
    ("mysql --password hunter2 -h db", "hunter2"),
    ("curl -u admin:hunter2 https://api.example.com/x", "hunter2"),
    ("git clone https://bob:hunter2@github.com/acme/app", "hunter2"),
    ("aws configure set aws_secret_access_key wJalrXUtnFEMIK7MDENGbPxRfiCYEXAMPLEKEY", "wJalr"),
    ("stripe login --api-key rk_live_0123456789abcdef", "0123456789abcdef"),
    ("export OPENAI_API_KEY=sk-abcdefghijklmnopqrstuvwxyz", "abcdefghijklmnop"),
])
def test_common_secret_forms_are_masked_and_the_step_stays_whole(cmd, secret):
    step = watch.step_for("Bash", {"command": cmd})
    assert secret not in step and step.endswith("`"), step


def test_a_reference_to_a_secret_is_not_a_secret():
    assert watch.step_for("Bash", {"command": "export GITHUB_TOKEN=$GH_TOKEN && praxis bot ui"}) == \
        "Run `export GITHUB_TOKEN=$GH_TOKEN && praxis bot ui`"


def test_recent_bot_transcripts_never_crowd_the_founders_sessions_out(tmp_path, monkeypatch, capsys):
    founder = _write_session(tmp_path, "F--Desktop-acme", "abcddddd-0000-0000-0000-000000000017", FOUNDER)
    os.utime(founder, (founder.stat().st_mtime - 3600, founder.stat().st_mtime - 3600))
    for i in range(15):  # bot runs with no session id yet: only their cwd says they are bots
        line = json.dumps({"type": "user", "timestamp": T0.isoformat(),
                           "cwd": f"F:\\Desktop\\acme\\.claude\\worktrees\\praxis-task-{i}",
                           "message": {"role": "user", "content": "do the task"}})
        _write_session(tmp_path, f"F--Desktop-acme--claude-worktrees-praxis-task-{i}",
                       f"abcdeeee-0000-0000-0000-0000000000{i:02d}", [line])
    markers = ("/.claude/worktrees/praxis-",)
    assert [s["id"] for s in watch.list_sessions(root=tmp_path, limit=15, exclude_cwd_markers=markers)] == [founder.stem]
    monkeypatch.setattr(watch, "SCAN_MAX", 5)
    assert watch.list_sessions(root=tmp_path, limit=15, exclude_cwd_markers=markers) == []
    assert "stopped after 5 transcripts" in capsys.readouterr().err  # the bound is said, not silent


# ── third pass (B-81 and the worktree-marker regression) ────────────────────────
def test_a_timestamp_without_an_offset_is_utc_and_never_breaks_a_watch_window(tmp_path):
    naive = [json.dumps({"type": "user", "timestamp": "2026-09-26T10:05:00", "cwd": r"F:\Desktop\acme",
                         "message": {"role": "user", "content": "Ship the changelog"}}),
             json.dumps({"type": "user", "timestamp": "2026-09-26T09:00:00.000", "cwd": r"F:\Desktop\acme",
                         "message": {"role": "user", "content": "before the window"}})]
    path = _write_session(tmp_path, "F--Desktop-acme", "abcdffff-0000-0000-0000-000000000030", naive)
    s = watch.parse_session(path, since=T0)  # an aware `since` against naive entries used to raise TypeError
    assert s["prompts"] == ["Ship the changelog"] and s["started"] == "2026-09-26T10:05:00+00:00"


def test_only_run_task_worktrees_are_bot_runs_not_the_founders_own_praxis_worktrees(tmp_path):
    def session(sid, cwd, age_s):
        line = json.dumps({"type": "user", "timestamp": T0.isoformat(), "cwd": cwd,
                           "message": {"role": "user", "content": f"work in {cwd}"}})
        path = _write_session(tmp_path, "p-" + sid[:8], sid, [line])
        os.utime(path, (path.stat().st_mtime - age_s, path.stat().st_mtime - age_s))
        return sid

    wt = "F:\\Desktop\\acme\\.claude\\worktrees\\"
    founder_wt = session("abcd0001-0000-0000-0000-000000000031", wt + "praxis-bot-ui-polish-3f2a1b", 60)
    founder = session("abcd0002-0000-0000-0000-000000000032", r"F:\Desktop\acme", 120)
    for i in range(3):  # newer bot runs, in run_task's exact folder shape (old names had no hex suffix)
        session(f"abcd01{i:02d}-0000-0000-0000-000000000033", wt + f"praxis-weekly-report-2026092{i}-100000-a1b2c{i}", 0)
    session("abcd0199-0000-0000-0000-000000000034", wt + r"praxis-fix-ci-20260926-101500\src", 0)
    listed = watch.list_sessions(root=tmp_path, limit=2, exclude_cwd_markers=(watch.BOT_WORKTREE_RE,))
    assert [s["id"] for s in listed] == [founder_wt, founder]  # exclusion runs before the limit
    by_substring = watch.list_sessions(root=tmp_path, limit=2, exclude_cwd_markers=(r"\.claude\worktrees\praxis-",))
    assert [s["id"] for s in by_substring] == [founder]  # a plain string is still a substring of the normalised cwd
