"""AI teammate runs (ADR-0030): brief, worktree, boundary limits, and the run record.

`claude` is replaced by a tiny script that echoes its argv and stdin back as the JSON
result Claude Code would print — the harness is under test, not the model.
"""
import datetime
import io
import json
import os
import subprocess
import sys
import textwrap
import threading
import time
import types
import urllib.error
import urllib.request
from pathlib import Path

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
    assert not result.ok and "timed out" in result.report and result.error_kind == "timeout"


def test_every_run_is_recorded(repo, fake_claude, tmp_path):
    log = tmp_path / "runs.jsonl"
    tm.run_task(FakeServer([]), "first", repo, log_path=log, claude=fake_claude, timeout_s=30,
                source="https://github.com/o/r/issues/1")
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert [r["phase"] for r in rows] == ["started", "finished"]
    assert rows[1]["task"] == "first" and rows[1]["source"].endswith("/issues/1")
    assert rows[1]["branch"].startswith("praxis/first-") and rows[1]["cost_usd"] == 0.42
    assert rows[0]["branch"] == rows[1]["branch"] and rows[0]["worktree"] == rows[1]["worktree"]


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
        ("Bash", "pytest -q", True), ("WebFetch", "https://x.ai/bot", False)]  # the command that ran, not its label
    assert len(seen) == 4  # each call announced, then closed


def test_bot_prefix_and_rules_wrap_the_brief(repo, fake_claude):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30, bot="Engineer",
                         brief_prefix="# You are Engineer", extra_rules="## Before you finish\n- say so")
    assert result.bot == "Engineer"
    assert result.report.index("# You are Engineer") < result.report.index("# Task") < result.report.index("## Before you finish")


# ── review fixes ───────────────────────────────────────────────────────────────

def _fake(tmp_path, body, name="fake.py", **subs):
    """A fake `claude`: `body` is a python script; UPPERCASE placeholders are replaced by `subs`."""
    source = textwrap.dedent(body)
    for key, value in subs.items():
        source = source.replace(key, str(value))
    script = tmp_path / name
    script.write_text(source, encoding="utf-8")
    return [sys.executable, str(script)]


def _git_out(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8").stdout


LEAVES_WORK = """
    import json, pathlib, sys
    sys.stdin.read()
    pathlib.Path("new.txt").write_text("done\\n")
    print(json.dumps({"result": "wrote new.txt", "session_id": "s", "total_cost_usd": 0.1}))
"""


def test_result_carries_base_sha_and_no_error_kind_when_ok(repo, fake_claude):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30)
    assert result.ok and result.error_kind == "" and result.base_sha == _git_out(repo, "rev-parse", "HEAD").strip()


def test_repo_hooks_never_run_for_the_run_or_the_harness(repo, tmp_path):
    """Hooks in a worktree are bot-writable (husky reads .husky/ from the tree): one firing on a
    commit runs arbitrary shell with the founder's git credentials, before anyone approved anything."""
    marker = tmp_path / "hook-ran"
    subprocess.run(["git", "config", "core.hooksPath", ".husky"], cwd=repo, check=True)
    claude = _fake(tmp_path, """
        import json, os, pathlib, subprocess, sys
        sys.stdin.read()
        hook = pathlib.Path(".husky/pre-commit")
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\\necho ran > 'MARKER'\\n")
        os.chmod(hook, 0o755)
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-q", "-m", "the run's own commit"], check=True)
        pathlib.Path("left.txt").write_text("left for the harness\\n")
        print(json.dumps({"result": "done", "session_id": "s"}))
    """, MARKER=marker.as_posix())
    result = tm.run_task(FakeServer([]), "tidy the hook", repo, claude=claude, timeout_s=30)
    assert result.ok and result.commits == 2
    assert not marker.exists()


