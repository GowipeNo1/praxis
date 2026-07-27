"""S-K2 gate evals — provider-agnostic OAuth core (ADR-0011, generalized).

ADR-0011's six eval-first gates, re-run against `connectors/oauth_core.py` with
**two** provider profiles substituted (Google and Atlassian — the latter is what
S-K3's Confluence connector will actually use). Every flow test is parameterized
over both, so a Google-shaped implementation with extra parameters fails here.

  1. PKCE round-trip     — S256 verifier/challenge accepted by a token endpoint;
                           a wrong verifier is rejected
  2. state / CSRF        — tampered or missing state aborts BEFORE token exchange
  3. loopback guards     — binds 127.0.0.1 only; a second callback is refused
  4. token file 0600     — private write; world-readable fails
  5. revocation          — logout revokes at the provider (a later refresh gets
                           invalid_grant), not just a local delete
  6. no provider data to the cloud — no token appears in the push payload

The token endpoint under test is a local stdlib fake that implements RFC 6749 +
RFC 7636 server-side (it recomputes the S256 challenge and compares). It proves
our client speaks the protocol correctly; it does NOT prove Google or Atlassian
accept our registered client — that needs a registered client id and a browser
consent, which is human-gated and recorded as such in the sprint notes.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from praxis.connectors import oauth_core
from praxis.connectors.oauth_core import (
    ATLASSIAN,
    GOOGLE,
    OAuthError,
    Provider,
)

CLIENT_ID = "praxis-public-client.apps.example.com"


# ── a real-enough OAuth provider, local, stdlib ─────────────────────────────────


class _FakeProvider:
    """Implements the token + revoke endpoints for real: verifies the PKCE
    challenge, the redirect_uri, the grant type, and honours revocation."""

    def __init__(self, token_path: str, revoke_path: str):
        self.token_path = token_path
        self.revoke_path = revoke_path
        self.codes: dict[str, dict] = {}
        self.revoked: set[str] = set()
        self.token_calls: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # keep pytest output clean
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                form = {k: v[0] for k, v in urllib.parse.parse_qs(body.decode()).items()}
                if self.path == outer.token_path:
                    outer.token_calls.append(form)
                    return self._reply(*outer._token(form))
                if self.path == outer.revoke_path:
                    outer.revoked.add(form.get("token", ""))
                    return self._reply(200, {"ok": True})
                self._reply(404, {"error": "no_such_endpoint"})

            def _reply(self, status, payload):
                raw = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.httpd = HTTPServer(("127.0.0.1", 0), Handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_port}"
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

    def _token(self, form):
        if form.get("grant_type") == "refresh_token":
            rt = form.get("refresh_token", "")
            if rt in self.revoked:
                return 400, {"error": "invalid_grant"}
            return 200, {"access_token": "at-refreshed", "refresh_token": rt, "expires_in": 3600}
        issued = self.codes.get(form.get("code", ""))
        if issued is None:
            return 400, {"error": "invalid_grant"}
        verifier = form.get("code_verifier", "")
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        if challenge != issued["challenge"]:
            return 400, {"error": "invalid_grant", "error_description": "PKCE mismatch"}
        if form.get("redirect_uri") != issued["redirect_uri"]:
            return 400, {"error": "invalid_grant", "error_description": "redirect mismatch"}
        return 200, {"access_token": "at-1", "refresh_token": "rt-1", "expires_in": 3600}

    def authorize(self, challenge: str, redirect_uri: str) -> str:
        """What the consent screen would do: hand back a code bound to the challenge."""
        code = f"code-{len(self.codes)}"
        self.codes[code] = {"challenge": challenge, "redirect_uri": redirect_uri}
        return code

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def fake():
    f = _FakeProvider("/oauth/token", "/oauth/revoke")
    yield f
    f.close()


# Scopes come from the CONNECTOR, never from the provider constant (ADR-0011 §
# security: narrowest scopes per product, not requested speculatively). These are
# what S-K3's Confluence connector and a future Drive connector would each ask for.
CONNECTOR_SCOPES = {
    "google": ("https://www.googleapis.com/auth/drive.readonly",),
    "atlassian": ("read:confluence-content.all", "offline_access"),
}


def _profile(real: Provider, fake: _FakeProvider, scopes) -> Provider:
    """The real provider's shape (extra params, endpoint PATHS) pointed at the
    local fake. Paths differ per provider, so a hardcoded Google path fails."""
    return Provider(
        name=real.name,
        client_id=CLIENT_ID,
        authorize_url=fake.base + urllib.parse.urlsplit(real.authorize_url).path,
        token_url=fake.base + fake.token_path,
        revoke_url=fake.base + fake.revoke_path,
        scopes=scopes,
        extra_authorize_params=real.extra_authorize_params,
    )


PROFILES = ["google", "atlassian"]


@pytest.fixture(params=PROFILES)
def provider(request, fake):
    real = {"google": GOOGLE, "atlassian": ATLASSIAN}[request.param]
    return _profile(real, fake, CONNECTOR_SCOPES[request.param])


def _callback(redirect_uri: str, **params) -> int:
    """Drive the loopback the way the browser would. Returns the HTTP status."""
    url = redirect_uri + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status
    except urllib.error.HTTPError as exc:  # type: ignore[attr-defined]
        return exc.code


# ── 1. PKCE round-trip ──────────────────────────────────────────────────────────


def test_pkce_challenge_is_s256_of_the_verifier():
    verifier, challenge = oauth_core.make_pkce()
    expected = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=")
    assert challenge == expected.decode()
    assert 43 <= len(verifier) <= 128  # RFC 7636 §4.1
    assert "=" not in challenge and "+" not in challenge and "/" not in challenge


def test_pkce_verifier_is_fresh_per_call():
    assert oauth_core.make_pkce()[0] != oauth_core.make_pkce()[0]


def test_pkce_round_trips_against_the_token_endpoint(provider, fake):
    verifier, challenge = oauth_core.make_pkce()
    redirect_uri = "http://127.0.0.1:9/callback"
    code = fake.authorize(challenge, redirect_uri)
    tokens = oauth_core.exchange_code(provider, code, verifier, redirect_uri)
    assert tokens["access_token"] == "at-1"
    sent = fake.token_calls[-1]
    assert sent["code_verifier"] == verifier
    assert sent["client_id"] == CLIENT_ID
    assert "client_secret" not in sent  # public client, RFC 8252


def test_wrong_verifier_is_rejected(provider, fake):
    _, challenge = oauth_core.make_pkce()
    redirect_uri = "http://127.0.0.1:9/callback"
    code = fake.authorize(challenge, redirect_uri)
    other_verifier, _ = oauth_core.make_pkce()
    with pytest.raises(OAuthError):
        oauth_core.exchange_code(provider, code, other_verifier, redirect_uri)


def test_authorize_url_carries_s256_and_the_providers_own_scopes(provider):
    _, challenge = oauth_core.make_pkce()
    url = oauth_core.build_authorize_url(
        provider, redirect_uri="http://127.0.0.1:9/callback", state="st", challenge=challenge
    )
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
    assert q["code_challenge_method"] == ["S256"]
    assert q["code_challenge"] == [challenge]
    assert q["response_type"] == ["code"]
    assert q["state"] == ["st"]
    assert q["scope"][0] == " ".join(provider.scopes)
    for key, value in provider.extra_authorize_params.items():
        assert q[key] == [value]


# ── 2. state / CSRF ─────────────────────────────────────────────────────────────


def test_tampered_state_aborts_before_token_exchange(provider, fake):
    receiver = oauth_core.LoopbackReceiver("the-real-state")
    try:
        assert _callback(receiver.redirect_uri, code="stolen", state="attacker") == 400
        with pytest.raises(OAuthError):
            receiver.wait_for_code(timeout=0.5)
    finally:
        receiver.close()
    assert fake.token_calls == []  # nothing was exchanged


def test_missing_state_aborts(provider, fake):
    receiver = oauth_core.LoopbackReceiver("the-real-state")
    try:
        assert _callback(receiver.redirect_uri, code="stolen") == 400
        with pytest.raises(OAuthError):
            receiver.wait_for_code(timeout=0.5)
    finally:
        receiver.close()
    assert fake.token_calls == []


def test_provider_error_response_aborts(fake):
    receiver = oauth_core.LoopbackReceiver("st")
    try:
        _callback(receiver.redirect_uri, error="access_denied", state="st")
        with pytest.raises(OAuthError, match="access_denied"):
            receiver.wait_for_code(timeout=0.5)
    finally:
        receiver.close()
    assert fake.token_calls == []


# ── 3. loopback guards ──────────────────────────────────────────────────────────


def test_loopback_binds_localhost_only():
    receiver = oauth_core.LoopbackReceiver("st")
    try:
        assert receiver.address[0] == "127.0.0.1"
        assert receiver.redirect_uri.startswith("http://127.0.0.1:")
    finally:
        receiver.close()


def test_second_callback_is_refused_replay():
    receiver = oauth_core.LoopbackReceiver("st")
    try:
        assert _callback(receiver.redirect_uri, code="c1", state="st") == 200
        assert receiver.wait_for_code(timeout=0.5) == "c1"
        assert _callback(receiver.redirect_uri, code="c2", state="st") == 400
        assert receiver.wait_for_code(timeout=0.5) == "c1"  # unchanged
    finally:
        receiver.close()


def test_callback_never_echoes_the_code_back_to_the_browser():
    receiver = oauth_core.LoopbackReceiver("st")
    try:
        url = receiver.redirect_uri + "?" + urllib.parse.urlencode({"code": "s3cr3t", "state": "st"})
        with urllib.request.urlopen(url, timeout=5) as r:
            body = r.read().decode()
        assert "s3cr3t" not in body
    finally:
        receiver.close()


# ── 4. token file mode ──────────────────────────────────────────────────────────


def test_tokens_round_trip_through_the_store(tmp_path):
    oauth_core.save_tokens(GOOGLE, {"access_token": "at", "refresh_token": "rt"}, config_dir=tmp_path)
    assert oauth_core.load_tokens(GOOGLE, config_dir=tmp_path)["refresh_token"] == "rt"


def test_token_path_is_per_provider(tmp_path):
    assert oauth_core.token_path(GOOGLE, config_dir=tmp_path).name == "google.json"
    assert oauth_core.token_path(ATLASSIAN, config_dir=tmp_path).name == "atlassian.json"


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits; Windows ceiling recorded in ADR-0011")
def test_token_file_is_not_group_or_world_readable(tmp_path):
    oauth_core.save_tokens(GOOGLE, {"refresh_token": "rt"}, config_dir=tmp_path)
    mode = stat.S_IMODE(oauth_core.token_path(GOOGLE, config_dir=tmp_path).stat().st_mode)
    assert mode & 0o077 == 0, f"token file is {oct(mode)}, must be 0600"


def test_a_pre_existing_world_readable_file_is_tightened_on_write(tmp_path):
    """Covers the case the mode test cannot see on Windows: the write path must
    re-assert private permissions, never inherit whatever was already there."""
    path = oauth_core.token_path(GOOGLE, config_dir=tmp_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}", encoding="utf-8")
    os.chmod(path, 0o666)
    chmods: list[int] = []
    real_chmod = os.chmod

    def spy(p, mode, *a, **kw):
        chmods.append(mode)
        return real_chmod(p, mode, *a, **kw)

    oauth_core.os.chmod = spy  # type: ignore[attr-defined]
    try:
        oauth_core.save_tokens(GOOGLE, {"refresh_token": "rt"}, config_dir=tmp_path)
    finally:
        oauth_core.os.chmod = real_chmod  # type: ignore[attr-defined]
    assert 0o600 in chmods


# ── 5. revocation ───────────────────────────────────────────────────────────────


def test_logout_revokes_at_the_provider_then_refresh_fails(provider, fake, tmp_path):
    verifier, challenge = oauth_core.make_pkce()
    redirect_uri = "http://127.0.0.1:9/callback"
    code = fake.authorize(challenge, redirect_uri)
    tokens = oauth_core.exchange_code(provider, code, verifier, redirect_uri)
    oauth_core.save_tokens(provider, tokens, config_dir=tmp_path)

    # refresh works before logout
    assert oauth_core.refresh(provider, tokens["refresh_token"])["access_token"] == "at-refreshed"

    oauth_core.logout(provider, config_dir=tmp_path)

    assert "rt-1" in fake.revoked
    assert not oauth_core.token_path(provider, config_dir=tmp_path).exists()
    with pytest.raises(OAuthError, match="invalid_grant"):
        oauth_core.refresh(provider, "rt-1")


def test_logout_without_a_revoke_endpoint_clears_locally_and_says_so(fake, tmp_path):
    """Atlassian publishes no OAuth 2.0 (3LO) revocation endpoint. That must be an
    explicit, reported outcome — not a silent no-op that looks like revocation."""
    no_revoke = Provider(
        name="atlassian", client_id=CLIENT_ID,
        authorize_url=fake.base + "/authorize", token_url=fake.base + fake.token_path,
        revoke_url=None, scopes=("read:confluence-content.all",), extra_authorize_params={},
    )
    oauth_core.save_tokens(no_revoke, {"refresh_token": "rt-1"}, config_dir=tmp_path)
    result = oauth_core.logout(no_revoke, config_dir=tmp_path)
    assert result["revoked_at_provider"] is False
    assert not oauth_core.token_path(no_revoke, config_dir=tmp_path).exists()


def test_logout_still_clears_the_local_token_when_revocation_fails(fake, tmp_path):
    """Security review #1 (HIGH): someone runs logout precisely to get a live
    credential off the disk. If the revoke call raises — offline, provider down,
    endpoint moved — the local delete must still happen, and the report must say
    revocation did not occur rather than hiding the failure."""
    unreachable = Provider(
        name="google", client_id=CLIENT_ID,
        authorize_url=fake.base + "/authorize", token_url=fake.base + fake.token_path,
        revoke_url=fake.base + "/no-such-revoke-endpoint", scopes=(), extra_authorize_params={},
    )
    oauth_core.save_tokens(unreachable, {"refresh_token": "rt-1"}, config_dir=tmp_path)
    result = oauth_core.logout(unreachable, config_dir=tmp_path)
    assert result["revoked_at_provider"] is False
    assert result["revoke_error"]
    assert not oauth_core.token_path(unreachable, config_dir=tmp_path).exists()


def test_logout_does_not_claim_to_have_removed_a_file_that_was_not_there(tmp_path):
    """Security review #5 (LOW) — honesty gate: 'removed' must mean removed."""
    assert oauth_core.logout(GOOGLE, config_dir=tmp_path)["local_token_removed"] is False


