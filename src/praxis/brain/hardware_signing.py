"""Hardware-key certification signing (ADR-0018, S-IN3a).

ADR-0009 recorded its own ceiling in prose: *"the approver is whoever holds the
local profile — this is attributable local identity, not cryptographic
non-repudiation. A determined operator can edit their own `profile.json` before
approving."* This module raises that bar. A certified skill may carry a
WebAuthn/FIDO2 assertion produced by a physical authenticator over the skill's
own bytes, and any verifier can check it later with no key present.

The signed payload is the certified file **minus its own `hw_*` lines** — so the
assertion covers `approved_by` / `approved_at` / `device_id` and the whole body,
including every evidence permalink. Editing any of them breaks the signature.

Why this is a second, independent check and not a duplicate of the ADR-0003
seal: the brain hash proves the *artifact* wasn't altered after packaging, and
whoever repackages the brain can recompute it. The signature proves a specific
registered authenticator touched *these bytes*, and cannot be recomputed by
anyone who doesn't hold the key.

Scope, stated honestly (ADR-0018's own out-of-scope clause): this raises the bar
on *who could have produced the approval* — possession of the physical key. It
does not prove the human understood what they signed, and it changes nothing for
workspaces that don't opt in: an unsigned certified skill reports `UNSIGNED`,
not invalid, and today's ADR-0009 path is untouched.

`fido2` (BSD-2-Clause, Yubico) + `cryptography` (Apache-2.0/BSD-3) do the COSE
parsing and ECDSA verification — no hand-rolled crypto, per the reuse ladder.
Both are the `hardware` extra: the core stays installable without them, and only
`verify_signature` on an actually-signed skill needs them.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Dict, Optional, Tuple

SIGNATURE_VERSION = "1"

#: `verify_signature` outcomes. UNSIGNED is a legitimate state, not a failure.
SIGNED = "signed"
UNSIGNED = "unsigned"

#: The frontmatter keys the stamp owns. Excluded from the signed payload, so the
#: signature can live in the same file it covers.
_FIELDS = (
    "hw_credential_id",
    "hw_public_key",
    "hw_client_data",
    "hw_authenticator_data",
    "hw_signature",
)


class SignatureError(Exception):
    """A signature is present and does not check out, or policy required one."""


# ── base64url, WebAuthn's convention (unpadded) ─────────────────────────────────

def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64decode(text: str, what: str) -> bytes:
    text = text.strip()
    if not text:
        raise SignatureError(f"{what} is empty")
    try:
        return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except Exception as exc:  # binascii.Error and friends — fail closed
        raise SignatureError(f"{what} is not valid base64url: {exc}") from exc


# ── the signed payload ──────────────────────────────────────────────────────────

def _split_frontmatter(md: str) -> Tuple[int, int]:
    """`(open, close)` line indices of the frontmatter block, or `(-1, -1)`."""
    lines = md.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return -1, -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return 0, i
    return -1, -1


def signing_payload(md: str) -> bytes:
    """The exact bytes a signature covers: `md` with its own `hw_*` lines removed.

    Applied to an unsigned skill this is the file itself, so signing is
    `payload -> assertion -> stamp` with no re-canonicalisation step that could
    drift between signer and verifier.
    """
    kept = [ln for ln in md.splitlines(keepends=True) if not ln.startswith(_FIELDS)]
    return "".join(kept).encode("utf-8")


def signing_challenge(md: str) -> bytes:
    """The WebAuthn challenge for `md`: sha256 over the signed payload."""
    return hashlib.sha256(signing_payload(md)).digest()


def is_signed(md: str) -> bool:
    return any(f"\n{field}:" in f"\n{md}" for field in _FIELDS)


def _read_fields(md: str) -> Dict[str, str]:
    open_i, close_i = _split_frontmatter(md)
    lines = md.splitlines()[open_i + 1 : close_i] if close_i > 0 else md.splitlines()
    found: Dict[str, str] = {}
    for line in lines:
        key, sep, value = line.partition(":")
        if sep and key in _FIELDS:
            found[key] = value.strip()
    return found


# ── stamping ────────────────────────────────────────────────────────────────────

def stamp_signature(
    md: str,
    *,
    credential_id: bytes,
    public_key: bytes,
    client_data: bytes,
    authenticator_data: bytes,
    signature: bytes,
) -> str:
    """Inject a FIDO2 assertion into the skill's frontmatter (ADR-0018 §2).

    Sits next to the ADR-0009 `approved_by` / `approved_at` / `device_id` stamp
    and, like it, travels into the brain's `skills/` namespace and is sealed by
    the ADR-0003 hash.
    """
    if is_signed(md):
        raise SignatureError("already signed — re-signing would orphan the first assertion")
    stamp = "".join(
        f"{key}: {_b64encode(value)}\n"
        for key, value in (
            ("hw_credential_id", credential_id),
            ("hw_public_key", public_key),
            ("hw_client_data", client_data),
            ("hw_authenticator_data", authenticator_data),
            ("hw_signature", signature),
        )
    )
    open_i, close_i = _split_frontmatter(md)
    if close_i < 0:
        raise SignatureError("no frontmatter to stamp — a certified skill always has one")
    lines = md.splitlines(keepends=True)
    return "".join(lines[:close_i]) + stamp + "".join(lines[close_i:])


# ── the registry of authenticators this workspace trusts ────────────────────────

def load_registry(path: Path) -> Dict[str, Dict[str, str]]:
    """`{credential_id_b64: {publicKey, label, ...}}`, or `{}` if unregistered."""
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("credentials", {})


def register_credential(
    path: Path,
    *,
    credential_id: bytes,
    public_key: bytes,
    label: str,
    registered_by: Optional[str] = None,
    registered_at: Optional[str] = None,
) -> str:
    """Trust an authenticator for this workspace. Returns its b64url id.

    The registry answers "is this a key we know?" — the question an embedded
    public key cannot answer, since a forger can embed their own.
    """
    path = Path(path)
    registry = load_registry(path)
    cid = _b64encode(credential_id)
    registry[cid] = {
        "publicKey": _b64encode(public_key),
        "label": label,
        "registeredBy": registered_by,
        "registeredAt": registered_at,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"signatureVersion": SIGNATURE_VERSION, "credentials": registry}, indent=2),
        encoding="utf-8",
    )
    return cid


# ── verification ────────────────────────────────────────────────────────────────

def verify_signature(
    md: str,
    *,
    registry: Optional[Path] = None,
    require_signature: bool = False,
) -> Tuple[str, str]:
    """Check the assertion on a certified skill. `(status, detail)`.

    Returns `(UNSIGNED, ...)` for an ADR-0009-only skill unless
    `require_signature` (the workspace policy switch of ADR-0018 §3). Raises
    `SignatureError` on any signature that is present and does not check out —
    fail-closed, like the faithfulness gate.
    """
    if not is_signed(md):
        if require_signature:
            raise SignatureError(
                "workspace policy requires a hardware-key signature; this skill has none"
            )
        return UNSIGNED, "no hardware-key signature (ADR-0009 local-profile attribution only)"

    fields = _read_fields(md)
    missing = [f for f in _FIELDS if f not in fields]
    if missing:
        raise SignatureError(f"incomplete signature stamp — missing {', '.join(missing)}")

    credential_id = _b64decode(fields["hw_credential_id"], "hw_credential_id")
    public_key = _b64decode(fields["hw_public_key"], "hw_public_key")
    client_data = _b64decode(fields["hw_client_data"], "hw_client_data")
    authenticator_data = _b64decode(fields["hw_authenticator_data"], "hw_authenticator_data")
    signature = _b64decode(fields["hw_signature"], "hw_signature")

    # 1. the challenge binds the assertion to THESE bytes. Checked before the
    #    crypto so a tampered file reports what actually changed.
    try:
        challenge = json.loads(client_data.decode("utf-8")).get("challenge")
    except Exception as exc:
        raise SignatureError(f"hw_client_data is not WebAuthn clientDataJSON: {exc}") from exc
    expected = _b64encode(signing_challenge(md))
    if challenge != expected:
        raise SignatureError(
            "signed content differs from this file — the signature covers other bytes "
            f"(challenge {str(challenge)[:12]}… vs {expected[:12]}…)"
        )

    # 2. the authenticator is one this workspace registered, with the same key.
    if registry is not None:
        known = load_registry(registry)
        entry = known.get(_b64encode(credential_id))
        if entry is None:
            raise SignatureError(
                f"credential {_b64encode(credential_id)[:12]}… is not registered in this workspace"
            )
        if entry.get("publicKey") != _b64encode(public_key):
            raise SignatureError(
                "embedded public key does not match the registered one for this credential"
            )

    # 3. real ECDSA over authData || sha256(clientData) — WebAuthn's signed input.
    try:
        from fido2 import cbor
        from fido2.cose import CoseKey
    except ImportError as exc:  # pragma: no cover - depends on install extras
        raise SignatureError(
            "this skill carries a hardware-key signature but the `hardware` extra is not "
            "installed — install `praxis-core[hardware]` to verify it (refusing to skip the check)"
        ) from exc
    try:
        cose = CoseKey.parse(cbor.decode(public_key))
    except Exception as exc:
        raise SignatureError(f"hw_public_key is not a COSE key: {exc}") from exc
    try:
        cose.verify(authenticator_data + hashlib.sha256(client_data).digest(), signature)
    except Exception as exc:
        raise SignatureError(f"signature does not verify: {exc}") from exc

    return SIGNED, f"verified against credential {_b64encode(credential_id)[:12]}…"