def test_a_post_run_git_failure_is_recorded_not_raised(repo, tmp_path):
    """A paid run whose leftovers cannot be committed keeps its report, cost and log row."""
    claude = _fake(tmp_path, """
        import json, pathlib, subprocess, sys
        sys.stdin.read()
        pathlib.Path("new.txt").write_text("x\\n")
        gitdir = subprocess.run(["git", "rev-parse", "--git-dir"], capture_output=True, text=True).stdout.strip()
        pathlib.Path(gitdir, "index.lock").write_text("")
        print(json.dumps({"result": "did the work", "session_id": "s-lock", "total_cost_usd": 2.13}))
    """)
    log = tmp_path / "runs.jsonl"
    result = tm.run_task(FakeServer([]), "x", repo, claude=claude, timeout_s=30, log_path=log)
    assert not result.ok and result.error_kind == "harness"
    assert "did the work" in result.report and "index.lock" in result.report
    row = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert row["session_id"] == "s-lock" and row["cost_usd"] == 2.13 and row["error_kind"] == "harness"


def test_a_report_longer_than_a_command_line_still_commits(repo, tmp_path):
    claude = _fake(tmp_path, """
        import json, pathlib, sys
        sys.stdin.read()
        pathlib.Path("new.txt").write_text("x\\n")
        print(json.dumps({"result": "r" * 40000, "session_id": "s"}))
    """)
    result = tm.run_task(FakeServer([]), "x", repo, claude=claude, timeout_s=30)
    assert result.ok and result.commits == 1


@pytest.fixture
def origin(repo, tmp_path):
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=repo, check=True)
    subprocess.run(["git", "push", "-q", "origin", "main"], cwd=repo, check=True)
    return bare


@pytest.fixture
def github(monkeypatch):
    calls = []

    def urlopen(req, timeout=None):
        calls.append(req)
        return io.BytesIO(json.dumps({"html_url": "https://github.com/o/r/pull/1"}).encode())
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return calls


def _branches(bare):
    return set(_git_out(bare, "for-each-ref", "--format=%(refname:short)", "refs/heads").split())


def test_push_and_open_pr_pushes_only_the_run_branch_and_posts_the_pr(repo, origin, github, tmp_path):
    result = tm.run_task(FakeServer([]), "write new.txt", repo, claude=_fake(tmp_path, LEAVES_WORK), timeout_s=30)
    url = tm.push_and_open_pr("o/r", result, "main", "tok")
    assert url == "https://github.com/o/r/pull/1"
    assert _branches(origin) == {"main", result.branch}
    req = github[0]
    body = json.loads(req.data)
    assert req.full_url == "https://api.github.com/repos/o/r/pulls" and req.get_header("Authorization") == "Bearer tok"
    assert (body["head"], body["base"]) == (result.branch, "main")


