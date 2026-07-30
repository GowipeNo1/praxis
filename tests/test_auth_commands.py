"""S-K3: the connector auth CLI ADR-0011 §6 deferred to the first connector needing it.

The one hard requirement carried forward from ADR-0011's security section:
`login()` returns the raw token dict, and **the CLI layer must never print, log,
or export it**. That is asserted here rather than reviewed.
"""
from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from praxis.app import app
from praxis.connectors import oauth_core

RUNNER = CliRunner()
_TOKENS = {"access_token": "AT-SECRET-VALUE", "refresh_token": "RT-SECRET-VALUE",
           "expires_in": 3600, "scope": "read:page:confluence"}


def _isolate(monkeypatch, tmp_path: Path) -> Path:
    monkeypatch.setenv("PRAXIS_CONFIG_DIR", str(tmp_path / "cfg"))
    return tmp_path / "cfg"


def test_whoami_says_not_logged_in_rather_than_guessing(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    result = RUNNER.invoke(app, ["auth", "whoami", "--provider", "atlassian"])
    assert result.exit_code == 1
    assert "not logged in" in result.output.lower()


def test_login_stores_the_token_and_never_prints_it(monkeypatch, tmp_path):
    cfg = _isolate(monkeypatch, tmp_path)

    def _fake_login(provider, **kw):
        oauth_core.save_tokens(provider, _TOKENS, config_dir=kw.get("config_dir"))
        return dict(_TOKENS)

    monkeypatch.setattr("praxis.commands.auth.oauth_core.login", _fake_login)
    monkeypatch.setattr(
        "praxis.commands.auth.oauth_core.ATLASSIAN",
        oauth_core.ATLASSIAN.for_client("public-client-id"),
    )
    result = RUNNER.invoke(app, ["auth", "login", "--provider", "atlassian"])
    assert result.exit_code == 0, result.output
    assert "AT-SECRET-VALUE" not in result.output
    assert "RT-SECRET-VALUE" not in result.output
    stored = json.loads((cfg / "atlassian.json").read_text(encoding="utf-8"))
    assert stored["access_token"] == "AT-SECRET-VALUE"


def test_whoami_after_login_reports_scope_without_the_token(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    oauth_core.save_tokens(oauth_core.ATLASSIAN, _TOKENS,
                           config_dir=tmp_path / "cfg")
    result = RUNNER.invoke(app, ["auth", "whoami", "--provider", "atlassian"])
    assert result.exit_code == 0, result.output
    assert "AT-SECRET-VALUE" not in result.output
    assert "RT-SECRET-VALUE" not in result.output
    assert "read:page:confluence" in result.output


def test_logout_reports_that_atlassian_cannot_be_revoked(monkeypatch, tmp_path):
    """Atlassian publishes no 3LO revocation endpoint (ADR-0011 Generalization §4)
    — the CLI must say so instead of letting a local delete look like one."""
    cfg = _isolate(monkeypatch, tmp_path)
    oauth_core.save_tokens(oauth_core.ATLASSIAN, _TOKENS, config_dir=cfg)
    result = RUNNER.invoke(app, ["auth", "logout", "--provider", "atlassian"])
    assert result.exit_code == 0, result.output
    assert not (cfg / "atlassian.json").exists()
    assert "not revoked" in result.output.lower() or "no revocation" in result.output.lower()


def test_unknown_provider_is_an_error_listing_the_real_ones(monkeypatch, tmp_path):
    _isolate(monkeypatch, tmp_path)
    result = RUNNER.invoke(app, ["auth", "login", "--provider", "dropbox"])
    assert result.exit_code == 1
    assert "atlassian" in result.output and "google" in result.output


def test_login_refuses_a_provider_with_no_registered_client_id(monkeypatch, tmp_path):
    """`ATLASSIAN.client_id` ships empty on purpose — the CLI must fail with a
    usable message, not a traceback, until one is registered."""
    _isolate(monkeypatch, tmp_path)
    result = RUNNER.invoke(app, ["auth", "login", "--provider", "atlassian"])
    assert result.exit_code == 1
    assert "client_id" in result.output or "client id" in result.output
