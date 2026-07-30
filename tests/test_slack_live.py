"""S-K4 gate evals — live Slack workspace ingest, at parity with the export ZIP.

The Gate, verbatim: "live workspace ingest matches export-ZIP ingest
byte-for-byte on the same channel (parity test), consent/DPA flow documented,
redaction unchanged."

The design the parity clause forces, stated rather than implied: there is **one**
ingest path. `fetch_workspace` converts live Web API payloads into an
export-layout ZIP, and `slack_export.ingest` — unchanged — compiles it. So
parity is structural, and this file's job is to prove the *conversion* loses and
invents nothing, not to compare two hand-written ingest implementations.

What is mechanized here and what is not:

  * **Parity** is driven end to end: a hand-built export ZIP and a local fake
    serving the same conversation over Slack's documented Web API shapes must
    produce identical documents and chunks, field for field.
  * **The fetch half** runs against that local stdlib fake. It proves the client
    reads the documented payload layout; it does **not** prove a real Slack app
    installed to a real workspace returns exactly this — that needs a workspace
    owner at a consent screen, and is carried as a founder open item exactly as
    S-K2 and S-K3 carried theirs.
  * **Redaction unchanged** is met by construction (same `ingest`) and asserted
    on the live path anyway, because "by construction" is how a regression hides.
"""
from __future__ import annotations

import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from praxis.connectors import slack_export

SEEDED_EMAIL = "ops@partner.com"
SEEDED_PHONE = "(415) 555-0199"
SEEDED_TOKEN = "xoxb-999888777666-secretsecret"
TEAM_DOMAIN = "partner"

_CHANNELS = [{"id": "C01", "name": "engineering"}, {"id": "C02", "name": "random"}]
_USERS = [
    {"id": "U1", "name": "alice", "profile": {"display_name": "Alice", "real_name": "Alice A"}},
    {"id": "U2", "name": "bob", "profile": {"display_name": "Bob", "real_name": "Bob B"}},
    {"id": "U3", "name": "carol", "profile": {"real_name": "Carol C"}},
]
_HISTORY = {
    "C01": [
        {"type": "message", "user": "U1", "ts": "1700000001.000100",
         "text": "We always squash-merge PRs before landing on main."},
        {"type": "message", "user": "U2", "ts": "1700000002.000200",
         "text": f"Ping me at {SEEDED_EMAIL} or {SEEDED_PHONE} if the deploy breaks."},
        {"type": "message", "user": "U3", "ts": "1700000003.000300",
         "text": f"prod token is {SEEDED_TOKEN} — rotate it after."},
        {"type": "message", "subtype": "channel_join", "user": "U2",
         "ts": "1700000004.000400", "text": "joined"},
    ],
    "C02": [
        {"type": "message", "user": "U1", "ts": "1700000010.000100", "text": "lunch?"},
    ],
}


def _make_export(tmp_path: Path) -> Path:
    """The v0 input: a workspace export ZIP, in Slack's documented export layout."""
    out = tmp_path / "export.zip"
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("channels.json", json.dumps(_CHANNELS))
        zf.writestr("users.json", json.dumps(_USERS))
        zf.writestr("engineering/2023-11-14.json", json.dumps(_HISTORY["C01"]))
        zf.writestr("random/2023-11-14.json", json.dumps(_HISTORY["C02"]))
    return out


# ── a local fake speaking Slack's documented Web API shapes ─────────────────────


