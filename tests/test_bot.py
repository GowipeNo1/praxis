"""praxis bot — mention detection and fail-closed, evidence-cited replies."""
from praxis.brain import bot
from praxis.brain.artifact import load_artifact, write_artifact
from praxis.brain.mcp_server import BrainMCPServer
from praxis.contracts.claim_contract import ClaimContract


def _brain(tmp_path):
    claims = [
        ClaimContract(id="c1", subject="migrations", predicate="require", object="approval from the DBA",
                      confidence=0.9, evidence="ev1",
                      metadata={"human_readable": "Schema migrations require approval from the DBA before merge.",
                                "evidence_url": "https://example.com/handbook#L12"}),
        ClaimContract(id="c2", subject="deploys", predicate="require", object="a green CI run",
                      confidence=0.9, evidence="ev2",
                      metadata={"human_readable": "Deploys require a green CI run before shipping.",
                                "evidence_url": "https://example.com/handbook#L40"}),
    ]
    brain_dir = tmp_path / "brain"
    write_artifact(brain_dir, workspace_id="ws", workspace_name="WS", repositories=[],
                   entities=[], claims=claims, relationships=[], skills={}, decisions={})
    return BrainMCPServer(load_artifact(brain_dir))


def test_extract_question_strips_the_handle():
    assert bot.extract_question("hey @praxis: who approves migrations?") == "who approves migrations?"
    assert bot.extract_question("@PRAXIS what is our deploy rule") == "what is our deploy rule"
    assert bot.extract_question("no mention here") is None
    assert bot.extract_question("@praxis") is None


def test_find_mentions_skips_seen_and_bots():
    comments = [
        {"id": 1, "body": "@praxis who approves migrations?", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
        {"id": 2, "body": "@praxis already answered", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
        {"id": 3, "body": "@praxis echo", "user": {"login": "praxis[bot]", "type": "Bot"}, "issue_url": "x/7"},
        {"id": 4, "body": "unrelated", "user": {"login": "bob", "type": "User"}, "issue_url": "x/7"},
    ]
    found = bot.find_mentions(comments, "@praxis", seen={2})
    assert [m["id"] for m in found] == [1]
    assert found[0]["question"] == "who approves migrations?"


def test_do_mentions_are_work_everything_else_is_a_question():
    comments = [
        {"id": 1, "body": "@praxis do: add a --json flag to verify", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
        {"id": 2, "body": "@praxis DO :  fix the flaky test", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
        {"id": 3, "body": "@praxis do we require reviews?", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
        {"id": 4, "body": "@praxis do:", "user": {"login": "ann", "type": "User"}, "issue_url": "x/7"},
    ]
    found = {m["id"]: (m["kind"], m["question"]) for m in bot.find_mentions(comments, "@praxis", seen=())}
    assert found[1] == ("do", "add a --json flag to verify")
    assert found[2] == ("do", "fix the flaky test")
    assert found[3] == ("ask", "do we require reviews?")
    assert found[4][0] == "ask"  # an empty task is not work; it gets the honest refusal path


def test_reply_quotes_claim_verbatim_with_permalink(tmp_path):
    server = _brain(tmp_path)
    reply = bot.render("who approves schema migrations?", server.call_tool("ask", {"question": "who approves schema migrations?"}))
    assert "approval from the DBA" in reply
    assert "https://example.com/handbook#L12" in reply
    assert bot.FOOTER in reply
    assert "green CI" not in reply  # only the claims that answer, not the whole corpus


def test_reply_refuses_when_brain_has_nothing(tmp_path):
    server = _brain(tmp_path)
    reply = bot.render("what is our refund policy?", server.call_tool("ask", {"question": "what is our refund policy?"}))
    assert reply == bot.REFUSAL


def test_refusal_never_calls_the_model(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("model must not run without evidence")
    monkeypatch.setattr(bot, "_phrase", boom)
    assert bot.render("anything", {"evidence": []}, model="gemma4:31b") == bot.REFUSAL


def test_model_failure_falls_back_to_cited_block(monkeypatch):
    monkeypatch.setattr(bot, "_phrase", lambda *a, **k: None)
    reply = bot.render("q", {"evidence": [{"statement": "Deploys require a green CI run.", "object": "a green CI run",
                                           "evidence_url": "https://e/x"}]}, model="any")
    assert "summary by a local model" not in reply
    assert "a green CI run" in reply and "https://e/x" in reply
