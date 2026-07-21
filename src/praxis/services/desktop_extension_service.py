"""DesktopExtensionService — install the Company Brain into the Claude desktop
app's Extensions system (the app's own MCP menu, distinct from `mcpServers`).

The extension is a *shim*: `type: binary` invoking the installed `praxis mcp`.
There are no bundled server files, so a local install is just two writes:
  1. Claude Extensions/<id>/manifest.json
  2. an entry in extensions-installations.json  (read-merge-write, idempotent)

Because it points at the installed CLI, `praxis update` upgrades the tools with
no re-install. The .mcpb bundle (surfaces/cli/mcpb/) is the same manifest zipped
for users who prefer the app's UI "Install from file" — this path skips the UI.

ponytail: the app's extension registry is private/undocumented — id scheme,
`hash` semantics, and whether it accepts source:"local" / a binary entry_point
are best-effort guesses. Verified by restarting the app and checking mcp.log.
Falls back to the UI .mcpb install if the app rejects a hand-written entry.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Optional

EXT_ID = "local.praxis.brain"

# Single source of truth for the programmatic install. tools_generated=True means
# the app auto-discovers the live tool list from the running server, so this list
# is cosmetic — kept short on purpose.
MANIFEST = {
    "dxt_version": "0.1",
    "name": "praxis-brain",
    "display_name": "Praxis Brain",
    "version": "1.0.0",
    "description": "Compile plans, verify diffs, review changes, and query "
                   "governance and organizational knowledge from your Company Brain.",
    "author": {"name": "Praxis"},
    "server": {
        "type": "binary",
        "entry_point": "praxis",
        "mcp_config": {"command": "praxis", "args": ["mcp"]},
    },
    "tools_generated": True,
    "keywords": ["praxis", "company-brain", "governance", "knowledge", "mcp"],
    "compatibility": {
        "claude_desktop": ">=0.10.0",
        "platforms": ["win32", "darwin", "linux"],
    },
}


class DesktopExtensionService:
    def __init__(self, home: Optional[Path] = None):
        self._home = home or Path.home()

    def claude_dir(self) -> Optional[Path]:
        """The Claude app's data dir. Prefer the MSIX-packaged location on Windows
        (the modern app reads there, NOT %APPDATA%\\Claude). Override via
        ELDRION_CLAUDE_APP_DIR for testing / non-standard installs."""
        override = os.environ.get("ELDRION_CLAUDE_APP_DIR")
        if override:
            return Path(override)
        if sys.platform == "win32":
            local = Path(os.environ.get("LOCALAPPDATA", self._home / "AppData" / "Local"))
            packaged = sorted(local.glob("Packages/Claude_*/LocalCache/Roaming/Claude"))
            if packaged:
                return packaged[0]
            appdata = Path(os.environ.get("APPDATA", self._home / "AppData" / "Roaming"))
            classic = appdata / "Claude"
            return classic if classic.exists() else None
        if sys.platform == "darwin":
            d = self._home / "Library" / "Application Support" / "Claude"
            return d if d.exists() else None
        d = self._home / ".config" / "Claude"
        return d if d.exists() else None

    def install(self) -> dict:
        """Write the extension dir + register it. Idempotent on (id, version).
        Returns {action, detail, path}. action in {installed, unchanged, skipped}."""
        base = self.claude_dir()
        if base is None:
            return {"action": "skipped",
                    "detail": "Claude desktop app not detected on this machine",
                    "path": None}

        ext_root = base / "Claude Extensions" / EXT_ID
        registry = base / "extensions-installations.json"
        manifest_bytes = json.dumps(MANIFEST, indent=2).encode("utf-8")
        digest = hashlib.sha256(manifest_bytes).hexdigest()

        data = self._read_json(registry)
        exts = data.setdefault("extensions", {})
        existing = exts.get(EXT_ID)
        # The app only *inits* extensions that have an enabled-settings file — a
        # registry entry alone parses (canInstall) but never loads without this.
        settings = base / "Claude Extensions Settings" / f"{EXT_ID}.json"
        if existing and existing.get("version") == MANIFEST["version"] \
                and existing.get("hash") == digest and ext_root.exists() \
                and settings.exists():
            return {"action": "unchanged",
                    "detail": "Already installed and current",
                    "path": str(ext_root)}

        ext_root.mkdir(parents=True, exist_ok=True)
        (ext_root / "manifest.json").write_bytes(manifest_bytes)

        settings.parent.mkdir(parents=True, exist_ok=True)
        settings.write_text(json.dumps({"isEnabled": True}, indent=2), "utf-8")

        exts[EXT_ID] = {
            "id": EXT_ID,
            "version": MANIFEST["version"],
            "hash": digest,
            "installedAt": self._utc_now(),
            "manifest": MANIFEST,
            "signatureInfo": {"status": "unsigned"},
            "source": "local",
        }
        registry.write_text(json.dumps(data, indent=2), "utf-8")
        return {"action": "installed",
                "detail": f"Registered '{EXT_ID}' — restart the Claude app to load it",
                "path": str(ext_root)}

    def uninstall(self) -> dict:
        base = self.claude_dir()
        if base is None:
            return {"action": "skipped", "detail": "Claude desktop app not detected", "path": None}
        registry = base / "extensions-installations.json"
        data = self._read_json(registry)
        removed = data.get("extensions", {}).pop(EXT_ID, None)
        if removed is not None:
            registry.write_text(json.dumps(data, indent=2), "utf-8")
        ext_root = base / "Claude Extensions" / EXT_ID
        if ext_root.exists():
            import shutil
            shutil.rmtree(ext_root, ignore_errors=True)
        (base / "Claude Extensions Settings" / f"{EXT_ID}.json").unlink(missing_ok=True)
        action = "removed" if removed is not None or ext_root.exists() else "unchanged"
        return {"action": action, "detail": "Extension removed", "path": str(ext_root)}

    @staticmethod
    def _read_json(path: Path) -> dict:
        try:
            txt = path.read_text("utf-8")
            return json.loads(txt) if txt.strip() else {}
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Could not parse {path} — back it up and retry: {exc}")

    @staticmethod
    def _utc_now() -> str:
        from datetime import datetime, timezone
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
