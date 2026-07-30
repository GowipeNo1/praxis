"""Import resolution: specifier extraction + strategy-banded confidence (S-G1).

Replaces the flat `confidence=0.9` the tree-sitter provider used to stamp on every
claim. A claim now says *how* it was resolved (`metadata["resolution_strategy"]`)
and carries the confidence that strategy earns. Strategy chain modelled on
codebase-memory-mcp's `cbm_registry_resolve` / `cbm_pipeline_resolve_relative_import`
(MIT, cataloged in docs/reference/codebase-memory-mcp-borrowable-patterns.md);
stdlib only, no new dependency.

The returned specifier is always a verbatim slice of the source line, never a
rewrite — ADR-0001 requires the claim `object` to be a substring of its evidence.
The resolved path lives in metadata, where it is free to be normalized.
"""
from __future__ import annotations

import posixpath
import re
from typing import Dict, Optional, Tuple

# strategy → confidence band. Import strategies first, then the two ways a
# definition's name is recovered from the parse tree.
STRATEGY_CONFIDENCE = {
    "relative-path": 0.95,   # normalizes to an in-repo path
    "package-manifest": 0.90,  # bare, but an in-repo manifest declares it (S-G2)
    "ambiguous": 0.60,       # relative, but escapes the repo root
    "external": 0.50,        # bare, and no manifest in this repo declares it
    "raw-text": 0.40,        # no specifier recoverable — whole statement kept
    "field-name": 0.95,      # grammar gave us a `name` field
    "child-scan": 0.80,      # name guessed from the first identifier child
}

_QUOTED = re.compile(r"""['"]([^'"\n]+)['"]""")
_ANGLE = re.compile(r"<([^>\n]+)>")
_BARE = re.compile(r"(?:import|use|from|require)\s+(?:static\s+)?([A-Za-z_@][\w.:*/@-]*)")


def import_specifier(statement: str) -> Optional[str]:
    """Pull the module specifier out of an import statement, verbatim.

    Handles the three shapes the bundled grammars produce: quoted (TS/JS/Go/C),
    angle-bracketed (C/C++ system include), and bare dotted/`::` paths (Java/Rust).
    """
    for pattern in (_QUOTED, _ANGLE, _BARE):
        m = pattern.search(statement)
        if m:
            return m.group(1)
    return None


def _from_package_map(
    specifier: str, package_map: Dict[str, str],
) -> Optional[str]:
    """Longest declared prefix wins, so `@myorg/ui` cannot swallow `@myorg/ui-icons`."""
    for name in sorted(package_map, key=len, reverse=True):
        for sep in ("/", "::"):
            if specifier == name or specifier.startswith(name + sep):
                rest = specifier[len(name):].lstrip("/:").replace("::", "/")
                return posixpath.join(package_map[name], rest) if rest else package_map[name]
    return None


def resolve_import(
    specifier: str, importing_path: str, *, relative: Optional[bool] = None,
    package_map: Optional[Dict[str, str]] = None,
) -> Tuple[str, Optional[str], float]:
    """Return `(strategy, resolved_path_or_None, confidence)` for one specifier.

    `relative` overrides the leading-dot heuristic — a quoted C include is
    relative to the including file even though it has no `./` prefix.
    `package_map` (S-G2, `package_map.build_package_map`) is consulted for bare
    specifiers before they fall to `external`; without one the behaviour is
    exactly S-G1's.
    """
    is_relative = specifier.startswith(".") if relative is None else relative
    if not is_relative:
        resolved = _from_package_map(specifier, package_map) if package_map else None
        if resolved is not None:
            return "package-manifest", resolved, STRATEGY_CONFIDENCE["package-manifest"]
        return "external", None, STRATEGY_CONFIDENCE["external"]

    resolved = posixpath.normpath(
        posixpath.join(posixpath.dirname(importing_path), specifier)
    )
    if resolved.startswith("..") or resolved in (".", ""):
        # climbs above the repo root we were handed — honestly unresolvable
        return "ambiguous", None, STRATEGY_CONFIDENCE["ambiguous"]
    return "relative-path", resolved, STRATEGY_CONFIDENCE["relative-path"]