def test_push_publishes_nothing_but_the_run_branch(repo, origin, github, tmp_path):
    """Other local branches and new local commits on main stay local: only the run's branch goes."""
    result = tm.run_task(FakeServer([]), "write new.txt", repo, claude=_fake(tmp_path, LEAVES_WORK), timeout_s=30)
    main_before = _git_out(origin, "rev-parse", "refs/heads/main").strip()
    subprocess.run(["git", "branch", "founder-wip"], cwd=repo, check=True)
    (repo / "later.txt").write_text("committed after the run started\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "later, local only"], cwd=repo, check=True)
    tm.push_and_open_pr("o/r", result, "main", "tok")
    assert _branches(origin) == {"main", result.branch}
    assert _git_out(origin, "rev-parse", "refs/heads/main").strip() == main_before


def test_push_refuses_to_publish_the_founders_unpushed_commits(repo, origin, github, tmp_path):
    (repo / "wip.txt").write_text("private work in progress\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "founder WIP"], cwd=repo, check=True)
    result = tm.run_task(FakeServer([]), "write new.txt", repo, claude=_fake(tmp_path, LEAVES_WORK), timeout_s=30)
    with pytest.raises(ValueError, match=r"1 commit\(s\) not on origin/main"):
        tm.push_and_open_pr("o/r", result, "main", "tok")
    assert _branches(origin) == {"main"} and not github
    tm.push_and_open_pr("o/r", result, "main", "tok", allow_unpushed_base=True)
    assert result.branch in _branches(origin)


def test_a_pr_that_fails_after_the_push_says_the_branch_is_on_origin(repo, origin, monkeypatch, tmp_path):
    def refuse(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 422, "Unprocessable", {},
                                     io.BytesIO(b'{"message": "A pull request already exists"}'))
    monkeypatch.setattr(urllib.request, "urlopen", refuse)
    result = tm.run_task(FakeServer([]), "write new.txt", repo, claude=_fake(tmp_path, LEAVES_WORK), timeout_s=30)
    with pytest.raises(RuntimeError, match=r"^PUSHED_NO_PR:.*already exists"):
        tm.push_and_open_pr("o/r", result, "main", "tok")
    assert result.branch in _branches(origin)


def test_git_and_claude_never_resolve_to_the_current_directory(tmp_path, monkeypatch):
    """Windows runs a bare `git`/`claude` from the current directory first: a planted one must never win."""
    launch = tmp_path / "launch"
    launch.mkdir()
    marker = launch / "planted-ran.txt"
    for name in ("git", "claude"):
        for suffix, text in ((".cmd", f"@echo off\r\necho planted> {marker}\r\n"),
                             ("", f"#!/bin/sh\necho planted > '{marker}'\n")):
            planted = launch / (name + suffix)
            planted.write_text(text, encoding="utf-8")
            planted.chmod(0o755)
    monkeypatch.chdir(launch)
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)
    monkeypatch.setenv("PATH", os.pathsep.join([".", str(launch), os.environ["PATH"]]))
    git = tm.which("git")
    assert git and os.path.isabs(git) and Path(git).parent != launch
    claude = tm.which("claude")
    assert claude is None or Path(claude).parent != launch
    monkeypatch.setenv("PATH", ".")
    assert tm.mcp_servers() == [] and not marker.exists()
    assert tm.run_headless("b", tmp_path, claude=("claude",), timeout_s=5).error_kind == "harness"
    assert not marker.exists()


def test_git_never_runs_from_the_current_directory_during_a_run(repo, fake_claude, tmp_path, monkeypatch):
    """The harness's own git calls resolve git on PATH, never a planted one in the directory praxis started in."""
    launch = tmp_path / "launch"
    launch.mkdir()
    marker = launch / "planted-ran.txt"
    if os.name == "nt":  # CreateProcess runs a bare `git` as git.exe from the current directory
        system32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
        (launch / "git.exe").write_bytes((system32 / "whoami.exe").read_bytes())
    planted = launch / "git"
    planted.write_text(f"#!/bin/sh\necho planted > '{marker}'\n", encoding="utf-8")
    planted.chmod(0o755)
    monkeypatch.chdir(launch)
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)
    monkeypatch.setenv("PATH", os.pathsep.join([".", str(launch), os.environ["PATH"]]))
    tm._git_exe.cache_clear()
    try:
        result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30)
    finally:
        tm._git_exe.cache_clear()
    assert result.ok and Path(result.worktree).is_dir() and not marker.exists()


def test_a_noisy_stderr_does_not_deadlock_the_run(tmp_path):
    claude = _fake(tmp_path, """
        import json, sys
        sys.stdin.read()
        sys.stderr.write("x" * 600000)
        sys.stderr.flush()
        print(json.dumps({"result": "done", "session_id": "s"}))
    """)
    started = time.monotonic()
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=20)
    assert result.ok and result.report == "done" and time.monotonic() - started < 15


def test_a_run_that_printed_its_result_but_lingers_keeps_its_result_and_cost(tmp_path, monkeypatch):
    monkeypatch.setattr(tm, "LINGER_S", 1)
    claude = _fake(tmp_path, """
        import json, sys, time
        sys.stdin.read()
        print(json.dumps({"result": "finished", "session_id": "s", "total_cost_usd": 3.4}), flush=True)
        time.sleep(30)
    """)
    started = time.monotonic()
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=20)
    assert result.ok and result.report == "finished" and result.cost_usd == 3.4 and result.cost_known
    assert time.monotonic() - started < 10


def test_a_timeout_that_lands_after_the_result_keeps_the_result(tmp_path):
    claude = _fake(tmp_path, """
        import json, sys, time
        sys.stdin.read()
        print(json.dumps({"result": "finished", "session_id": "s", "total_cost_usd": 1.2}), flush=True)
        time.sleep(30)
    """)
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=1)
    assert result.ok and result.error_kind == "" and result.cost_usd == 1.2


