"""S-P2 regression: shipped means reachable.

Two defects this pins shut, both live before S-P2:

  1. `slack_export` (S7) and `code_archaeology` (S-K1) shipped in the package
     with no CLI entry point — capabilities the notes recorded as delivered that
     a user could not invoke. Adding a connector without a row in
     `praxis.connectors.sources.SOURCES` fails `test_every_ingest_connector_...`.

  2. `services/connect_service.py` wrote an MCP entry invoking
     `praxis mcp --remote` — an option `commands/mcp.py` does not accept, i.e.
     config that would fail if reached. `test_no_config_writer_...` re-derives
     the flags any module writes into an MCP args list and checks them against
     the CLI's real option set.

  3. S-K3 extension, as the S-P2 gate named it: every provider `oauth_core`
     ships is reachable from `praxis auth`. A provider constant nobody can log
     in to is the same unreachable capability as a connector with no flag.
"""
from __future__ import annotations

import importlib
import pkgutil
import re
from pathlib import Path

import typer.main

import praxis.connectors
from praxis.app import app

SRC = Path(__file__).resolve().parents[1] / "src" / "praxis"

# Forge-specific thread readers are reached through `dispatch` (which routes on
# the cache's recorded host), not through a flag of their own.
VIA_DISPATCH = {"github_threads", "gitlab_threads", "bitbucket_threads"}


def _ingest_modules() -> set:
    """Every praxis.connectors module exposing a top-level `ingest` callable."""
    found = set()
    for mod in pkgutil.iter_modules(praxis.connectors.__path__):
        module = importlib.import_module(f"praxis.connectors.{mod.name}")
        if callable(getattr(module, "ingest", None)):
            found.add(mod.name)
    return found


def _click_command(*path: str):
    cmd = typer.main.get_command(app)
    for name in path:
        cmd = cmd.commands[name]
    return cmd


def _opts(*path: str) -> set:
    return {opt for param in _click_command(*path).params for opt in param.opts}


def _all_cli_flags() -> set:
    """Every long option anywhere in the CLI tree."""
    flags = set()

    def walk(cmd):
        flags.update(o for p in cmd.params for o in p.opts if o.startswith("--"))
        for sub in getattr(cmd, "commands", {}).values():
            walk(sub)

    walk(typer.main.get_command(app))
    return flags


def test_every_ingest_connector_has_a_cli_entry_point():
    from praxis.connectors.sources import SOURCES

    registered = {s.module for s in SOURCES.values()}
    unreachable = _ingest_modules() - registered - VIA_DISPATCH
    assert not unreachable, (
        f"connector(s) ship with no CLI entry point: {sorted(unreachable)} — "
        f"add a row to praxis.connectors.sources.SOURCES (or route it through dispatch)"
    )


def test_dispatch_actually_routes_every_forge_reader():
    """VIA_DISPATCH is an exemption, so it has to stay true."""
    from praxis.connectors import dispatch

    for name in sorted(VIA_DISPATCH):
        assert getattr(dispatch, name, None) is not None, f"dispatch no longer routes {name}"


def test_every_registered_source_is_an_option_on_build_and_draft():
    from praxis.connectors.sources import SOURCES

    build_opts, draft_opts = _opts("build"), _opts("skills", "draft")
    for source in SOURCES.values():
        assert f"--{source.name}" in build_opts, f"praxis build cannot reach --{source.name}"
        assert f"--{source.name}" in draft_opts, f"praxis skills draft cannot reach --{source.name}"


def test_every_oauth_provider_is_reachable_from_the_auth_cli():
    """S-K3's extension of this gate — see the module docstring."""
    from praxis.commands.auth import PROVIDERS
    from praxis.connectors import oauth_core

    shipped = {
        value.name
        for value in vars(oauth_core).values()
        if isinstance(value, oauth_core.Provider)
    }
    unreachable = shipped - set(PROVIDERS)
    assert not unreachable, (
        f"oauth provider(s) with no `praxis auth --provider` entry: {sorted(unreachable)}"
    )


def _slack_export(tmp_path: Path) -> Path:
    """A minimal but real export ZIP — the shape slack_export documents."""
    import json
    import zipfile

    out = tmp_path / "export.zip"
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("channels.json", json.dumps([{"id": "C01", "name": "engineering"}]))
        zf.writestr("users.json", json.dumps([{"id": "U1", "name": "alice"}]))
        zf.writestr("engineering/2023-11-14.json", json.dumps([
            {"type": "message", "user": "U1", "ts": "1700000001.000100",
             "text": "We always squash-merge PRs before landing on main."},
        ]))
    return out


def _code_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "svc.py").write_text(
        "# NOTE: callers must retry once before failing the request.\n"
        "def call():\n    return 1\n",
        encoding="utf-8",
    )
    return repo


def test_orphaned_connectors_are_invocable_end_to_end(tmp_path, monkeypatch):
    """The gate proper: `--slack` and `--code` seal a brain, not merely parse.

    A flag that exists but explodes on use is the same unreachable capability
    S-P2 exists to close, so this drives the real CLI through to the artifact.
    """
    from typer.testing import CliRunner

    for flag, source in (("--slack", _slack_export(tmp_path)), ("--code", _code_repo(tmp_path))):
        brain = tmp_path / f"brain{flag.strip('-')}"
        monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain))
        monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "skills"))
        result = CliRunner().invoke(app, ["build", flag, str(source)])
        assert result.exit_code == 0, f"praxis build {flag} failed:\n{result.output}\n{result.exception}"
        assert (brain / "manifest.json").exists(), f"{flag} built no artifact"

        import json as _json

        attested = _json.loads((brain / "manifest.json").read_text(encoding="utf-8"))["attestation"]
        assert attested["source"]["kind"] == flag.lstrip("-")
        assert attested["inputDigests"], f"{flag} attested no inputs"

        # A new source kind must also be recomputable, or `verify --recompute`
        # is the next thing that ships unreachable (ADR-0020).
        recheck = CliRunner().invoke(app, ["verify", "--recompute"])
        assert recheck.exit_code == 0, f"verify --recompute failed for {flag}:\n{recheck.output}"


def test_no_config_writer_references_a_flag_the_cli_lacks():
    real = _all_cli_flags()
    written = {}
    for path in sorted(SRC.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        # `"args": ["mcp", "--remote"]` (JSON) and `args = ["mcp", "--remote"]` (TOML template)
        for args in re.findall(r'args["\']?\s*[:=]\s*\[([^\]]*)\]', text):
            for flag in re.findall(r"--[a-zA-Z][\w-]*", args):
                written.setdefault(flag, path.relative_to(SRC).as_posix())
    phantom = {flag: where for flag, where in written.items() if flag not in real}
    assert not phantom, f"config written for CLI flag(s) that do not exist: {phantom}"
