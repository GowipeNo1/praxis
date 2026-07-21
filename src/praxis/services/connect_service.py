"""ConnectService — detects AI tools and writes the Praxis MCP server entry.

Rules (per ADR-050):
  - stdio MCP entry: {"command": "praxis", "args": ["mcp"]}
  - read-merge-write: NEVER clobber other mcpServers entries
  - idempotent: re-running updates only the praxis entry
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from praxis.contracts.connect_contract import (
    MCP_SERVER_KEY,
    ConnectorTarget,
    ConnectResult,
)
from praxis.errors import ConnectError


def _mcp_entry(remote: bool = False) -> Dict:
    args = ["mcp", "--remote"] if remote else ["mcp"]
    return {"command": "praxis", "args": args}


class ConnectService:
    """Manages MCP config entries for supported AI tools."""

    def __init__(self, home: Optional[Path] = None):
        self._home = home or Path.home()

    # ── Targets ───────────────────────────────────────────────────────────────

    def _env_path(self, default: Path, env: str) -> Path:
        """Allow any config path to be overridden (corrections + testing)."""
        v = os.environ.get(env)
        return Path(v) if v else default

    def _claude_desktop_config(self) -> Path:
        """Claude Desktop's config path is OS-specific."""
        home = self._home
        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
            return base / "Claude" / "claude_desktop_config.json"
        if sys.platform == "darwin":
            return home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
        return home / ".config" / "Claude" / "claude_desktop_config.json"

    def targets(self) -> List[ConnectorTarget]:
        """Supported AI tools and where each keeps its MCP config.
        Adding a tool is data, not code — a new ConnectorTarget row."""
        home = self._home
        claude = self._env_path(home / ".claude.json", "ELDRION_CLAUDE_CONFIG")
        desktop = self._env_path(self._claude_desktop_config(), "ELDRION_CLAUDE_DESKTOP_CONFIG")
        cursor = self._env_path(home / ".cursor" / "mcp.json", "ELDRION_CURSOR_CONFIG")
        codex = self._env_path(home / ".codex" / "config.toml", "ELDRION_CODEX_CONFIG")
        antigravity = self._env_path(home / ".antigravity" / "mcp_config.json", "ELDRION_ANTIGRAVITY_CONFIG")
        return [
            ConnectorTarget("claude", "Claude Code", claude,
                            [claude, home / ".claude"], "json"),
            ConnectorTarget("claude-desktop", "Claude Desktop", desktop,
                            [desktop, desktop.parent], "json"),
            ConnectorTarget("cursor", "Cursor", cursor,
                            [cursor, home / ".cursor"], "json"),
            ConnectorTarget("codex", "Codex CLI", codex,
                            [codex, home / ".codex"], "toml"),
            ConnectorTarget("antigravity", "Antigravity", antigravity,
                            [antigravity, home / ".antigravity"], "json"),
        ]

    def get_target(self, target_id: str) -> ConnectorTarget:
        for t in self.targets():
            if t.id == target_id:
                return t
        supported = ", ".join(t.id for t in self.targets())
        raise ConnectError(
            f"Unknown tool '{target_id}'. Supported: {supported}"
        )

    # ── Operations ────────────────────────────────────────────────────────────

    def connect(self, target_id: str, remote: bool = False) -> ConnectResult:
        """Write the Praxis MCP entry into the tool's config (merge, idempotent)."""
        target = self.get_target(target_id)
        if not target.is_detected:
            return ConnectResult(
                target_id=target.id,
                display_name=target.display_name,
                action="skipped",
                config_path=str(target.config_path),
                detail=f"{target.display_name} not detected on this machine",
            )

        if target.fmt == "toml":
            return self._connect_toml(target, remote=remote)

        data = self._read_config(target.config_path)
        servers = data.setdefault("mcpServers", {})
        desired = _mcp_entry(remote=remote)

        if servers.get(MCP_SERVER_KEY) == desired:
            return ConnectResult(
                target_id=target.id,
                display_name=target.display_name,
                action="unchanged",
                config_path=str(target.config_path),
                detail="Already configured",
            )

        servers[MCP_SERVER_KEY] = desired
        self._write_config(target.config_path, data)
        return ConnectResult(
            target_id=target.id,
            display_name=target.display_name,
            action="configured",
            config_path=str(target.config_path),
            detail=f"MCP server '{MCP_SERVER_KEY}' added",
        )

    def remove(self, target_id: str) -> ConnectResult:
        """Remove the Praxis MCP entry, leaving everything else untouched."""
        target = self.get_target(target_id)
        if target.fmt == "toml":
            return self._remove_toml(target)
        data = self._read_config(target.config_path)
        servers = data.get("mcpServers", {})

        if MCP_SERVER_KEY not in servers:
            return ConnectResult(
                target_id=target.id,
                display_name=target.display_name,
                action="unchanged",
                config_path=str(target.config_path),
                detail="Not configured",
            )

        del servers[MCP_SERVER_KEY]
        self._write_config(target.config_path, data)
        return ConnectResult(
            target_id=target.id,
            display_name=target.display_name,
            action="removed",
            config_path=str(target.config_path),
            detail=f"MCP server '{MCP_SERVER_KEY}' removed",
        )

    def status(self) -> List[Dict]:
        """Detection + configuration status for every supported tool."""
        return [
            {
                "id": t.id,
                "display_name": t.display_name,
                "detected": t.is_detected,
                "configured": t.is_configured,
                "config_path": str(t.config_path),
            }
            for t in self.targets()
        ]

    # ── Codex TOML (read-merge-write on the [mcp_servers.praxis-*] table) ─────

    def _toml_block(self, remote: bool) -> str:
        args = '["mcp", "--remote"]' if remote else '["mcp"]'
        return (
            f"[mcp_servers.{MCP_SERVER_KEY}]\n"
            f'command = "praxis"\n'
            f"args = {args}\n"
        )

    @staticmethod
    def _toml_pattern():
        # The praxis table header + every following line until the next table
        # header or EOF. ponytail: regex block-edit, not a full TOML parser —
        # stdlib has no TOML writer and it only ever touches our own table.
        return re.compile(
            rf"(?m)^\[mcp_servers\.{re.escape(MCP_SERVER_KEY)}\][^\n]*\n"
            rf"(?:(?!\[)[^\n]*(?:\n|$))*"
        )

    def _connect_toml(self, target: ConnectorTarget, remote: bool) -> ConnectResult:
        text = target.config_path.read_text(encoding="utf-8") if target.config_path.exists() else ""
        block = self._toml_block(remote)
        existing = self._toml_pattern().search(text)
        if existing and existing.group(0).strip() == block.strip():
            return ConnectResult(target.id, target.display_name, "unchanged",
                                 str(target.config_path), "Already configured")
        stripped = self._toml_pattern().sub("", text).rstrip()
        new_text = (stripped + "\n\n" if stripped else "") + block
        self._write_text(target.config_path, new_text)
        return ConnectResult(target.id, target.display_name, "configured",
                             str(target.config_path), f"MCP server '{MCP_SERVER_KEY}' added")

    def _remove_toml(self, target: ConnectorTarget) -> ConnectResult:
        text = target.config_path.read_text(encoding="utf-8") if target.config_path.exists() else ""
        if not self._toml_pattern().search(text):
            return ConnectResult(target.id, target.display_name, "unchanged",
                                 str(target.config_path), "Not configured")
        new_text = self._toml_pattern().sub("", text).rstrip() + "\n"
        self._write_text(target.config_path, new_text)
        return ConnectResult(target.id, target.display_name, "removed",
                             str(target.config_path), f"MCP server '{MCP_SERVER_KEY}' removed")

    @staticmethod
    def _write_text(path: Path, text: str) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        except OSError as exc:
            raise ConnectError(f"Could not write {path}: {exc}")

    # ── Config IO ─────────────────────────────────────────────────────────────

    @staticmethod
    def _read_config(path: Path) -> Dict:
        if not path.exists():
            return {}
        try:
            content = path.read_text(encoding="utf-8")
            return json.loads(content) if content.strip() else {}
        except json.JSONDecodeError as exc:
            raise ConnectError(
                f"Could not parse {path} — fix or back up the file first: {exc}"
            )
        except OSError as exc:
            raise ConnectError(f"Could not read {path}: {exc}")

    @staticmethod
    def _write_config(path: Path, data: Dict) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as exc:
            raise ConnectError(f"Could not write {path}: {exc}")