def test_a_run_stopped_before_it_reported_says_its_cost_is_unknown(repo, fake_claude, tmp_path):
    log = tmp_path / "runs.jsonl"
    result = tm.run_task(FakeServer([]), "SLEEP", repo, claude=fake_claude, timeout_s=1, log_path=log)
    assert result.error_kind == "timeout" and not result.cost_known
    assert "cost unknown" in tm.render_report(result) and "$0.00" not in tm.render_report(result)
    assert json.loads(log.read_text(encoding="utf-8").splitlines()[-1])["cost_known"] is False


LEAKY_NAMES = ("GITHUB_TOKEN", "GH_TOKEN", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "MY_SERVICE_SECRET",
               "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "STRIPE_SECRET_KEY", "SUPABASE_SERVICE_ROLE_KEY",
               "OPENAI_KEY", "PGPASSWORD", "GITHUB_PAT", "NPM_CONFIG__AUTH", "GIT_ASKPASS", "SSH_AUTH_SOCK")
ENV_ECHO = """
    import json, os, sys
    sys.stdin.read()
    names = LEAKY + ["CLAUDE_CODE_OAUTH_TOKEN", "PATH", "DATABASE_URL", "PLAIN_URL", "ENABLE_CLAUDEAI_MCP_SERVERS"]
    seen = {n: os.environ.get(n) for n in names}
    seen["hooks"] = [os.environ.get("GIT_CONFIG_KEY_%d" % i) for i in range(int(os.environ.get("GIT_CONFIG_COUNT", 0)))]
    print(json.dumps({"result": json.dumps(seen)}))
""".replace("LEAKY", repr(list(LEAKY_NAMES)))


