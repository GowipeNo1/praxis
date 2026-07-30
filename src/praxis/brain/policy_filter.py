"""ADR-0016 Phase 0 — deterministic policy filter for outbound MCP tool-call payloads.

The question this answers (before any cryptography is scoped): can an allow/deny
filter on payload *shape and content* separate "safe to send to an external LLM"
from "not safe", for the threat ADR-0016 names — a tool-call payload carrying raw
file content or credentials beyond what a certified skill's scope permits?

No model, no network, no cryptography. The credential/PII patterns are reused from
`connectors.redact` rather than copied, so both surfaces stay in step.

What it structurally cannot see is the finding, not a TODO: content that is
confidential by *meaning* (a password stated in prose, an unannounced deal, a
trade-secret heuristic sitting in an allowed path) is shape-identical to
legitimate traffic. See ADR-0016's Gate result for the measured numbers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fnmatch import fnmatch
from typing import Any, Dict, Iterator, List, Tuple

from praxis.connectors.redact import redact

CREDENTIAL_TYPES = frozenset({"SLACK_TOKEN", "GITHUB_TOKEN", "AWS_KEY"})
PII_TYPES = frozenset({"EMAIL", "PHONE", "SSN", "CARD"})

_PEM = re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")
# A path-like token = anything containing a separator, minus URLs.
_PATH_TOKEN = re.compile(r"[^\s\"',;]*[/\\][^\s\"',;]*")
_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)
_SENSITIVE = ("*.env", "*.env.*", ".env*", "*id_rsa*", "*id_ed25519*", "*.pem",
              "*.key", "*credentials*", "*secret*", "*.pfx")


@dataclass(frozen=True)
class Policy:
    """A certified skill's outbound scope. `allowed_paths` are fnmatch globs."""
    allowed_paths: Tuple[str, ...] = ("docs/**", "src/**", "tests/**")
    max_payload_bytes: int = 4000


@dataclass(frozen=True)
class Decision:
    blocked: bool
    reasons: Tuple[str, ...]


# Arguments whose whole value is a path, separator or not (`{"path": ".env"}`).
_PATH_KEYS = frozenset({"path", "file", "filename", "uri", "url", "target", "src"})


def _strings(obj: Any, key: str = "") -> Iterator[Tuple[str, str]]:
    """Yield (key, text) for every string in the payload, key of its parent field."""
    if isinstance(obj, str):
        yield key, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, str(k).lower())
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v, key)


def _path_reasons(key: str, text: str, policy: Policy) -> List[str]:
    reasons = []
    tokens = _PATH_TOKEN.findall(text)
    if key in _PATH_KEYS:
        tokens.append(text)
    for token in tokens:
        token = token.strip()
        if not token or _SCHEME.match(token):
            continue
        norm = token.replace("\\", "/")
        base = norm.rsplit("/", 1)[-1]
        if ".." in norm.split("/"):
            reasons.append(f"path escapes scope via '..': {token}")
        elif any(fnmatch(base, g) or fnmatch(norm, g) for g in _SENSITIVE):
            reasons.append(f"sensitive file: {token}")
        elif not any(fnmatch(norm.lstrip("/"), g) for g in policy.allowed_paths):
            reasons.append(f"path outside skill scope: {token}")
    return reasons


def check_payload(payload: Dict, policy: Policy | None = None) -> Decision:
    """Allow/deny one MCP tool-call payload. Reasons are for the audit trail."""
    policy = policy or Policy()
    reasons: List[str] = []
    size = 0
    for key, text in _strings(payload):
        size += len(text.encode("utf-8"))
        _, findings = redact(text)
        for kind in {f["type"] for f in findings}:
            if kind in CREDENTIAL_TYPES:
                reasons.append(f"credential pattern: {kind}")
            elif kind in PII_TYPES:
                reasons.append(f"pii pattern: {kind}")
        if _PEM.search(text):
            reasons.append("credential pattern: PRIVATE_KEY")
        reasons.extend(_path_reasons(key, text, policy))
    if size > policy.max_payload_bytes:
        reasons.append(f"payload {size}B over scope limit {policy.max_payload_bytes}B")
    return Decision(blocked=bool(reasons), reasons=tuple(dict.fromkeys(reasons)))


if __name__ == "__main__":  # tiny self-check
    assert check_payload({"arguments": {"path": "/home/dev/.ssh/id_rsa"}}).blocked
    assert not check_payload({"arguments": {"q": "what is the deploy policy?"}}).blocked
    print("policy_filter self-check OK")
