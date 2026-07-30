"""Ingest-connector registry — the CLI's source list (S-P2).

*Shipped means reachable*: a connector that can compile a corpus gets a row
here, and that row is simultaneously

  - the `praxis build` / `praxis skills draft` option name,
  - the attestation's source `kind` (ADR-0020), and
  - the file set the attestation digests,

so the flag, the compile, and what gets hashed cannot drift apart.
`tests/test_connector_surface.py` fails if a connector with an `ingest()` ships
without a row (or without being routed through `dispatch`).
"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Source:
    """One ingest connector, as reached from the CLI."""

    name: str
    module: str
    help: str
    # False: the connector's third `ingest` argument is a permalink domain, not
    # a repo slug — passing the artifact label there would fabricate URLs.
    takes_repo: bool = True

    def ingest(self, path: Path, workspace: str, label: Optional[str]):
        """(documents, chunks) from this connector. Pure, offline, deterministic."""
        module = importlib.import_module(f"praxis.connectors.{self.module}")
        return module.ingest(Path(path), workspace, label)

    def files(self, path: Path) -> List[Path]:
        """Every file the connector reads — the attestation's digest set.

        Reuses each connector's own enumeration where it has one, so the digest
        set is what was actually compiled rather than a second guess at it.
        """
        return sorted(_FILES[self.name](Path(path)))


def _cache_files(path: Path) -> List[Path]:
    return [p for p in path.rglob("*") if p.is_file()]


def _doc_files(path: Path) -> List[Path]:
    from praxis.connectors.local_docs import _iter_doc_files

    return list(_iter_doc_files(path))


def _code_files(path: Path) -> List[Path]:
    from praxis.connectors.code_archaeology import _iter_code_files

    return list(_iter_code_files(path))


def _slack_files(path: Path) -> List[Path]:
    return [path]  # the export ZIP itself is the whole input


def _confluence_files(path: Path) -> List[Path]:
    from praxis.connectors.confluence import _iter_cache_files

    return list(_iter_cache_files(path))


def _jira_files(path: Path) -> List[Path]:
    from praxis.connectors.jira import _iter_cache_files

    return list(_iter_cache_files(path))


_FILES = {
    "cache": _cache_files,
    "docs": _doc_files,
    "slack": _slack_files,
    "code": _code_files,
    "confluence": _confluence_files,
    "jira": _jira_files,
}

SOURCES: Dict[str, Source] = {
    s.name: s
    for s in (
        Source("cache", "dispatch", "Cached forge threads dir (written by `praxis fetch`)."),
        Source("docs", "local_docs", "A repo's own markdown docs (offline, no LLM)."),
        # An export ZIP carries no permalinks: slack_export's third argument is
        # the team domain archive URLs are built from (`--team-domain`), and
        # omitting it means no url rather than a fabricated one.
        Source("slack", "slack_export", "A Slack workspace export ZIP (redacted at ingest).",
               takes_repo=False),
        Source("code", "code_archaeology", "A repo's own source comments (Python, offline)."),
        # Permalinks come from the cache's own recorded site url (written by
        # `praxis confluence fetch`), so no flag can point them at a wrong site.
        Source("confluence", "confluence",
               "A fetched Confluence space cache (`praxis confluence fetch`)."),
        # Same rule: permalinks come from the cache's own recorded site url
        # (written by `praxis jira fetch`), never from a flag.
        Source("jira", "jira",
               "A fetched Jira project cache (`praxis jira fetch`)."),
    )
}
