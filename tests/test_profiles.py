"""Tool profiles: what a headless run may use without asking, discovered from this machine."""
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


def test_mcp_servers_are_read_from_claude_mcp_list_and_named_as_their_tools_are():
    assert tm.mcp_servers(MCP_LIST) == [
        "mcp__plugin_ecc_chrome-devtools", "mcp__plugin_everything-claude-code_github",
        "mcp__plugin_everything-claude-code_exa", "mcp__plugin_everything-claude-code_playwright", "mcp__graft",
    ]  # claude.ai connectors skipped (personal accounts, opaque ids); failed servers skipped


def test_ecc_profile_allows_skills_agents_and_every_server_but_denies_the_one_that_can_publish():
    allow, deny = tm.expand_tools(["ecc"], mcp_list_output=MCP_LIST)
    assert {"Skill", "Agent", "mcp__plugin_everything-claude-code_exa", "mcp__graft"} <= set(allow)
    assert deny == ["mcp__plugin_everything-claude-code_github"]
    assert "mcp__plugin_everything-claude-code_github" not in allow


def test_web_and_scrape_profiles_are_static_and_unknown_names_refuse():
    allow, deny = tm.expand_tools(["web", "scrape"], mcp_list_output="")
    assert "WebFetch" in allow and "Bash(praxis scrape*)" in allow and deny == []
    with pytest.raises(ValueError, match="unknown profile"):
        tm.expand_tools(["firehose"], mcp_list_output="")


def test_the_brief_tells_the_run_exactly_what_it_may_use():
    brief = tm.build_brief("t", "ctx", tools=["WebFetch", "mcp__graft"])
    assert "## Tools you may use without asking" in brief
    assert "- WebFetch" in brief and "- mcp__graft" in brief and "Anything else is denied" in brief


def test_deny_list_reaches_the_command_line(tmp_path):
    script = tmp_path / "echo_argv.py"
    script.write_text("import json, sys; sys.stdin.read(); print(json.dumps({'result': ' '.join(sys.argv[1:])}))",
                      encoding="utf-8")
    result = tm.run_headless("brief", tmp_path, claude=[sys.executable, str(script)], timeout_s=30,
                             allow=["WebFetch"], deny=["mcp__plugin_everything-claude-code_github"])
    assert "--disallowedTools Bash(git push*)" in result.report
    assert "mcp__plugin_everything-claude-code_github" in result.report.split("--disallowedTools")[1]
    assert "WebFetch" in result.report.split("--allowedTools")[1].split("--disallowedTools")[0]