def test_an_unrelated_local_request_does_not_consume_the_callback():
    """Security review #2 (MEDIUM): the handler answered ANY path, so a browser
    prefetch, a favicon probe or a co-resident scanner hitting the ephemeral port
    first would set the single-use guard and permanently block the real redirect."""
    receiver = oauth_core.LoopbackReceiver("st")
    try:
        host, port = receiver.address
        assert _callback(f"http://{host}:{port}/favicon.ico") == 404
        assert _callback(f"http://{host}:{port}/") == 404
        # the real redirect still works afterwards
        assert _callback(receiver.redirect_uri, code="c1", state="st") == 200
        assert receiver.wait_for_code(timeout=0.5) == "c1"
    finally:
        receiver.close()


def test_token_write_refuses_to_follow_a_planted_tmp_symlink(tmp_path):
    """Security review #3 (MEDIUM): the temp path is deterministic, so a plantable
    symlink there would redirect the token write (and the 0600 chmod) onto an
    attacker-chosen file. Creating it exclusively means a symlink makes the write
    fail rather than succeed somewhere else."""
    target = tmp_path / "victim.txt"
    target.write_text("original", encoding="utf-8")
    tmp_link = oauth_core.token_path(GOOGLE, config_dir=tmp_path).with_suffix(".json.tmp")
    tmp_link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(target, tmp_link)
    except (OSError, NotImplementedError, AttributeError):
        pytest.skip("symlink creation not permitted on this platform/account")
    # Either outcome is acceptable — a stale tmp is cleared and the write lands on
    # the real path, or an attacker re-plants and O_EXCL refuses. What must NEVER
    # happen is the token landing in (and chmod'ing) the symlink target.
    try:
        oauth_core.save_tokens(GOOGLE, {"refresh_token": "rt"}, config_dir=tmp_path)
    except OSError:
        pass
    assert target.read_text(encoding="utf-8") == "original"
    assert not tmp_link.is_symlink()