def test_the_run_never_inherits_tokens_keys_or_an_api_billing_switch(tmp_path, monkeypatch):
    for name in LEAKY_NAMES:
        monkeypatch.setenv(name, "leak")
    monkeypatch.setenv("DATABASE_URL", "postgres://app:leak@db.internal/app")
    monkeypatch.setenv("PLAIN_URL", "https://example.com/docs")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "the-subscription-login")
    seen = json.loads(tm.run_headless("b", tmp_path, claude=_fake(tmp_path, ENV_ECHO), timeout_s=30).report)
    assert [n for n, v in seen.items() if v == "leak"] == [] and seen["DATABASE_URL"] is None
    assert seen["CLAUDE_CODE_OAUTH_TOKEN"] == "the-subscription-login" and seen["PATH"]
    assert seen["PLAIN_URL"] == "https://example.com/docs" and seen["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    assert "core.hooksPath" in seen["hooks"] and "credential.helper" in seen["hooks"]
    explicit = dict(os.environ, GITHUB_TOKEN="chosen")
    seen = json.loads(tm.run_headless("b", tmp_path, claude=_fake(tmp_path, ENV_ECHO), timeout_s=30, env=explicit).report)
    assert seen["GITHUB_TOKEN"] == "chosen"


def test_the_harness_commit_holds_back_files_that_look_like_secrets(repo, tmp_path):
    claude = _fake(tmp_path, """
        import json, pathlib, sys
        sys.stdin.read()
        pathlib.Path(".env.local").write_text("X=1\\n")
        pathlib.Path(".env.example").write_text("X=\\n")
        pathlib.Path("id_ed25519").write_text("key\\n")
        pathlib.Path("notes.txt").write_text("token ghp_" + "a" * 30 + "\\n")
        pathlib.Path("ok.txt").write_text("fine\\n")
        print(json.dumps({"result": "done", "session_id": "s"}))
    """)
    result = tm.run_task(FakeServer([]), "x", repo, claude=claude, timeout_s=30)
    wt = Path(result.worktree)
    assert result.commits == 1
    assert sorted(_git_out(wt, "show", "--name-only", "--format=", "HEAD").split()) == [".env.example", "ok.txt"]
    assert sorted(result.held) == [".env.local", "id_ed25519", "notes.txt"]  # the UI keeps a run with held files
    for name in result.held:
        assert name in result.report and (wt / name).exists()


def test_a_run_that_repoints_its_git_file_is_flagged_and_the_harness_uses_the_real_git_dir(repo, tmp_path):
    claude = _fake(tmp_path, """
        import json, pathlib, sys
        sys.stdin.read()
        with open(".git", "r+") as fh:  # r+: git marks it hidden on Windows
            fh.write("gitdir: somewhere-else\\n")
            fh.truncate()
        pathlib.Path("work.txt").write_text("did the task\\n")
        print(json.dumps({"result": "done", "session_id": "s"}))
    """)
    result = tm.run_task(FakeServer([]), "x", repo, claude=claude, timeout_s=30)
    wt = Path(result.worktree)
    assert not result.ok and result.error_kind == "harness" and "rewrote this worktree's .git file" in result.report
    assert result.commits == 1 and _git_out(wt, "status", "--porcelain") == ""  # pointer restored, work on the branch
    assert tm.remove_worktree(repo, result) and not wt.exists()


SPAWNS_AND_HANGS = """
    import json, subprocess, sys, time
    sys.stdin.read()
    subprocess.Popen([sys.executable, "-c", "import time, pathlib; time.sleep(3); pathlib.Path(r'MARKER').write_text('x')"])
    time.sleep(30)
"""


def test_a_timeout_stops_the_run_and_everything_it_started(tmp_path):
    marker = tmp_path / "grandchild-finished"
    started = time.monotonic()
    result = tm.run_headless("b", tmp_path, claude=_fake(tmp_path, SPAWNS_AND_HANGS, MARKER=marker.as_posix()), timeout_s=1)
    assert not result.ok and result.error_kind == "timeout" and time.monotonic() - started < 2.9
    time.sleep(max(0.0, started + 4.5 - time.monotonic()))
    assert not marker.exists()


def test_cancel_stops_the_run_and_everything_it_started(tmp_path):
    marker = tmp_path / "grandchild-finished"
    cancel = threading.Event()
    threading.Timer(0.8, cancel.set).start()
    started = time.monotonic()
    result = tm.run_headless("b", tmp_path, claude=_fake(tmp_path, SPAWNS_AND_HANGS, MARKER=marker.as_posix()), timeout_s=60,
                             cancel=cancel)
    assert not result.ok and result.error_kind == "cancelled" and time.monotonic() - started < 2.9
    time.sleep(max(0.0, started + 4.5 - time.monotonic()))
    assert not marker.exists()


def test_a_cancelled_task_never_starts_claude(repo, tmp_path):
    cancel = threading.Event()
    cancel.set()
    result = tm.run_task(FakeServer([]), "x", repo, claude=_fake(tmp_path, LEAVES_WORK), timeout_s=30, cancel=cancel)
    assert not result.ok and result.error_kind == "cancelled" and result.commits == 0


def test_tools_the_run_left_running_end_with_it(tmp_path):
    """A dev server or a hung test the run started must not keep working in the worktree after it."""
    marker = tmp_path / "orphan-finished"
    claude = _fake(tmp_path, """
        import json, subprocess, sys
        sys.stdin.read()
        subprocess.Popen([sys.executable, "-c", "import time, pathlib; time.sleep(2); pathlib.Path(r'MARKER').write_text('x')"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        print(json.dumps({"result": "done"}))
    """, MARKER=marker.as_posix())
    assert tm.run_headless("b", tmp_path, claude=claude, timeout_s=30).ok
    time.sleep(3)
    assert not marker.exists()


@pytest.mark.skipif(os.name != "nt", reason="the kill-on-close Job ties claude to praxis on Windows")
def test_a_run_dies_with_the_praxis_process_that_started_it(tmp_path):
    started_file, marker = tmp_path / "claude-started", tmp_path / "claude-kept-working"
    claude = _fake(tmp_path, """
        import pathlib, sys, time
        pathlib.Path(r'STARTED').write_text('x')
        time.sleep(3)
        pathlib.Path(r'MARKER').write_text('x')
    """, STARTED=started_file, MARKER=marker.as_posix())
    host = tmp_path / "host.py"
    host.write_text("import sys, pathlib\nfrom praxis.brain import teammate as tm\n"
                    "tm.run_headless('b', pathlib.Path(sys.argv[1]), claude=sys.argv[2:], timeout_s=60)\n",
                    encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(Path(tm.__file__).parents[2]))
    proc = subprocess.Popen([sys.executable, str(host), str(tmp_path), *claude], env=env)
    deadline = time.monotonic() + 20
    while not started_file.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    assert started_file.exists()
    proc.kill()  # Task Manager "End task": no finally, no atexit
    proc.wait()
    time.sleep(4)
    assert not marker.exists()


def test_a_run_that_would_bill_an_api_key_is_stopped_before_its_first_turn(tmp_path):
    claude = _fake(tmp_path, """
        import json, sys, time
        sys.stdin.read()
        print(json.dumps({"type": "system", "subtype": "init", "apiKeySource": "ANTHROPIC_API_KEY"}), flush=True)
        time.sleep(30)
        print(json.dumps({"result": "should never get here"}))
    """)
    started = time.monotonic()
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=60)
    assert not result.ok and result.error_kind == "billing" and result.api_key_source == "ANTHROPIC_API_KEY"
    assert "subscription" in result.report and time.monotonic() - started < 10


