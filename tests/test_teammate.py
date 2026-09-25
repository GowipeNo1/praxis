"""AI teammate runs (ADR-0030): brief, worktree, boundary limits, and the run record.

`claude` is replaced by a tiny script that echoes its argv and stdin back as the JSON
result Claude Code would print — the harness is under test, not the model.
"""
import json
import subprocess
import sys
import textwrap

import pytest

from praxis.brain import teammate as tm

FAKE_CLAUDE = textwrap.dedent("""
    import json, sys, time
    brief = sys.stdin.read()
    if "SLEEP" in brief:
        time.sleep(5)
    print(json.dumps({"is_error": False, "result": "argv=" + " ".join(sys.argv[1:]) + "\\nbrief=" + brief,
                      "session_id": "sess-1", "num_turns": 3, "total_cost_usd": 0.42,
                      "permission_denials": [{"tool_name": "Bash"}]}))
""")


@pytest.fixture
def fake_claude(tmp_path):
    script = tmp_path / "fake_claude.py"
    script.write_text(FAKE_CLAUDE, encoding="utf-8")
    return [sys.executable, str(script)]


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=path, check=True)
    (path / "README.md").write_text("hi\n")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=path, check=True)
    return path


class FakeServer:
    def __init__(self, claims):
        self.claims = claims

    def call_tool(self, name, args):
        assert name == "get_context"
        return {"claims": self.claims}


def test_brief_carries_task_cited_context_and_house_rules():
    ctx = tm.render_context({"claims": [{"statement": "Deploys require a green CI run.",
                                         "citation": {"markdown_link": "[ci.md](docs/ci.md#L4)"}}]})
    brief = tm.build_brief("add a --json flag", ctx, source="https://github.com/o/r/issues/7")
    assert "add a --json flag" in brief
    assert "Deploys require a green CI run. — [ci.md](docs/ci.md#L4)" in brief
    assert "Requested in: https://github.com/o/r/issues/7" in brief
    assert "Never push" in brief


def test_empty_context_is_stated_not_hidden():
    assert "no certified context" in tm.render_context({"claims": []})


def test_run_gets_a_fresh_worktree_on_a_fresh_branch(repo, fake_claude, tmp_path):
    result = tm.run_task(FakeServer([]), "rename the thing", repo, log_path=tmp_path / "runs.jsonl",
                         claude=fake_claude, timeout_s=30)
    assert result.ok
    assert result.branch.startswith("praxis/rename-the-thing-")
    branches = subprocess.run(["git", "branch", "--list", result.branch], cwd=repo,
                              capture_output=True, text=True).stdout
    assert result.branch in branches
    assert result.commits == 0  # the fake did no work; the count is honest
    assert (repo / ".claude" / "worktrees").exists()
    status = subprocess.run(["git", "status", "--porcelain"], cwd=repo, capture_output=True, text=True).stdout
    assert status == ""  # the parent checkout stays clean; the worktree dir is excluded, not ignored in-tree


def test_every_run_forbids_push_at_the_cli_boundary_and_caps_budget(repo, fake_claude, tmp_path):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, budget_usd=1.5, timeout_s=30)
    assert "Bash(git push*)" in result.report
    assert "--max-budget-usd 1.5" in result.report
    assert "--permission-mode acceptEdits" in result.report


def test_result_fields_and_denials_come_from_the_json(repo, fake_claude, tmp_path):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30)
    assert (result.session_id, result.turns, result.cost_usd, result.denials) == ("sess-1", 3, 0.42, 1)
    assert "denied" in tm.render_report(result)


def test_uncommitted_work_is_committed_by_the_harness(repo, tmp_path):
    """The first real run left its edit uncommitted (every `cd … && git commit` was denied)."""
    script = tmp_path / "leaves_work.py"
    script.write_text(textwrap.dedent("""
        import json, pathlib, sys
        sys.stdin.read()
        pathlib.Path("new.txt").write_text("done\\n")
        print(json.dumps({"is_error": False, "result": "edited new.txt but could not commit", "session_id": "s"}))
    """), encoding="utf-8")
    result = tm.run_task(FakeServer([]), "write new.txt", repo, claude=[sys.executable, str(script)], timeout_s=30)
    assert result.ok and result.commits == 1
    wt = tm.Path(result.worktree)
    assert subprocess.run(["git", "status", "--porcelain"], cwd=wt, capture_output=True, text=True).stdout == ""
    log = subprocess.run(["git", "log", "-1", "--format=%s%n%b"], cwd=wt, capture_output=True, text=True).stdout
    assert log.startswith("praxis: write new.txt") and "could not commit" in log


def test_timeout_is_a_failure_result_not_a_hang(repo, fake_claude, tmp_path):
    result = tm.run_task(FakeServer([]), "SLEEP", repo, claude=fake_claude, timeout_s=1)
    assert not result.ok and "timed out" in result.report


def test_every_run_is_recorded(repo, fake_claude, tmp_path):
    log = tmp_path / "runs.jsonl"
    tm.run_task(FakeServer([]), "first", repo, log_path=log, claude=fake_claude, timeout_s=30,
                source="https://github.com/o/r/issues/1")
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(rows) == 1
    assert rows[0]["task"] == "first" and rows[0]["source"].endswith("/issues/1")
    assert rows[0]["branch"].startswith("praxis/first-") and rows[0]["cost_usd"] == 0.42


STREAMING_FAKE = textwrap.dedent("""
    import json, sys
    sys.stdin.read()
    lines = [
        {"type": "system", "subtype": "init"},
        {"type": "system", "subtype": "hook", "message": "a plain string, as Claude Code sometimes sends"},
        {"type": "assistant", "message": {"content": "a string body, not a list"}},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash",
            "input": {"command": "pytest -q", "description": "Run the tests"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": False}]}},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "WebFetch",
            "input": {"url": "https://x.ai/bot"}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "is_error": True}]}},
        {"type": "result", "is_error": False, "result": "done", "session_id": "s9", "num_turns": 4,
            "total_cost_usd": 0.5, "permission_denials": []},
    ]
    for l in lines:
        print(json.dumps(l))
""")


def test_stream_json_tool_calls_become_a_live_feed(repo, tmp_path):
    script = tmp_path / "streaming.py"
    script.write_text(STREAMING_FAKE, encoding="utf-8")
    seen = []
    result = tm.run_task(FakeServer([]), "x", repo, claude=[sys.executable, str(script)], timeout_s=30,
                         on_event=seen.append)
    assert result.ok and result.session_id == "s9" and result.turns == 4
    assert [(e["tool"], e["summary"], e["ok"]) for e in result.events] == [
        ("Bash", "Run the tests", True), ("WebFetch", "https://x.ai/bot", False)]
    assert len(seen) == 4  # each call announced, then closed


def test_bot_prefix_and_rules_wrap_the_brief(repo, fake_claude):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30, bot="Engineer",
                         brief_prefix="# You are Engineer", extra_rules="## Before you finish\n- say so")
    assert result.bot == "Engineer"
    assert result.report.index("# You are Engineer") < result.report.index("# Task") < result.report.index("## Before you finish")