def test_real_provider_constants_are_https_and_scope_free():
    """ADR-0011 §security: scopes are chosen per connector, not baked in here —
    a constant shipping standing scopes would request them speculatively."""
    for p in (GOOGLE, ATLASSIAN):
        assert p.authorize_url.startswith("https://")
        assert p.token_url.startswith("https://")
        assert p.revoke_url is None or p.revoke_url.startswith("https://")
        assert p.scopes == (), f"{p.name} must not ship standing scopes"
    assert GOOGLE.token_url != ATLASSIAN.token_url
    narrowed = GOOGLE.with_scopes("https://www.googleapis.com/auth/drive.readonly")
    assert narrowed.scopes and GOOGLE.scopes == ()  # immutable, no shared mutation


def test_authorize_url_omits_scope_when_none_are_chosen(fake):
    url = oauth_core.build_authorize_url(
        _profile(GOOGLE, fake, ()), redirect_uri="http://127.0.0.1:9/cb",
        state="st", challenge="ch",
    )
    assert "scope=" not in url


# ── 6. no provider data crosses the cloud boundary ──────────────────────────────


def test_token_store_lives_outside_any_pushable_brain(tmp_path, monkeypatch):
    """The push payload is built from the brain dir; the token store must not be
    inside it, and must not appear in a packed artifact."""
    from praxis.cloud import client as cloud_client

    home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", staticmethod(lambda: home))
    oauth_core.save_tokens(GOOGLE, {"refresh_token": "SECRET-RT"})
    token_file = oauth_core.token_path(GOOGLE)
    assert token_file.is_relative_to(home / ".praxis")

    brain = tmp_path / "brain"
    brain.mkdir()
    (brain / "manifest.json").write_text(json.dumps({"brainHash": "x"}), encoding="utf-8")
    (brain / "claims.jsonl").write_text('{"id":"c1"}\n', encoding="utf-8")
    assert not token_file.is_relative_to(brain)

    payload = cloud_client.pack_dir(brain)
    assert b"SECRET-RT" not in payload
    assert b"google.json" not in payload


def test_oauth_core_never_imports_the_cloud_client():
    """Structural guard: the OAuth core has no path to the gateway at all, so no
    future edit can accidentally ship a provider token cloudward."""
    import ast

    tree = ast.parse(Path(oauth_core.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not [m for m in imported if m.startswith("praxis.cloud")], imported
    # …and nothing else from praxis either: the core is pure stdlib.
    assert not [m for m in imported if m.startswith("praxis")], imported
