"""Tests for BrainMCPServer — the stdio MCP tool surface over a brain artifact."""
import pytest

from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.relationship_contract import RelationshipContract


@pytest.fixture
def brain(tmp_path):
    brain_dir = tmp_path / "brain"
    entities = [
        EntityContract(id="e1", name="AuthService", kind="Class", repository="backend",
                        document="auth.py", chunk="c1", evidence_id="ev1", metadata={}),
        EntityContract(id="e2", name="UserModel", kind="Class", repository="backend",
                        document="user.py", chunk="c2", evidence_id="ev2", metadata={}),
    ]
    claims = [
        ClaimContract(id="cl1", subject="auth.py", predicate="is_change_hotspot",
                       object="6 commits", confidence=0.8, evidence="ev1",
                       metadata={"human_readable": "auth.py changed in 6 commits — a hotspot.", "source": "git-history"}),
        ClaimContract(id="cl2", subject="backend", predicate="defines", object="AuthService",
                       confidence=0.9, evidence="ev1", metadata={"human_readable": "backend defines AuthService."}),
    ]
    relationships = [
        RelationshipContract(id="r1", source="e1", target="e2", type="uses", evidence_id="ev1", metadata={}),
    ]
    write_artifact(
        brain_dir, workspace_id="ws1", workspace_name="WS", repositories=[],
        entities=entities, claims=claims, relationships=relationships,
        skills={"SKILLS.md": "# Skills\n- [Auth](auth.md)", "auth.md": "# Auth\nHow auth works."},
        decisions={},
    )
    return load_artifact(brain_dir)


def _claim(i, human_readable, confidence=0.85):
    return ClaimContract(id=f"claim-{i}", subject=f"s{i}", predicate="p", object="o",
                          confidence=confidence, evidence="ev",
                          metadata={"human_readable": human_readable, "source": "compiler"})


@pytest.fixture
def compound_question_brain(tmp_path):
    """20-claim brain mirroring a real regression: a short, specific claim
    sharing several terms with a compound question must not be crowded out
    of the top-5 by longer claims that only share incidental function words."""
    brain_dir = tmp_path / "brain"
    claims = [
        _claim(0, "Commits from sync tools must use the commit message pattern "
                  "`vault backup: YYYY-MM-DD HH:MM:SS`."),
        _claim(1, "Running local terminal commands requires explicit human approval before execution."),
        _claim(2, "The platform hierarchy has three tiers: core, extension, and integration layers."),
        _claim(3, "The product roadmap targets a Q3 milestone for the certification pipeline."),
        _claim(4, "The product roadmap requires stakeholder sign-off before any milestone is marked complete."),
        _claim(5, "The architecture defines module boundaries between compiler, distiller, and brain."),
        _claim(6, "Skills are governance artifacts a named human approved."),
        _claim(7, "Faithfulness is the CI gate: a claim's object must be a verbatim substring of its evidence."),
        _claim(8, "The ADR process requires a written decision record before dependent code is merged."),
        _claim(9, "Secrets must not be hardcoded in source code; use environment variables instead."),
        _claim(10, "PRs require code review from a named human before merge."),
        _claim(11, "Deploys require a green CI run before shipping to production."),
        _claim(12, "Data residency is the enterprise trust story for the first partner delivery."),
        _claim(13, "Partner data must not be sent to any third-party LLM API; use local Ollama instead."),
        _claim(14, "Sprints require eval-first execution: evals exist and are baselined before implementation."),
        _claim(15, "OSS adoption requires a permissive license verified in the actual repo at adoption time."),
        _claim(16, "Commits require conventional commit format with a type prefix like feat or fix."),
        _claim(17, "Session hygiene requires one sprint per session, with a fresh session on phase transition."),
        _claim(18, "Governance tracks active violations and produces a composite health score."),
        _claim(19, "The distiller module is a stub until sprint S2 lands the claims-to-skills pipeline."),
    ]
    write_artifact(
        brain_dir, workspace_id="ws1", workspace_name="WS", repositories=[],
        entities=[], claims=claims, relationships=[], skills={}, decisions={},
    )
    return load_artifact(brain_dir)


class TestCompoundQuestionRanking:
    QUESTION = ("What is the required commit message pattern for sync-tool commits, "
                "and what approval is required before running local terminal commands?")

    def test_search_keeps_specific_claim_in_top_5(self, compound_question_brain):
        server = BrainMCPServer(compound_question_brain)
        result = server.call_tool("search", {"query": self.QUESTION, "limit": 5})
        statements = [r["statement"] for r in result["results"]]
        assert any("vault backup" in s for s in statements), statements

    def test_ask_cites_specific_claim_as_evidence(self, compound_question_brain):
        server = BrainMCPServer(compound_question_brain)
        result = server.call_tool("ask", {"question": self.QUESTION})
        assert any("vault backup" in e["statement"] for e in result["evidence"])


