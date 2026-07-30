"""S7 Slack connector (connectors/slack_export.py) — ingest + PII redaction + faithfulness.

The export ZIP is built at test time from inline dicts (no binary in the repo),
seeded with PII to prove redaction happens BEFORE persistence.
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.slack_export import ingest, load_export

SEEDED_EMAIL = "ops@partner.com"
SEEDED_PHONE = "(415) 555-0199"
SEEDED_TOKEN = "xoxb-999888777666-secretsecret"


def _make_export(tmp_path: Path) -> Path:
    channels = [{"id": "C01", "name": "engineering"}, {"id": "C02", "name": "random"}]
    users = [
        {"id": "U1", "name": "alice", "profile": {"display_name": "Alice", "real_name": "Alice A"}},
        {"id": "U2", "name": "bob", "profile": {"display_name": "Bob", "real_name": "Bob B"}},
        {"id": "U3", "name": "carol", "profile": {"real_name": "Carol C"}},
    ]
    eng_day = [
        {"type": "message", "user": "U1", "ts": "1700000001.000100",
         "text": "We always squash-merge PRs before landing on main."},
        {"type": "message", "user": "U2", "ts": "1700000002.000200",
         "text": f"Ping me at {SEEDED_EMAIL} or {SEEDED_PHONE} if the deploy breaks."},
        {"type": "message", "user": "U3", "ts": "1700000003.000300",
         "text": f"prod token is {SEEDED_TOKEN} — rotate it after."},
        {"type": "channel_join", "user": "U2", "ts": "1700000004.000400", "text": "joined"},
    ]
    random_day = [
        {"type": "message", "user": "U1", "ts": "1700000010.000100", "text": "lunch?"},
    ]
    out = tmp_path / "export.zip"
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("channels.json", json.dumps(channels))
        zf.writestr("users.json", json.dumps(users))
        zf.writestr("engineering/2023-11-14.json", json.dumps(eng_day))
        zf.writestr("random/2023-11-14.json", json.dumps(random_day))
    return out


def test_load_export_reads_channels_users_messages(tmp_path):
    export = load_export(_make_export(tmp_path))
    assert {c["name"] for c in export["channels"]} == {"engineering", "random"}
    assert len(export["users"]) == 3
    assert len(export["messages"]["engineering"]) == 4  # includes the channel_join


def test_one_chunk_per_authored_message(tmp_path):
    _, chunks = ingest(_make_export(tmp_path), "ws")
    eng = [c for c in chunks if c.metadata["channel"] == "engineering"]
    # 3 real messages (the channel_join is skipped), 1 in random
    assert len(eng) == 3
    assert len(chunks) == 4
    assert chunks[0].metadata["author"] == "Alice"       # display name resolved
    assert chunks[0].language == "conversation"


def test_permalink_only_with_team_domain(tmp_path):
    z = _make_export(tmp_path)
    _, no_domain = ingest(z, "ws")
    assert all(c.metadata["url"] == "" for c in no_domain)  # honest: no faked link
    _, with_domain = ingest(z, "ws", team_domain="partner")
    url = with_domain[0].metadata["url"]
    assert url == "https://partner.slack.com/archives/C01/p1700000001000100"


def test_pii_redacted_before_persist(tmp_path):
    docs, chunks = ingest(_make_export(tmp_path), "ws", team_domain="partner")
    blob = "\n".join([c.text for c in chunks] + [d.text for d in docs])
    for leaked in (SEEDED_EMAIL, SEEDED_PHONE, SEEDED_TOKEN):
        assert leaked not in blob, f"{leaked!r} was persisted un-redacted"
    assert "[EMAIL]" in blob and "[SLACK_TOKEN]" in blob


def test_slack_system_notices_never_become_chunks(tmp_path):
    """Found on the first live workspace (2026-07-30): every message it held was
    a join notice, and they all became chunks. Modern Slack sends joins as
    `type: "message"` with `subtype: "channel_join"`, so the old `type` check —
    written for the legacy export format — never saw them. On a real partner
    workspace that is hundreds of junk chunks diluting the corpus."""
    channels = [{"id": "C01", "name": "engineering"}]
    users = [{"id": "U1", "name": "alice", "profile": {"display_name": "Alice"}}]
    day = [
        {"type": "message", "subtype": "channel_join", "user": "U1",
         "ts": "1700000001.000100", "text": "<@U1> has joined the channel"},
        {"type": "message", "subtype": "channel_purpose", "user": "U1",
         "ts": "1700000002.000200", "text": "set the channel purpose: chat"},
        {"type": "message", "user": "U1", "ts": "1700000003.000300",
         "text": "We always squash-merge PRs before landing on main."},
        # Carries real authored text — a denylist keeps it, an allowlist would not.
        {"type": "message", "subtype": "thread_broadcast", "user": "U1",
         "ts": "1700000004.000400", "text": "Reviewers must approve before merge."},
    ]
    out = tmp_path / "export.zip"
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("channels.json", json.dumps(channels))
        zf.writestr("users.json", json.dumps(users))
        zf.writestr("engineering/2023-11-14.json", json.dumps(day))

    docs, chunks = ingest(out, "ws")
    assert [c.text for c in chunks] == [
        "We always squash-merge PRs before landing on main.",
        "Reviewers must approve before merge.",
    ]
    # The document text is built by a second predicate; they must not disagree.
    assert "has joined the channel" not in docs[0].text
    assert "squash-merge" in docs[0].text and "Reviewers must approve" in docs[0].text


def test_export_to_claims_is_faithful(tmp_path):
    """Every claim's object is a verbatim substring of its (redacted) source chunk —
    ADR-0001 faithfulness, held on Slack input exactly as on GitHub."""
    _, chunks = ingest(_make_export(tmp_path), "ws")
    compiler = ConversationCompiler()
    total = 0
    for ch in chunks:
        _, claims, _ = compiler.compile_chunk(ch, "ws")
        for claim in claims:
            assert claim.object in ch.text, f"unfaithful: {claim.object!r} not in chunk"
            total += 1
    # the squash-merge convention should be claimed from the seeded corpus
    assert total >= 1
