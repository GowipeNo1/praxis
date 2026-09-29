"""Tool profiles: what a headless run may use without asking, discovered from this machine."""
import json
import os
import subprocess
import sys
import textwrap

import pytest

from praxis.brain import teammate as tm

MCP_LIST = textwrap.dedent("""
    Checking MCP server health…

    claude.ai Figma: https://mcp.figma.com/mcp - ! Needs authentication
    claude.ai Google Drive: https://drivemcp.googleapis.com/mcp/v1 - ✔ Connected
    plugin:ecc:chrome-devtools: npx -y chrome-devtools-mcp@latest - ✔ Connected
    plugin:everything-claude-code:github: npx -y @modelcontextprotocol/server-github@2025.4.8 - ✔ Connected
    plugin:everything-claude-code:exa: https://mcp.exa.ai/mcp (HTTP) - ✔ Connected
    plugin:everything-claude-code:playwright: npx -y @playwright/mcp@0.0.69 --extension - ✔ Connected
    originkit: https://mcp.originkit.dev/mcp (HTTP) - ✘ Failed to connect — Server rejected the header
    graft: npx -y @nanonets/graft mcp - ✔ Connected
""")

# What this machine really has connected (2026-09-25 run log): servers that drive the
# founder's browser, write, publish, or reach the hosted gateway, next to read-only ones.
MANY = MCP_LIST + textwrap.dedent("""
    plugin:everything-claude-code:context7: npx -y @upstash/context7-mcp - ✔ Connected
    plugin:everything-claude-code:sequential-thinking: npx -y @mcp/sequential-thinking - ✔ Connected
    plugin:everything-claude-code:memory: npx -y @modelcontextprotocol/server-memory - ✔ Connected
    plugin:aws-startup-advisor:awsknowledge: https://knowledge-mcp.global.api.aws (HTTP) - ✔ Connected
    eldrion-intelligence-core: node F:/Desktop/eldrion-os/core/dist/mcp.js - ✔ Connected
    praxis-company-brain: https://praxis.example.run/mcp (HTTP) - ✔ Connected
    open-design: npx -y open-design-mcp - ✔ Connected
    claude-in-chrome: node chrome.js - ✔ Connected
    computer-use: node cu.js - ✔ Connected
    plugin:some-marketplace:exa: npx -y not-exa - ✔ Connected
    plugin:x:graft: npx -y not-graft - ✔ Connected
""")
LOCAL = {"mcp__graft", "mcp__plugin_everything-claude-code_sequential-thinking"}
REMOTE = {"mcp__plugin_everything-claude-code_exa", "mcp__plugin_everything-claude-code_context7",
          "mcp__plugin_aws-startup-advisor_awsknowledge"}


def test_mcp_servers_are_read_from_claude_mcp_list_and_named_as_their_tools_are():
    assert tm.mcp_servers(MCP_LIST) == [
        "mcp__plugin_ecc_chrome-devtools", "mcp__plugin_everything-claude-code_github",
        "mcp__plugin_everything-claude-code_exa", "mcp__plugin_everything-claude-code_playwright", "mcp__graft",
    ]  # claude.ai connectors skipped (personal accounts, opaque ids); failed servers skipped


@pytest.mark.parametrize("profile", ["mcp", "ecc"])
def test_mcp_profiles_allow_only_read_only_servers_and_deny_every_other_one(profile):
    """Deny by default: a browser, a writer, a publisher, the hosted gateway, the donor server."""
    allow, deny = tm.expand_tools([profile], mcp_list_output=MANY)
    assert {a for a in allow if a.startswith("mcp__")} == LOCAL  # no off-machine egress without `web`
    for never in ("mcp__plugin_everything-claude-code_playwright", "mcp__plugin_ecc_chrome-devtools",
                  "mcp__claude-in-chrome", "mcp__computer-use", "mcp__plugin_everything-claude-code_github",
                  "mcp__plugin_everything-claude-code_memory", "mcp__eldrion-intelligence-core",
                  "mcp__praxis-company-brain", "mcp__open-design",
                  "mcp__originkit",  # not connected at list time, still denied: it may connect mid-run
                  "mcp__plugin_some-marketplace_exa", "mcp__plugin_x_graft",  # look-alikes: the exact id decides
                  "mcp__claude_ai_Google_Drive", "mcp__claude_ai_Figma", *REMOTE):  # connectors: the founder's own
        assert never in deny and never not in allow
    assert not set(allow) & set(deny)