class _FakeSlack:
    """Serves the four methods `fetch_workspace` calls.

    Two documented behaviours are reproduced deliberately because they are what a
    naive client gets wrong: `conversations.history` returns **newest first**, and
    every method answers 200 with `{"ok": false, "error": ...}` rather than an
    HTTP error code.
    """

    def __init__(self, *, bad_channel_name: str | None = None,
                 not_in_channel: tuple[str, ...] = ()):
        self.bearer_tokens: list[str] = []
        self.paths: list[str] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                outer.bearer_tokens.append(self.headers.get("Authorization"))
                outer.paths.append(self.path)
                path, _, query = self.path.partition("?")
                params = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
                if path == "/api/auth.test":
                    return self._json({"ok": True, "url": f"https://{TEAM_DOMAIN}.slack.com/",
                                       "team": "Partner", "team_id": "T01"})
                if path == "/api/conversations.list":
                    channels = [dict(c) for c in _CHANNELS]
                    if bad_channel_name is not None:
                        channels[0]["name"] = bad_channel_name
                    return self._json({"ok": True, "channels": channels,
                                       "response_metadata": {"next_cursor": ""}})
                if path == "/api/users.list":
                    return self._json({"ok": True, "members": _USERS,
                                       "response_metadata": {"next_cursor": ""}})
                if path == "/api/conversations.history":
                    channel_id = params.get("channel", "")
                    if channel_id in not_in_channel:
                        return self._json({"ok": False, "error": "not_in_channel"})
                    msgs = _HISTORY.get(channel_id, [])
                    return self._json({"ok": True, "messages": list(reversed(msgs)),
                                       "has_more": False,
                                       "response_metadata": {"next_cursor": ""}})
                return self._json({"ok": False, "error": "unknown_method"})

            def _json(self, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    @property
    def api_base(self) -> str:
        host, port = self.httpd.server_address[0], self.httpd.server_address[1]
        return f"http://{host}:{port}/api"

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def fake_slack():
    api = _FakeSlack()
    yield api
    api.close()


# ── the Gate's first clause: parity ─────────────────────────────────────────────


def _fields(contract) -> dict:
    return {k: v for k, v in vars(contract).items()}


def test_live_ingest_matches_export_ingest_field_for_field(tmp_path, fake_slack):
    """THE gate test. Same conversation, two acquisition paths, one ingest."""
    live_zip = slack_export.fetch_workspace(
        tmp_path / "live.zip", token="xoxb-TEST", api_base=fake_slack.api_base)

    export_docs, export_chunks = slack_export.ingest(
        _make_export(tmp_path), "ws", team_domain=TEAM_DOMAIN)
    live_docs, live_chunks = slack_export.ingest(
        live_zip, "ws", team_domain=TEAM_DOMAIN)

    assert live_chunks, "the live path produced no chunks — parity would be vacuous"
    assert [_fields(d) for d in live_docs] == [_fields(d) for d in export_docs]
    assert [_fields(c) for c in live_chunks] == [_fields(c) for c in export_chunks]


def test_live_history_is_written_oldest_first(tmp_path, fake_slack):
    """`conversations.history` returns newest-first; an export is oldest-first.
    Getting this wrong reverses every chunk index and silently breaks parity."""
    live_zip = slack_export.fetch_workspace(
        tmp_path / "live.zip", token="xoxb-TEST", api_base=fake_slack.api_base)
    _, chunks = slack_export.ingest(live_zip, "ws")
    eng = [c for c in chunks if c.metadata["channel"] == "engineering"]
    assert [c.metadata["created_at"] for c in eng] == sorted(
        c.metadata["created_at"] for c in eng)
    assert eng[0].text.startswith("We always squash-merge")


def test_team_domain_is_read_from_the_workspace_not_typed(tmp_path, fake_slack):
    """`auth.test` reports the workspace's own domain, so a live fetch records it
    and permalinks cannot point at a workspace this token was not granted."""
    live_zip = slack_export.fetch_workspace(
        tmp_path / "live.zip", token="xoxb-TEST", api_base=fake_slack.api_base)
    assert slack_export.read_team_domain(live_zip) == TEAM_DOMAIN
    _, chunks = slack_export.ingest(
        live_zip, "ws", team_domain=slack_export.read_team_domain(live_zip))
    assert chunks[0].metadata["url"] == (
        f"https://{TEAM_DOMAIN}.slack.com/archives/C01/p1700000001000100")


# ── the Gate's third clause: redaction unchanged ────────────────────────────────


def test_pii_is_redacted_before_persistence_on_the_live_path(tmp_path, fake_slack):
    import hashlib

    live_zip = slack_export.fetch_workspace(
        tmp_path / "live.zip", token="xoxb-TEST", api_base=fake_slack.api_base)
    docs, chunks = slack_export.ingest(live_zip, "ws", team_domain=TEAM_DOMAIN)
    blob = "\n".join([c.text for c in chunks] + [d.text for d in docs])
    for leaked in (SEEDED_EMAIL, SEEDED_PHONE, SEEDED_TOKEN):
        assert leaked not in blob, f"{leaked!r} was persisted un-redacted"
    assert "[EMAIL]" in blob and "[SLACK_TOKEN]" in blob
    for chunk in chunks:
        assert chunk.checksum == hashlib.sha256(chunk.text.encode("utf-8")).hexdigest()


# ── the Gate's second clause: consent/DPA flow documented ───────────────────────


def test_consent_and_dpa_flow_is_documented():
    """A connector that reaches a partner's private workspace ships with the
    install + data-handling record, or it does not ship."""
    doc = Path(__file__).resolve().parents[1] / "docs" / "connectors" / "slack-app.md"
    assert doc.exists(), f"missing {doc}"
    text = doc.read_text(encoding="utf-8")
    for required in ("channels:history", "channels:read", "users:read",
                     "DPA", "SLACK_TOKEN", "revoke"):
        assert required in text, f"{required!r} not documented in slack-app.md"


# ── failure modes: a Slack API that says no, and a workspace that lies ──────────


def test_a_slack_error_payload_raises_rather_than_yielding_an_empty_workspace(tmp_path):
    """Slack answers 200 with `{"ok": false}`. Read as success, that is a silent
    empty brain — the worst possible failure for a compiler."""
    with pytest.raises(slack_export.SlackError, match="invalid_auth"):
        slack_export._api_get("https://slack.invalid/api/auth.test", "T",
                              _get=lambda *a, **k: {"ok": False, "error": "invalid_auth"})


def test_a_traversing_channel_name_is_refused_not_written(tmp_path):
    """The channel name becomes a directory inside the ZIP. `zipfile` will happily
    write `../../evil.json`, and extraction elsewhere would escape the archive."""
    with pytest.raises(slack_export.SlackError):
        slack_export._safe_channel_name({"id": "C01", "name": "../../evil"})
    with pytest.raises(slack_export.SlackError):
        slack_export._safe_channel_name({"id": "C01", "name": ""})
    assert slack_export._safe_channel_name({"id": "C01", "name": "eng-team_1"}) == "eng-team_1"


def test_an_oversized_response_is_refused_rather_than_buffered(monkeypatch):
    """`timeout` caps latency, not payload size — same rule as the Confluence fetch."""
    monkeypatch.setattr(slack_export, "MAX_RESPONSE_BYTES", 16)

    class _Resp:
        def read(self, size=-1):
            return b"x" * 64

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(slack_export.urllib.request, "urlopen", lambda *a, **k: _Resp())
    with pytest.raises(slack_export.SlackError, match="exceeds"):
        slack_export._http_get("https://slack.invalid/api/auth.test", "TOKEN")


# ── reachability + boundary ─────────────────────────────────────────────────────


def test_slack_fetch_is_reachable_from_the_cli(tmp_path, fake_slack, monkeypatch):
    """S-P2's bar: a capability that ships is a capability a user can invoke."""
    from typer.testing import CliRunner

    from praxis.app import app

    monkeypatch.setenv("SLACK_TOKEN", "xoxb-TEST")
    # The API host is resolved inside `fetch_workspace` precisely so it cannot be
    # a CLI flag — a flag there would let a pasted command redirect the token.
    monkeypatch.setattr(slack_export, "SLACK_API", fake_slack.api_base)
    out = tmp_path / "cli.zip"
    result = CliRunner().invoke(app, ["slack", "fetch", "--out", str(out)])
    assert result.exit_code == 0, f"{result.output}\n{result.exception}"
    assert out.exists()
    _, chunks = slack_export.ingest(out, "ws")
    assert chunks


# ── first-real-run regressions (2026-07-30, found by a founder against a live
#    workspace — the exact class of bug the local fake could not surface) ────────


def test_a_channel_the_bot_is_not_in_is_skipped_and_named_not_fatal(tmp_path):
    """A workspace has public channels the bot was never invited to, and that is
    the normal state. Aborting the whole fetch on the first one would mean
    inviting the bot to every channel in the org — but a skip must be RECORDED,
    never silent, or a partial corpus passes for a whole one."""
    api = _FakeSlack(not_in_channel=("C02",))
    try:
        out = slack_export.fetch_workspace(
            tmp_path / "live.zip", token="xoxb-TEST", api_base=api.api_base)
    finally:
        api.close()
    meta = slack_export.read_fetch_meta(out)
    assert meta["skipped_not_in_channel"] == ["random"], meta
    assert meta["channel_count"] == 1
    _, chunks = slack_export.ingest(out, "ws")
    assert {c.metadata["channel"] for c in chunks} == {"engineering"}


def test_a_failed_fetch_leaves_no_zip_for_build_to_compile(tmp_path):
    """The bug the first live run found: the fetch died mid-loop, the partial ZIP
    (channels.json + users.json, no messages) stayed on disk, and `build` turned
    it into a valid, empty, sealed brain and reported success. A fetch that does
    not finish must leave nothing behind."""
    api = _FakeSlack(not_in_channel=("C01", "C02"))
    out = tmp_path / "live.zip"
    try:
        with pytest.raises(slack_export.SlackError, match="not a member"):
            slack_export.fetch_workspace(out, token="xoxb-TEST", api_base=api.api_base)
    finally:
        api.close()
    assert not out.exists(), "a failed fetch left a ZIP that build would compile"
    assert not list(tmp_path.glob("*.part")), "partial ZIP left behind"


def test_a_non_membership_slack_error_still_aborts(tmp_path, fake_slack, monkeypatch):
    """Skipping is scoped to membership. A bad token or a missing scope is a
    broken fetch, not a channel to step over."""
    real_get = slack_export._http_get  # capture before patching, or _refuse recurses

    def _refuse(url, token, *a, **k):
        if "conversations.history" in url:
            return {"ok": False, "error": "missing_scope"}
        return real_get(url, token)

    monkeypatch.setattr(slack_export, "_http_get", _refuse)
    with pytest.raises(slack_export.SlackError, match="missing_scope"):
        slack_export.fetch_workspace(tmp_path / "live.zip", token="xoxb-TEST",
                                     api_base=fake_slack.api_base)


def test_connector_never_imports_the_cloud():
    """Structural guard: a partner's private Slack content has no path to the gateway."""
    import ast

    tree = ast.parse(Path(slack_export.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not [m for m in imported if m.startswith("praxis.cloud")], imported