class TestTools:
    def test_list_tools_contains_all_tool_groups(self, brain):
        server = BrainMCPServer(brain)
        names = {t["name"] for t in server.list_tools()}
        # Original 4 tools
        assert {"search", "ask", "graph", "skills"}.issubset(names)
        # S6: onboarding context tool
        assert "get_context" in names
        # Sprint 55: governance tools
        assert {"governance.status", "governance.adrs", "governance.drift", "governance.reviews"}.issubset(names)
        # S5: skill drift
        assert "governance.skill_drift" in names
        # Sprint 55: session tools
        assert {"session.create", "session.list", "session.get", "session.messages", "session.add_message", "session.context"}.issubset(names)
        # ADR-0029: multiplayer session tools
        assert {"session.steer", "session.approve", "session.handoff"}.issubset(names)
        assert len(names) == 19

    def test_search_finds_matching_claim(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("search", {"query": "hotspot"})
        assert len(result["results"]) == 1
        assert result["results"][0]["subject"] == "auth.py"

    def test_search_no_match_empty_results(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("search", {"query": "nonexistent-term-xyz"})
        assert result["results"] == []

    def test_ask_synthesizes_answer_with_evidence(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("ask", {"question": "auth hotspot"})
        assert "auth.py" in result["answer"]
        assert result["evidence"]

    def test_ask_no_match_says_so(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("ask", {"question": "zzz-nonexistent"})
        assert "no claims" in result["answer"].lower()
        assert result["evidence"] == []

    def test_graph_returns_entity_and_relationships(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("graph", {"entity": "AuthService"})
        assert len(result["entities"]) == 1
        assert result["entities"][0]["name"] == "AuthService"
        assert len(result["relationships"]) == 1

    def test_skills_lists_files(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("skills", {})
        assert "SKILLS.md" in result["files"]
        assert "auth.md" in result["files"]

    def test_skills_reads_named_file(self, brain):
        server = BrainMCPServer(brain)
        result = server.call_tool("skills", {"name": "auth.md"})
        assert "How auth works" in result["content"]

    def test_skills_rejects_path_traversal(self, brain):
        server = BrainMCPServer(brain)
        with pytest.raises(FileNotFoundError):
            server.call_tool("skills", {"name": "../../../etc/passwd"})

    def test_unknown_tool_raises(self, brain):
        server = BrainMCPServer(brain)
        with pytest.raises(KeyError):
            server.call_tool("nonexistent_tool", {})


@pytest.fixture
def empty_brain(tmp_path):
    """A sealed brain with nothing governable: 0 ADRs, 0 claims, 0 skills."""
    brain_dir = tmp_path / "brain"
    write_artifact(
        brain_dir, workspace_id="ws1", workspace_name="WS", repositories=[],
        entities=[], claims=[], relationships=[], skills={}, decisions={},
    )
    return load_artifact(brain_dir)


class TestGovernanceStatus:
    def test_empty_brain_is_not_graded_A(self, empty_brain):
        """A brain with nothing to govern must not report score 100 / grade A —
        that would signal excellent health by absence of anything to check."""
        server = BrainMCPServer(empty_brain)
        result = server.call_tool("governance.status", {})
        assert result["governable"] is False
        assert result["grade"] == "N/A"
        assert result["score"] is None
        assert result["grade"] != "A"
        assert result["score"] != 100

    def test_populated_brain_is_graded(self, brain):
        """A brain with claims/skills still returns a real score and grade."""
        server = BrainMCPServer(brain)
        result = server.call_tool("governance.status", {})
        assert result["governable"] is True
        assert isinstance(result["score"], int)
        assert result["grade"] in {"A", "B", "C", "D"}


class TestJsonRpcFraming:
    def test_initialize(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({"jsonrpc": "2.0", "method": "initialize", "id": 1})
        assert resp["result"]["protocolVersion"] == "2024-11-05"
        assert resp["id"] == 1

    def test_notification_returns_none(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"})
        assert resp is None

    def test_tools_list(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({"jsonrpc": "2.0", "method": "tools/list", "id": 2})
        # 5 core + 5 governance + 6 session + 3 multiplayer (ADR-0029) = 19
        assert len(resp["result"]["tools"]) == 19

    def test_tools_call_wraps_result_as_text_content(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({
            "jsonrpc": "2.0", "method": "tools/call", "id": 3,
            "params": {"name": "search", "arguments": {"query": "hotspot"}},
        })
        assert resp["result"]["content"][0]["type"] == "text"
        import json
        payload = json.loads(resp["result"]["content"][0]["text"])
        assert payload["results"]

    def test_tools_call_error_becomes_jsonrpc_error(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({
            "jsonrpc": "2.0", "method": "tools/call", "id": 4,
            "params": {"name": "nope", "arguments": {}},
        })
        assert "error" in resp
        assert resp["id"] == 4

    def test_unknown_method(self, brain):
        server = BrainMCPServer(brain)
        resp = server.handle_request({"jsonrpc": "2.0", "method": "bogus/method", "id": 5})
        assert resp["error"]["code"] == -32601
