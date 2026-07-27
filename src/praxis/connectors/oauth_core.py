"""Provider-agnostic OAuth 2.0 client core for connector auth (ADR-0011, S-K2).

One audited implementation every OAuth-requiring connector reuses, instead of a
copy per provider. Public client + PKCE (RFC 8252 / RFC 7636), local loopback
redirect, stdlib only — no `google-auth-oauthlib`, no `requests`, no OAuth SDK
(reuse ladder rung 3, the same discipline `cloud/auth.py` records for itself:
"stdlib hmac/hashlib, no PyJWT").

A `Provider` is pure data: the two-or-three URLs, the client id, the scopes, and
whatever extra authorize params that provider insists on. Nothing else in this
module knows which provider it is talking to, which is what makes S-K2's gate
(run every eval a second time with another provider substituted) meaningful
rather than decorative.

Scopes are deliberately NOT baked into the provider constants — ADR-0011 §
security: "narrowest scopes requested per product, decided per-connector when
that connector is built, not requested speculatively here". Use
`GOOGLE.with_scopes(...)` at the connector's call site.

Stays entirely inside ADR-0006: the dance and every subsequent fetch happen on
the user's machine, tokens live in `~/.praxis/<provider>.json`, and this module
imports nothing from `praxis.cloud` — the gateway never sees a provider token.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass, field, replace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict, Optional, Tuple

DEFAULT_TIMEOUT = 300  # seconds a human has to finish the consent screen


class OAuthError(Exception):
    """Any failure in the dance: bad state, provider error, refused exchange."""


# ── providers ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Provider:
    name: str
    client_id: str
    authorize_url: str
    token_url: str
    revoke_url: Optional[str] = None
    scopes: Tuple[str, ...] = ()
    extra_authorize_params: Dict[str, str] = field(default_factory=dict)

    def with_scopes(self, *scopes: str) -> "Provider":
        return replace(self, scopes=tuple(scopes))

    def for_client(self, client_id: str) -> "Provider":
        return replace(self, client_id=client_id)


# Endpoint facts only. `client_id` is filled in at registration time (a public
# client id is not a secret, but it is also not something to invent in source).
GOOGLE = Provider(
    name="google",
    client_id="",
    authorize_url="https://accounts.google.com/o/oauth2/v2/auth",
    token_url="https://oauth2.googleapis.com/token",
    revoke_url="https://oauth2.googleapis.com/revoke",
    extra_authorize_params={"access_type": "offline", "prompt": "consent"},
)

# Atlassian (Confluence, S-K3) publishes no OAuth 2.0 (3LO) revocation endpoint —
# `revoke_url=None` is a recorded fact about the provider, and `logout` reports
# `revoked_at_provider: False` rather than pretending the token is dead.
ATLASSIAN = Provider(
    name="atlassian",
    client_id="",
    authorize_url="https://auth.atlassian.com/authorize",
    token_url="https://auth.atlassian.com/oauth/token",
    revoke_url=None,
    extra_authorize_params={"audience": "api.atlassian.com", "prompt": "consent"},
)


# ── PKCE ────────────────────────────────────────────────────────────────────────


def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def make_pkce() -> Tuple[str, str]:
    """(verifier, challenge) per RFC 7636 §4.1-4.2. S256 only — a public client
    without a verified challenge is exactly the code-interception hole PKCE exists
    to close, so `plain` is not offered."""
    verifier = _b64u(secrets.token_bytes(64))  # 86 chars, inside the 43..128 range
    return verifier, _b64u(hashlib.sha256(verifier.encode("ascii")).digest())


def make_state() -> str:
    return secrets.token_urlsafe(32)


def build_authorize_url(provider: Provider, *, redirect_uri: str, state: str,
                        challenge: str) -> str:
    params = {
        "client_id": provider.client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        **provider.extra_authorize_params,
    }
    if provider.scopes:
        params["scope"] = " ".join(provider.scopes)
    return provider.authorize_url + "?" + urllib.parse.urlencode(params)


# ── loopback redirect receiver ──────────────────────────────────────────────────


_CALLBACK_PATH = "/callback"

_DONE_PAGE = (
    b"<!doctype html><meta charset=utf-8><title>praxis</title>"
    b"<p>Authorized. You can close this window and return to your terminal.</p>"
)
_FAIL_PAGE = b"<!doctype html><meta charset=utf-8><p>Authorization failed. Return to your terminal.</p>"


class LoopbackReceiver:
    """Single-use `127.0.0.1` listener that captures the authorization code.

    Three guards, all of them in the handler rather than the caller so no future
    call site can forget one: bind is localhost-only (a LAN peer cannot receive
    the redirect); `state` is compared before the code is accepted (CSRF); and a
    second callback is refused (replay) instead of overwriting the first.
    """

    def __init__(self, expected_state: str, *, host: str = "127.0.0.1", port: int = 0):
        self._expected_state = expected_state
        self._code: Optional[str] = None
        self._error: Optional[str] = None
        self._done = threading.Event()
        self._httpd = HTTPServer((host, port), self._handler_class())
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    # -- properties ------------------------------------------------------------
    @property
    def address(self) -> Tuple[str, int]:
        return self._httpd.server_address[0], self._httpd.server_address[1]

    @property
    def redirect_uri(self) -> str:
        host, port = self.address
        return f"http://{host}:{port}{_CALLBACK_PATH}"

    # -- flow ------------------------------------------------------------------
    def wait_for_code(self, timeout: float = DEFAULT_TIMEOUT) -> str:
        if not self._done.wait(timeout):
            raise OAuthError("timed out waiting for the authorization callback")
        if self._error:
            raise OAuthError(self._error)
        assert self._code is not None
        return self._code

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()

    # -- handler ---------------------------------------------------------------
    def _handler_class(self):
        receiver = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                # The request line carries the authorization code. BaseHTTPRequestHandler
                # writes it to stderr by default; that would put a live credential in
                # the user's scrollback. Silence is the fix, not a scrubber.
                pass

            def do_GET(self):
                split = urllib.parse.urlsplit(self.path)
                query = urllib.parse.parse_qs(split.query)
                one = lambda key: (query.get(key) or [None])[0]  # noqa: E731

                # Anything that is not the redirect path is not a callback. Without
                # this, a browser favicon probe or a co-resident port scanner would
                # trip the single-use guard below and permanently block the real
                # redirect — a local denial of the login, not a hijack (PKCE holds),
                # but a login that fails for no visible reason.
                if split.path != _CALLBACK_PATH:
                    return self._reply(404, _FAIL_PAGE)

                if receiver._done.is_set():
                    return self._reply(400, _FAIL_PAGE)  # replay: first callback wins

                error = one("error")
                if error:
                    return self._fail(400, f"{error}: {one('error_description') or ''}".strip())
                if not hmac.compare_digest(one("state") or "", receiver._expected_state):
                    return self._fail(400, "state mismatch — aborting before token exchange")
                code = one("code")
                if not code:
                    return self._fail(400, "callback carried no authorization code")

                receiver._code = code
                self._reply(200, _DONE_PAGE)
                receiver._done.set()

            def _fail(self, status: int, message: str):
                receiver._error = message
                self._reply(status, _FAIL_PAGE)
                receiver._done.set()

            def _reply(self, status: int, body: bytes):
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        return Handler


# ── token endpoint calls ────────────────────────────────────────────────────────


def _post_form(url: str, form: Dict[str, str], *, timeout: int = 30) -> Dict:
    body = urllib.parse.urlencode(form).encode("ascii")
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded",
                 "Accept": "application/json", "User-Agent": "praxis"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(detail)
            detail = parsed.get("error_description") or parsed.get("error") or detail
        except Exception:
            pass
        raise OAuthError(f"{url.rsplit('/', 1)[-1]} rejected: {detail}") from None
    except urllib.error.URLError as exc:
        raise OAuthError(f"could not reach {url}: {exc.reason}") from None
    try:
        return json.loads(raw)
    except Exception:
        raise OAuthError("token endpoint returned a non-JSON body") from None


def exchange_code(provider: Provider, code: str, verifier: str, redirect_uri: str) -> Dict:
    return _post_form(provider.token_url, {
        "grant_type": "authorization_code",
        "client_id": provider.client_id,
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": redirect_uri,
    })


def refresh(provider: Provider, refresh_token: str) -> Dict:
    return _post_form(provider.token_url, {
        "grant_type": "refresh_token",
        "client_id": provider.client_id,
        "refresh_token": refresh_token,
    })


def revoke(provider: Provider, token: str) -> bool:
    """True if the provider was actually asked to invalidate the token."""
    if not provider.revoke_url or not token:
        return False
    _post_form(provider.revoke_url, {"token": token, "client_id": provider.client_id})
    return True


# ── token storage ───────────────────────────────────────────────────────────────


def token_path(provider: Provider, *, config_dir: Optional[Path] = None) -> Path:
    base = Path(config_dir) if config_dir is not None else Path.home() / ".praxis"
    return base / f"{provider.name}.json"


def save_tokens(provider: Provider, tokens: Dict, *, config_dir: Optional[Path] = None) -> Path:
    """Write `0o600`, atomically, never inheriting a pre-existing file's mode.

    # ponytail: plaintext at 0600, matching ~/.praxis/cloud.json (ADR-0007/ADR-0011
    # §4). Upgrade path is OS keychain (`keyring`) if a security review calls
    # file-permissions-only insufficient. On Windows chmod only toggles the
    # read-only bit — the real protection there is the per-user profile ACL on
    # %USERPROFILE%; recorded as a known ceiling, not a silent assumption.
    """
    path = token_path(provider, config_dir=config_dir)
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    # The tmp path is deterministic, so it is plantable. Clear whatever is there
    # (a crashed run's leftover, or a symlink aimed at a file worth clobbering),
    # then create EXCLUSIVELY: if anything re-appears in between, the open fails
    # instead of writing the token — and chmod 0600 — through someone else's link.
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(tokens, fh, indent=2, sort_keys=True)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)
    return path


def load_tokens(provider: Provider, *, config_dir: Optional[Path] = None) -> Dict:
    path = token_path(provider, config_dir=config_dir)
    if not path.exists():
        raise OAuthError(f"not logged in to {provider.name} — run `praxis {provider.name} login`")
    return json.loads(path.read_text(encoding="utf-8"))


# ── the two operations a connector actually calls ───────────────────────────────


def login(provider: Provider, *, config_dir: Optional[Path] = None,
          timeout: float = DEFAULT_TIMEOUT, open_browser: bool = True) -> Dict:
    """Full three-legged dance, entirely local. Returns the stored token dict."""
    if not provider.client_id:
        raise OAuthError(f"no client_id registered for {provider.name}")
    verifier, challenge = make_pkce()
    state = make_state()
    receiver = LoopbackReceiver(state)
    try:
        url = build_authorize_url(provider, redirect_uri=receiver.redirect_uri,
                                  state=state, challenge=challenge)
        if open_browser:
            webbrowser.open(url)
        code = receiver.wait_for_code(timeout)
    finally:
        receiver.close()
    tokens = exchange_code(provider, code, verifier, receiver.redirect_uri)
    save_tokens(provider, tokens, config_dir=config_dir)
    return tokens


def logout(provider: Provider, *, config_dir: Optional[Path] = None) -> Dict:
    """Revoke at the provider where that is possible, then delete locally.

    Deleting the file alone leaves a live refresh token in the provider's hands —
    ADR-0011 requires the revocation call, and requires saying so when a provider
    offers no endpoint to call.

    The local delete is unconditional. Someone running `logout` wants the
    credential off this disk; a provider that is offline, moved, or erroring must
    not be able to keep it there. A failed revocation is reported, never hidden.
    """
    path = token_path(provider, config_dir=config_dir)
    revoked, error, removed = False, None, False
    if path.exists():
        try:
            tokens = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            tokens = {}
        token = tokens.get("refresh_token") or tokens.get("access_token") or ""
        try:
            revoked = revoke(provider, token)
        except OAuthError as exc:
            error = str(exc)
        path.unlink()
        removed = True
    return {"revoked_at_provider": revoked, "local_token_removed": removed,
            "revoke_error": error}