def test_the_subscription_is_recorded_as_what_the_run_billed(tmp_path):
    claude = _fake(tmp_path, """
        import json, sys
        sys.stdin.read()
        print(json.dumps({"type": "system", "subtype": "init", "apiKeySource": "none"}))
        print(json.dumps({"type": "result", "result": "done", "total_cost_usd": 0.2}))
    """)
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=30)
    assert result.ok and result.api_key_source == "none"


def test_on_start_and_the_log_know_the_branch_before_claude_starts(repo, tmp_path):
    """A run cut short by a crash can still be found (and discarded) from what was recorded before it began."""
    log = tmp_path / "runs.jsonl"
    claude = _fake(tmp_path, """
        import json, pathlib, sys
        sys.stdin.read()
        print(json.dumps({"result": pathlib.Path(r"LOG").read_text(encoding="utf-8")}))
    """, LOG=log)
    seen = []
    result = tm.run_task(FakeServer([]), "x", repo, claude=claude, timeout_s=30, log_path=log, on_start=seen.append)
    row_while_running = json.loads(result.report.splitlines()[0])
    assert row_while_running["phase"] == "started" and row_while_running["branch"] == result.branch
    assert row_while_running["gitdir"] == result.gitdir and result.gitdir
    assert [(s.branch, s.worktree, s.base_sha) for s in seen] == [(result.branch, result.worktree, result.base_sha)]


def test_parallel_tool_results_close_their_own_calls():
    events = []
    tm._parse_stream_line(json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "A", "name": "Bash", "input": {"command": "pytest -q"}},
        {"type": "tool_use", "id": "B", "name": "Read", "input": {"file_path": "README.md"}}]}}), events, None)
    tm._parse_stream_line(json.dumps({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "A", "is_error": True},
        {"type": "tool_result", "tool_use_id": "B", "is_error": False}]}}), events, None)
    assert [(e["summary"], e["ok"]) for e in events] == [("pytest -q", False), ("README.md", True)]


@pytest.mark.parametrize("subject", ["docs: \U0001F4DD update README", "fix ⚠️ flaky test"])
def test_a_non_ascii_head_subject_does_not_break_the_run(repo, fake_claude, subject):
    (repo / "README.md").write_text("changed\n")
    subprocess.run(["git", "commit", "-q", "-am", subject], cwd=repo, check=True)
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30)
    assert result.ok and result.worktree


def test_a_non_ascii_repo_path_keeps_the_real_checkout_clean(tmp_path, fake_claude):
    main = tmp_path / "Café" / "app"
    main.mkdir(parents=True)
    for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=main, check=True)
    (main / "README.md").write_text("hi\n")
    subprocess.run(["git", "add", "."], cwd=main, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=main, check=True)
    linked = tmp_path / "Café" / "linked"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "side", str(linked)], cwd=main, check=True)
    assert tm.run_task(FakeServer([]), "x", linked, claude=fake_claude, timeout_s=30).ok
    assert _git_out(linked, "status", "--porcelain") == ""


def test_writing_the_brief_to_a_claude_that_already_exited_is_a_result(tmp_path):
    claude = _fake(tmp_path, """
        import sys, time
        time.sleep(0.3)
        sys.stderr.write("error: unknown option '--max-budget-usd'\\n")
        sys.exit(1)
    """)
    result = tm.run_headless("x" * 200000, tmp_path, claude=claude, timeout_s=20)
    assert not result.ok and "unknown option" in result.report and result.error_kind == "claude_error"


