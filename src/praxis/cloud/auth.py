"""Per-user GitHub identity + stateless session tokens + workspace authz (ADR-0007).

Layered IN FRONT of the ADR-0006 serving path — the serving code is unchanged.
Session tokens are HMAC-SHA256 signed (stdlib `hmac`/`hashlib`, no PyJWT — reuse
ladder rung 3), so verification is stateless per request: signature + expiry, plus
a small `jti` deny-list for immediate revocation. The GitHub user token is used
once to resolve identity and never stored server-side.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time
from typing import Callable, Optional

DEFAULT_TTL = 30 * 24 * 3600  # 30 days (ADR-0007); refresh via re-login


class AuthError(Exception):
    """Identity / session / authz failure. The gateway maps it to 401 (or 403)."""


# ── session tokens: base64url(payload) "." base64url(hmac-sha256) ────────────────

def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _sign(secret: str, payload_b64: str) -> str:
    mac = hmac.new(secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256)
    return _b64u(mac.digest())


def make_jti(github_id: str, iat: int) -> str:
    """Per-(user, issue-time) id for revocation — deterministic, no RNG needed."""
    return hashlib.sha256(f"{github_id}:{iat}".encode("utf-8")).hexdigest()[:16]


def issue_session(secret: str, *, github_id: str, login: str,
                  now: Optional[int] = None, ttl: int = DEFAULT_TTL) -> str:
    if not secret:
        raise AuthError("no session secret configured")
    iat = int(now if now is not None else time.time())
    payload = {"sub": str(github_id), "login": login,
               "iat": iat, "exp": iat + ttl, "jti": make_jti(str(github_id), iat)}
    payload_b64 = _b64u(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    return f"{payload_b64}.{_sign(secret, payload_b64)}"


def verify_session(secret: str, token: str, *, now: Optional[int] = None,
                   is_revoked: Optional[Callable[[str], bool]] = None) -> dict:
    """Return the verified payload, or raise AuthError. Constant-time signature
    check, then expiry, then (optional) revocation deny-list."""
    if not secret or not token or "." not in token:
        raise AuthError("malformed session token")
    payload_b64, sig = token.rsplit(".", 1)
    if not hmac.compare_digest(_sign(secret, payload_b64), sig):
        raise AuthError("bad signature")
    try:
        payload = json.loads(_b64u_decode(payload_b64))
    except Exception:
        raise AuthError("undecodable payload") from None
    ts = int(now if now is not None else time.time())
    if ts >= int(payload.get("exp", 0)):
        raise AuthError("expired session")
    if is_revoked is not None and is_revoked(payload.get("jti", "")):
        raise AuthError("revoked session")
    return payload


# ── workspace naming: <login>/<name>, or bare <login> for the personal default ───

_WS_SLUG = re.compile(r"[^a-z0-9-]+")


def normalize_workspace_name(name: str) -> str:
    slug = _WS_SLUG.sub("-", (name or "").strip().lower()).strip("-")
    if not slug:
        raise AuthError("empty workspace name")
    return slug


def workspace_id_for(login: str, name: Optional[str]) -> str:
    login_slug = normalize_workspace_name(login)
    if not name:
        return login_slug
    return f"{login_slug}/{normalize_workspace_name(name)}"


# ── GitHub identity proof (network I/O — injectable, faked in tests) ─────────────

def resolve_github_identity(github_token: str) -> dict:  # pragma: no cover — network
    """Prove control of a GitHub account by calling GET /user with its token.
    Returns {id, login}; the token is used once and never persisted."""
    import urllib.request

    if not github_token:
        raise AuthError("missing github token")
    req = urllib.request.Request(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {github_token}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": "praxis-gateway"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
    except Exception as exc:
        raise AuthError(f"github verification failed: {exc}") from None
    return {"id": str(data["id"]), "login": data["login"]}


def resolve_github_login(login: str) -> str:  # pragma: no cover — network
    """Public GET /users/<login> -> the account's numeric id, so an owner can add a
    member by their GitHub handle. No token needed (public endpoint); ids are the
    rename-stable key we actually store."""
    import urllib.request

    if not login:
        raise AuthError("missing github login")
    slug = normalize_workspace_name(login)  # reject anything but [a-z0-9-]
    req = urllib.request.Request(
        f"https://api.github.com/users/{slug}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "praxis-gateway"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return str(json.loads(r.read())["id"])
    except Exception as exc:
        raise AuthError(f"github login lookup failed: {exc}") from None