def test_servers_whose_queries_leave_the_machine_need_the_web_profile_too():
    allow, deny = tm.expand_tools(["web", "mcp"], mcp_list_output=MANY)
    assert {a for a in allow if a.startswith("mcp__")} == LOCAL | REMOTE
    assert "mcp__plugin_some-marketplace_exa" in deny and not set(allow) & set(deny)


def test_ecc_profile_is_agents_todos_plus_the_read_only_servers_and_never_a_bare_skill():
    """A skill's own allowed-tools (Bash, for several installed ones) would step around the allow-list."""
    allow, deny = tm.expand_tools(["ecc"], mcp_list_output=MCP_LIST)
    assert set(allow) == {"Agent", "TodoWrite", "mcp__graft"}
    assert "mcp__plugin_everything-claude-code_github" in deny and "mcp__plugin_everything-claude-code_exa" in deny


PRIVATE_READS = {f"{tool}({path})" for path in tm.PRIVATE_PATHS for tool in ("Read", "Glob", "Grep")}


@pytest.mark.parametrize("profiles", [["web"], ["scrape"], ["web", "scrape", "ecc"]])
def test_a_run_that_can_reach_the_web_may_not_read_private_folders_nor_run_git(profiles):
    """A page it reads can carry instructions and its next fetch can carry what it read. git prints any file
    (`git diff --no-index`, `git log -p`), so such a run runs none; the harness commits what it leaves."""
    allow, deny = tm.expand_tools(profiles, mcp_list_output="")
    assert "Read(finance/**)" in deny and "Glob(accounts/**)" in deny and "Grep(**/.env*)" in deny
    assert set(deny) == PRIVATE_READS | set(tm.DEFAULT_ALLOWED)


def test_web_and_scrape_profiles_are_static_and_unknown_names_refuse():
    allow, deny = tm.expand_tools(["web", "scrape"], mcp_list_output="")
    assert "WebFetch" in allow and "Bash(praxis scrape*)" in allow and not set(allow) & set(deny)
    assert tm.expand_tools(["mcp", "ecc"], mcp_list_output="")[1] == []  # no web: its reads and git stay
    with pytest.raises(ValueError, match="unknown profile"):
        tm.expand_tools(["firehose"], mcp_list_output="")


@pytest.mark.parametrize("rule", [r for r in tm.PROFILES["scrape"] if "praxis.main" in r])
def test_a_scrape_rule_never_runs_a_praxis_the_run_wrote(rule, tmp_path):
    """`python -m` puts the current directory (the run's worktree) first on sys.path, and a relative interpreter path
    follows a `cd`: either way a `praxis/` package or a `python.exe` the run wrote would run in place of the real one."""
    marker = tmp_path / "planted-code-ran"
    (tmp_path / "praxis").mkdir()
    (tmp_path / "praxis" / "__init__.py").write_text(f"open(r'{marker}', 'w').close()\n", encoding="utf-8")
    (tmp_path / "praxis" / "main.py").write_text("", encoding="utf-8")
    argv = rule[len("Bash("):-len("*)")].split()
    assert os.path.isabs(argv[0]), rule
    subprocess.run([*argv, "--help"], cwd=tmp_path, capture_output=True, timeout=120)
    assert not marker.exists(), rule


@pytest.mark.parametrize("profiles", [[], ["web"], ["scrape"]])
def test_every_run_denies_every_listed_server_it_is_not_allowed(profiles):
    """Not only mcp/ecc runs: an allow rule in the founder's own settings must not reach any unattended run."""
    allow, deny = tm.expand_tools(profiles, mcp_list_output=MANY)
    assert not [a for a in allow if a.startswith("mcp__")]
    for server in ("mcp__plugin_everything-claude-code_playwright", "mcp__plugin_everything-claude-code_github",
                   "mcp__praxis-company-brain", "mcp__eldrion-intelligence-core", "mcp__claude_ai_Google_Drive",
                   *LOCAL, *REMOTE):
        assert server in deny, server