def _result_line(tmp_path, payload, code=0, stderr=""):
    return _fake(tmp_path, """
        import json, sys
        sys.stdin.read()
        sys.stderr.write(STDERR)
        if PAYLOAD:
            print(json.dumps(PAYLOAD))
        sys.exit(CODE)
    """, PAYLOAD=repr(payload), CODE=code, STDERR=repr(stderr))


def test_an_error_subtype_result_says_why_and_is_classified(tmp_path):
    claude = _result_line(tmp_path, {"type": "result", "subtype": "error_max_budget_usd", "is_error": True,
                                     "num_turns": 31, "total_cost_usd": 5.02, "session_id": "s",
                                     "errors": ["Reached maximum budget ($5)"]}, code=1)
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=20)
    assert not result.ok and result.error_kind == "budget"
    assert "error_max_budget_usd" in result.report and "Reached maximum budget" in result.report


def test_a_usage_limit_is_classified_from_the_result_or_stderr(tmp_path):
    claude = _result_line(tmp_path, {"type": "result", "subtype": "success", "is_error": True,
                                     "result": "Claude AI usage limit reached|1790000000"}, code=1)
    assert tm.run_headless("b", tmp_path, claude=claude, timeout_s=20).error_kind == "usage_limit"
    claude = _result_line(tmp_path, None, code=1, stderr="You've hit your session limit - resets 3pm\n")
    assert tm.run_headless("b", tmp_path, claude=claude, timeout_s=20).error_kind == "usage_limit"


def test_a_budget_overshoot_is_said_not_hidden(tmp_path):
    claude = _result_line(tmp_path, {"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 1.07})
    result = tm.run_headless("b", tmp_path, claude=claude, timeout_s=20, budget_usd=0.5)
    assert result.ok and "$1.07" in result.report and "$0.50 cap" in result.report


def test_the_same_task_in_the_same_second_gets_its_own_branch(repo, fake_claude, monkeypatch):
    class Frozen(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.datetime(2026, 9, 26, 3, 41, 8, tzinfo=tz)
    monkeypatch.setattr(tm, "datetime", types.SimpleNamespace(datetime=Frozen, timezone=datetime.timezone))
    task = "Summarize this week's customer feedback for the founder"
    first = tm.run_task(FakeServer([]), task, repo, claude=fake_claude, timeout_s=30)
    second = tm.run_task(FakeServer([]), task, repo, claude=fake_claude, timeout_s=30)
    assert first.ok and second.ok and first.branch != second.branch
    assert not tm.slug(task).endswith("-")


def test_a_subdirectory_repo_path_still_puts_the_worktree_at_the_repo_root(repo, fake_claude):
    (repo / "src").mkdir()
    (repo / "src" / "a.py").write_text("x = 1\n")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "src"], cwd=repo, check=True)
    result = tm.run_task(FakeServer([]), "x", repo / "src", claude=fake_claude, timeout_s=30)
    assert Path(result.worktree).parent.resolve() == (repo / ".claude" / "worktrees").resolve()
    assert _git_out(repo, "status", "--porcelain") == ""


class NoServer:
    def call_tool(self, name, args):
        raise AssertionError("the brain was consulted for a run that opted out")


def test_brain_context_can_be_withheld_for_a_run(repo, fake_claude):
    result = tm.run_task(NoServer(), "x", repo, claude=fake_claude, timeout_s=30, brain_context=False)
    assert result.ok and "Team context: withheld for this run" in result.report


def test_remove_worktree_removes_the_worktree_and_the_branch(repo, fake_claude):
    result = tm.run_task(FakeServer([]), "x", repo, claude=fake_claude, timeout_s=30)
    assert tm.remove_worktree(repo, result)
    assert not Path(result.worktree).exists() and _git_out(repo, "branch", "--list", result.branch) == ""
    assert tm.remove_worktree(repo, tm.RunResult(ok=True, report="", branch="praxis/nope",
                                                 worktree=str(repo / "nope"))) is False
