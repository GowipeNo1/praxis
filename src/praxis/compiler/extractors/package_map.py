"""Package-manifest scan: bare specifier → in-repo module directory (S-G2).

S-G1 sent every bare specifier to the `external` bucket at confidence 0.50. In a
monorepo most of them are *internal* — just declared by a manifest instead of
reached by a relative path. This walks a repo once, reads whichever manifests it
actually has, and returns the map `resolve_import` consults before giving up.

Modelled on codebase-memory-mcp's `pass_pkgmap.c` (MIT, cataloged in
docs/reference/codebase-memory-mcp-borrowable-patterns.md). stdlib `json` +
`tomllib` only — no new dependency, no packaging library, no network.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
from pathlib import Path
from typing import Dict, Optional

try:  # tomllib is stdlib from 3.11; praxis supports >=3.10
    import tomllib
except ImportError:  # pragma: no cover - 3.10 only
    tomllib = None  # type: ignore[assignment]

# Trees whose manifests declare *dependencies*, not our own modules. Descending
# into them would map `lodash` to an in-repo path and claim it as internal.
VENDOR_DIRS = frozenset({
    "node_modules", "vendor", "bower_components", "third_party", "site-packages",
    ".git", ".hg", ".venv", "venv", "target", "dist", "build", "__pycache__",
})

MANIFESTS = ("package.json", "go.mod", "Cargo.toml", "pyproject.toml")


def _json_name(text: str) -> Optional[str]:
    try:
        name = json.loads(text).get("name")
    except (ValueError, AttributeError):
        return None
    return name if isinstance(name, str) else None


def _gomod_module(text: str) -> Optional[str]:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("module "):
            return line[len("module "):].strip().strip('"') or None
        if line and not line.startswith("//"):
            break  # `module` is the first directive; anything else means no module
    return None


def _toml_name(text: str, *tables: str) -> Optional[str]:
    if tomllib is None:
        return None
    try:
        data = tomllib.loads(text)
    except Exception:
        return None
    for table in tables:
        name = data.get(table, {}).get("name") if isinstance(data.get(table), dict) else None
        if isinstance(name, str):
            return name
    return None


def _names(manifest: str, text: str):
    """Every specifier a manifest declares for its own directory."""
    if manifest == "package.json":
        name = _json_name(text)
    elif manifest == "go.mod":
        name = _gomod_module(text)
    elif manifest == "Cargo.toml":
        name = _toml_name(text, "package")
    else:  # pyproject.toml
        name = _toml_name(text, "project") or _poetry_name(text)
    if not name:
        return ()
    # Rust `use my_core::…` and Python `import my_tool` see the underscored form
    # of a hyphenated distribution name; both spellings point at one directory.
    return (name, name.replace("-", "_")) if "-" in name else (name,)


def _poetry_name(text: str) -> Optional[str]:
    if tomllib is None:
        return None
    try:
        poetry = tomllib.loads(text).get("tool", {}).get("poetry", {})
    except Exception:
        return None
    name = poetry.get("name") if isinstance(poetry, dict) else None
    return name if isinstance(name, str) else None


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _workspace_globs(root: Path) -> Dict[str, tuple]:
    """Per ecosystem, the root workspace declaration naming the repo's own packages.

    A nested manifest is trusted only if its ecosystem's root file declares it.
    Without this rule a nested manifest is trusted purely for existing, and the
    S-G2 probe showed what that costs: clones of `express`, `axios`, `supabase-js`
    and `fastapi` under a benchmark fixture tree each declare their upstream name,
    so a file importing the *dependency* `express` resolved, at 0.90, to a
    benchmark fixture. No toolchain resolves it there; neither do we.
    """
    try:
        npm = json.loads(_read(root / "package.json") or "{}").get("workspaces")
    except ValueError:
        npm = None
    if isinstance(npm, dict):
        npm = npm.get("packages")
    cargo = _toml_list(_read(root / "Cargo.toml"), "workspace", "members")
    uv = _toml_list(_read(root / "pyproject.toml"), "tool", "uv", "workspace", "members")
    # go.work's `use` directives are literal paths, the only ./-prefixed tokens in it
    go = tuple(p.lstrip("./") for p in re.findall(r"\./[^\s()]+", _read(root / "go.work")))
    return {
        "package.json": tuple(g for g in npm or () if isinstance(g, str)),
        "Cargo.toml": cargo,
        "pyproject.toml": uv,
        "go.mod": go,
    }


def _toml_list(text: str, *keys: str) -> tuple:
    """`data[k1][k2]…[kn]` as a tuple of strings, or () for anything else."""
    if tomllib is None or not text:
        return ()
    try:
        node = tomllib.loads(text)
    except Exception:
        return ()
    for key in keys:
        if not isinstance(node, dict):
            return ()
        node = node.get(key)
    return tuple(g for g in node or () if isinstance(g, str)) if isinstance(node, list) else ()


def build_package_map(root: Path) -> Dict[str, str]:
    """Return `{declared specifier: repo-relative posix dir}` for one repo tree.

    The root manifest maps to `""` (the repo root). Skipped: vendored trees and
    nested git checkouts — both hold manifests declaring someone else's packages.

    ponytail: the value is the manifest's own directory, not an entrypoint or a
    src/ layout probe — a subpath under it is joined verbatim and never stat'd.
    Upgrade to entrypoint resolution only if a measured bucket demands it.
    """
    root = Path(root)
    globs = _workspace_globs(root)
    pkgmap: Dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root).as_posix()
        rel = "" if rel == "." else rel
        if rel and (".git" in dirnames or ".git" in filenames):
            dirnames[:] = []  # a nested checkout is not this repo's source
            continue
        # sorted so "first declaration wins" below is deterministic across runs
        dirnames[:] = sorted(d for d in dirnames if d not in VENDOR_DIRS)
        for manifest in MANIFESTS:
            if manifest not in filenames:
                continue
            if rel and not any(fnmatch.fnmatch(rel, g) for g in globs[manifest]):
                continue  # no root workspace file declares this directory as ours
            for name in _names(manifest, _read(Path(dirpath) / manifest)):
                # First declaration wins: os.walk is top-down, so a shallower
                # manifest beats a deeper one for the same name — deterministic
                # only because dirnames is sorted below.
                pkgmap.setdefault(name, rel)
    return pkgmap