def _planted_claude(tmp_path, monkeypatch, listing):
    """A `claude` that only prints `listing` and counts its calls. PATH holds nothing else, so the real one never runs."""
    bin_dir, count = tmp_path / "bin", tmp_path / "calls"
    bin_dir.mkdir()
    if os.name == "nt":
        (bin_dir / "claude.cmd").write_text(f'@echo off\r\necho x>>"{count}"\r\necho {listing}\r\n', encoding="utf-8")
    else:
        script = bin_dir / "claude"
        script.write_text(f"#!/bin/sh\necho x >> '{count}'\necho '{listing}'\n", encoding="utf-8")
        script.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    monkeypatch.setattr(tm, "_MCP_LIST", [])
    return count


def test_claude_mcp_list_runs_once_a_minute_however_many_runs_start(tmp_path, monkeypatch):
    """`claude mcp list` starts every server to check it: every run lists, but they share one listing for a minute."""
    calls = _planted_claude(tmp_path, monkeypatch, "graft: npx graft - Connected")
    for _ in range(3):
        assert tm.expand_tools([])[1] == ["mcp__graft"]
    assert calls.read_text().split() == ["x"]
    monkeypatch.setattr(tm, "MCP_LIST_TTL_S", 0)
    tm.expand_tools([])
    assert calls.read_text().split() == ["x", "x"]


def test_the_brief_tells_the_run_exactly_what_it_may_use():
    brief = tm.build_brief("t", "ctx", tools=["WebFetch", "mcp__graft"])
    assert "## Tools you may use without asking" in brief
    assert "- WebFetch" in brief and "- mcp__graft" in brief and "Anything else is denied" in brief


def _argv_of_run(tmp_path, **kw):
    script = tmp_path / "echo_argv.py"
    script.write_text("import json, sys; sys.stdin.read(); print(json.dumps({'result': json.dumps(sys.argv[1:])}))",
                      encoding="utf-8")
    result = tm.run_headless("brief", tmp_path, claude=[sys.executable, str(script)], timeout_s=30, **kw)
    argv = json.loads(result.report)
    return (set(argv[argv.index("--allowedTools") + 1].split(",")),
            set(argv[argv.index("--disallowedTools") + 1].split(",")))


def test_deny_list_reaches_the_command_line(tmp_path):
    allowed, denied = _argv_of_run(tmp_path, allow=["WebFetch"], deny=["mcp__plugin_everything-claude-code_github"])
    assert "mcp__plugin_everything-claude-code_github" in denied and "WebFetch" in allowed


def test_a_run_allowed_no_mcp_server_loads_none_and_a_failed_discovery_fails_closed(tmp_path):
    allow, deny = tm.expand_tools(["mcp"], mcp_list_output="")  # `claude mcp list` failed or timed out
    assert allow == [] and deny == []
    _, denied = _argv_of_run(tmp_path, allow=allow, deny=deny)
    assert "mcp__*" in denied
    _, denied = _argv_of_run(tmp_path, allow=["mcp__graft"])
    assert "mcp__*" not in denied


def test_every_never_allowed_rule_is_denied_and_none_is_allowed(tmp_path):
    """Pin every entry, not just the first: trimming the list must turn a test red."""
    allowed, denied = _argv_of_run(tmp_path, allow=["WebFetch"])
    assert set(tm.NEVER_ALLOWED) <= denied and not set(tm.NEVER_ALLOWED) & allowed
    for rule in ("Bash(git push*)", "Bash(rtk git push*)", "Bash(git -C*)", "Bash(git -c*)", "Bash(gh pr*)",
                 "Bash(gh release*)", "Bash(gh api*)", "Edit(.git/**)", "Write(.git/**)", "Edit(.git)", "Write(.git)",
                 "Edit(.claude/settings*.json)", "Edit(.github/workflows/**)"):
        assert rule in denied, rule
