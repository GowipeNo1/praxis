"""Reproducible-compilation attestation (ADR-0020, S-X4).

Compilation is deterministic by frozen invariant; this module records that fact
in a checkable artifact. `praxis build` writes an attestation into
`manifest.json` — a digest of every input the compiler read, the toolchain and
config it ran under, and the `brain_hash` that came out. `praxis verify
--recompute` re-runs the compiler over the same source and byte-compares.

The attestation lives in `manifest.json`, which `brain_hash` excludes, so
recording it cannot alter the sealed content it describes.

Scope, stated honestly: this gives verifiability to a party **with source
access** (they re-run the compiler themselves). Verification *without* source
access is exactly what ADR-0015's zkVM probe would have to add — that boundary
is the point of building this rung first.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from praxis.contracts.brain_manifest_contract import (
    BRAIN_FORMAT_VERSION,
    BRAIN_SCHEMA_VERSION,
)

ATTESTATION_VERSION = "1"

# The source kinds `praxis build` accepts — one per registered ingest connector
# (S-P2). Which files the compiler reads differs per kind, so digesting follows
# the connector's own enumeration rather than guessing.
KIND_DOCS = "docs"
KIND_CACHE = "cache"
KIND_SLACK = "slack"
KIND_CODE = "code"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_inputs(kind: str, source: Path) -> Dict[str, str]:
    """`{relpath: sha256}` for every file the compiler reads from `source`.

    Each kind reuses its connector's own enumeration (`Source.files`), so the
    digest set cannot drift from what was actually compiled. A file-shaped source
    (a Slack export ZIP) is keyed by its name, a dir-shaped one by relative path.
    """
    from praxis.connectors.sources import SOURCES

    source = Path(source)
    if kind not in SOURCES:
        raise ValueError(f"unknown source kind: {kind!r}")
    root = source if source.is_dir() else source.parent
    return {
        p.relative_to(root).as_posix(): _sha256(p.read_bytes())
        for p in SOURCES[kind].files(source)
    }


def digest_texts(texts: Dict[str, str], prefix: str = "") -> Dict[str, str]:
    """`{prefix+name: sha256}` for in-memory inputs (certified skills)."""
    return {f"{prefix}{name}": _sha256(content.encode("utf-8")) for name, content in texts.items()}


def current_config() -> Dict[str, object]:
    """The env switches that decide whether this compile is reproducible at all.

    An LLM tier in the loop makes the output model-dependent, so `deterministic`
    is False and the attestation says so — a reproducibility claim over a
    non-deterministic run would be a fabricated guarantee.
    """
    judge = bool(os.environ.get("PRAXIS_LLM_JUDGE"))
    backup = bool(os.environ.get("PRAXIS_LLM_BACKUP"))
    return {"llmJudge": judge, "llmBackup": backup, "deterministic": not (judge or backup)}


def current_toolchain() -> Dict[str, str]:
    """What compiled it — recorded, and reported when a verifier's differs."""
    return {
        "compilerVersion": BRAIN_FORMAT_VERSION,
        "schemaVersion": BRAIN_SCHEMA_VERSION,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "platform": sys.platform,
    }


def build_attestation(
    *,
    kind: str,
    source: Path,
    repo: str,
    inputs: Dict[str, str],
    brain_hash: str = "",
    config: Optional[Dict[str, object]] = None,
    link: Optional[str] = None,
) -> Dict[str, object]:
    """The attestation block, ready to embed in the manifest.

    `brain_hash` may be left empty: `write_artifact` stamps the real output hash,
    since only it knows the value before the manifest is written.
    """
    return {
        "attestationVersion": ATTESTATION_VERSION,
        # `link`: the permalink domain a link-bearing connector (slack_export)
        # was built with. It enters the compiled chunks, so `verify --recompute`
        # needs it to reproduce; None for connectors that carry their own URLs.
        "source": {"kind": kind, "path": str(source), "repo": repo, "link": link},
        "toolchain": current_toolchain(),
        "config": config if config is not None else current_config(),
        "inputDigests": inputs,
        "outputHash": brain_hash,
        # ADR-0009 identity, when the compiling machine states one. Never invented.
        "compiledBy": os.environ.get("PRAXIS_IDENTITY") or None,
    }


def compare_attestation(
    recorded: Dict[str, object],
    *,
    inputs: Dict[str, str],
    brain_hash: str,
    config: Optional[Dict[str, object]] = None,
) -> Tuple[List[str], List[str]]:
    """`(failures, notes)` from re-running the compiler.

    Failures are the gate: an input that changed/appeared/vanished, a config that
    would make the comparison meaningless, or an output hash that differs. Notes
    are the differences that legitimately vary between verifiers (toolchain,
    identity, source path) — reported so a mismatch elsewhere can be explained,
    never silently treated as a failure.
    """
    failures: List[str] = []
    notes: List[str] = []

    recorded_inputs: Dict[str, str] = dict(recorded.get("inputDigests") or {})
    for path in sorted(set(recorded_inputs) | set(inputs)):
        was, now = recorded_inputs.get(path), inputs.get(path)
        if was == now:
            continue
        if was is None:
            failures.append(f"input added since the attestation: {path}")
        elif now is None:
            failures.append(f"input missing: {path}")
        else:
            failures.append(f"input changed: {path} ({was[:12]}… -> {now[:12]}…)")

    recorded_config = dict(recorded.get("config") or {})
    actual_config = config if config is not None else current_config()
    if not recorded_config.get("deterministic", True):
        failures.append("the attested build ran with an LLM tier enabled — it is not reproducible")
    elif recorded_config != actual_config:
        failures.append(f"config differs: attested {recorded_config}, now {actual_config}")

    recorded_hash = recorded.get("outputHash")
    if recorded_hash != brain_hash:
        failures.append(f"brain_hash mismatch: attested {str(recorded_hash)[:12]}… -> got {brain_hash[:12]}…")

    recorded_toolchain = dict(recorded.get("toolchain") or {})
    if recorded_toolchain != current_toolchain():
        notes.append(f"toolchain differs: attested {recorded_toolchain}, now {current_toolchain()}")
    if recorded.get("compiledBy"):
        notes.append(f"attested by {recorded['compiledBy']}")

    return failures, notes
