"""S-IN3a — hardware-key certification signing (ADR-0018).

ADR-0009 named its own ceiling: the approver is whoever holds the local profile.
These pin the hardening: a certified skill may carry a WebAuthn/FIDO2 assertion
over its own bytes, and a verifier can check it with no key present.

The three tests below are ADR-0018's eval gate, in order:

1. an unsigned skill is reported UNSIGNED (not invalid) — today's ADR-0009 path
   is untouched and stays usable;
2. a valid assertion verifies without the authenticator being present;
3. editing any signed byte — frontmatter or body — invalidates the signature,
   independently of the ADR-0003 brain hash.

**Honest limit of this suite:** the assertion is produced by a *software*
authenticator built here from `cryptography`'s ES256 — real WebAuthn-shaped
bytes and real ECDSA, so the verification path under test is the production one,
but nobody's finger touched a YubiKey inside pytest. The CTAP-HID leg (does a
real key produce an assertion this verifier accepts?) is **not yet verified on
physical hardware** — it is an open item in ADR-0018, not a passing test.
"""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

import pytest

pytest.importorskip("fido2", reason="hardware signing needs the `hardware` extra")

from praxis.brain.hardware_signing import (
    SIGNED,
    UNSIGNED,
    SignatureError,
    is_signed,
    register_credential,
    signing_challenge,
    signing_payload,
    stamp_signature,
    verify_signature,
)

CERTIFIED = (
    "---\n"
    "name: commit-style\n"
    "description: test\n"
    "approved_by: Ada Lovelace <ada@example.com>\n"
    "approved_at: 2026-07-30T00:00:00+00:00\n"
    "device_id: dev-1234abcd\n"
    "---\n\n"
    "# Commit style\n\n"
    "## Requirements\n\n"
    "- Commits must use the conventional format\n"
    "  — [evidence](https://example.com/CONTRIBUTING.md#L1-L2)\n"
)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


class SoftwareAuthenticator:
    """A stand-in for the physical key: same COSE/CTAP2 byte shapes, real ES256.

    Exists so the *verifier* is exercised end to end in CI. It is deliberately
    NOT importable from `praxis` — a software authenticator in the product would
    defeat the entire point of ADR-0018.
    """

    def __init__(self, credential_id: bytes = b"cred-0001") -> None:
        from cryptography.hazmat.primitives.asymmetric import ec
        from fido2 import cbor
        from fido2.cose import ES256

        self.credential_id = credential_id
        self._key = ec.generate_private_key(ec.SECP256R1())
        self.public_key = cbor.encode(ES256.from_cryptography_key(self._key.public_key()))

    def get_assertion(self, challenge: bytes, origin: str = "praxis://local") -> dict:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec

        client_data = json.dumps(
            {"type": "webauthn.get", "challenge": _b64(challenge), "origin": origin},
            separators=(",", ":"),
        ).encode("utf-8")
        # rp_id_hash(32) || flags(1, UP set) || counter(4) — CTAP2 authData
        authenticator_data = hashlib.sha256(b"praxis").digest() + b"\x01" + b"\x00\x00\x00\x07"
        signature = self._key.sign(
            authenticator_data + hashlib.sha256(client_data).digest(),
            ec.ECDSA(hashes.SHA256()),
        )
        return {
            "credential_id": self.credential_id,
            "public_key": self.public_key,
            "client_data": client_data,
            "authenticator_data": authenticator_data,
            "signature": signature,
        }


def _sign(md: str, auth: SoftwareAuthenticator) -> str:
    return stamp_signature(md, **auth.get_assertion(signing_challenge(md)))


# ── gate item 1: no key registered -> today's behaviour, untouched ──────────────

def test_unsigned_certified_skill_is_unsigned_not_invalid():
    assert is_signed(CERTIFIED) is False
    status, detail = verify_signature(CERTIFIED)
    assert status == UNSIGNED, detail
    # and it must not raise: an ADR-0009-only workspace stays fully usable.


def test_workspace_policy_can_require_a_signature(tmp_path):
    with pytest.raises(SignatureError):
        verify_signature(CERTIFIED, require_signature=True)


# ── gate item 2: verifiable without the authenticator present ───────────────────

def test_signed_skill_verifies_with_no_key_present():
    auth = SoftwareAuthenticator()
    signed = _sign(CERTIFIED, auth)
    del auth  # the key is gone; verification must still succeed
    status, detail = verify_signature(signed)
    assert status == SIGNED, detail


def test_signature_stamp_lives_in_the_frontmatter_and_keeps_adr0009_fields():
    signed = _sign(CERTIFIED, SoftwareAuthenticator())
    head, _, _ = signed.partition("\n---\n\n")
    for field in ("approved_by:", "device_id:", "hw_signature:", "hw_credential_id:"):
        assert field in head, field
    # the payload the signature covers excludes only the hw_* lines
    assert b"hw_signature" not in signing_payload(signed)
    assert b"approved_by: Ada Lovelace" in signing_payload(signed)


def test_registry_binds_the_signature_to_a_registered_credential(tmp_path):
    auth, other = SoftwareAuthenticator(), SoftwareAuthenticator(b"cred-9999")
    signed = _sign(CERTIFIED, auth)
    registry = tmp_path / "hardware_keys.json"

    register_credential(
        registry,
        credential_id=other.credential_id,
        public_key=other.public_key,
        label="somebody else's key",
    )
    with pytest.raises(SignatureError, match="not registered"):
        verify_signature(signed, registry=registry)

    register_credential(
        registry, credential_id=auth.credential_id, public_key=auth.public_key, label="ada's key"
    )
    assert verify_signature(signed, registry=registry)[0] == SIGNED


def test_registered_credential_with_a_swapped_public_key_is_refused(tmp_path):
    """Embedding the public key makes verification self-contained; the registry is
    what stops a forger simply embedding their OWN key alongside their own
    signature. Same credential id, different key -> refused."""
    auth, forger = SoftwareAuthenticator(), SoftwareAuthenticator()
    signed = _sign(CERTIFIED, forger)
    registry = tmp_path / "hardware_keys.json"
    register_credential(
        registry, credential_id=auth.credential_id, public_key=auth.public_key, label="ada's key"
    )
    with pytest.raises(SignatureError, match="public key"):
        verify_signature(signed, registry=registry)


# ── gate item 3: tamper detection, independent of the ADR-0003 seal ─────────────

@pytest.mark.parametrize(
    "old, new",
    [
        ("approved_by: Ada Lovelace <ada@example.com>", "approved_by: Mallory <m@example.com>"),
        ("device_id: dev-1234abcd", "device_id: dev-badbadba"),
        ("approved_at: 2026-07-30T00:00:00+00:00", "approved_at: 2020-01-01T00:00:00+00:00"),
        ("name: commit-style", "name: commit-style-v2"),
        ("- Commits must use the conventional format", "- Commits may use any format"),
        ("https://example.com/CONTRIBUTING.md#L1-L2", "https://evil.example/fake.md#L1-L2"),
    ],
)
def test_editing_a_signed_skill_invalidates_the_signature(old, new):
    signed = _sign(CERTIFIED, SoftwareAuthenticator())
    tampered = signed.replace(old, new)
    assert tampered != signed
    with pytest.raises(SignatureError):
        verify_signature(tampered)


def test_swapping_in_another_skills_signature_is_refused():
    """Lifting a valid assertion off one certified skill and pasting it onto
    another must fail — the signature is bound to the bytes, not to the file."""
    auth = SoftwareAuthenticator()
    signed = _sign(CERTIFIED, auth)
    other = CERTIFIED.replace("name: commit-style", "name: branch-policy")
    stolen = other.rstrip("\n") + "\n"
    hw = [ln for ln in signed.splitlines() if ln.startswith("hw_")]
    lines = stolen.splitlines(keepends=True)
    close = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    forged = "".join(lines[:close]) + "".join(f"{ln}\n" for ln in hw) + "".join(lines[close:])
    with pytest.raises(SignatureError):
        verify_signature(forged)


def test_truncated_or_garbage_signature_fields_fail_closed():
    signed = _sign(CERTIFIED, SoftwareAuthenticator())
    line = next(ln for ln in signed.splitlines() if ln.startswith("hw_signature:"))
    for broken in (f"{line[:-4]}", "hw_signature: !!!not-base64!!!", "hw_signature: "):
        with pytest.raises(SignatureError):
            verify_signature(signed.replace(line, broken))


# ── the signature survives the ADR-0003 seal (it is a second, separate check) ───

def test_signed_skill_travels_into_the_sealed_brain(tmp_path):
    from praxis.brain.artifact import load_artifact, write_artifact

    signed = _sign(CERTIFIED, SoftwareAuthenticator())
    brain = tmp_path / "brain"
    write_artifact(
        brain,
        workspace_id="ws",
        workspace_name="ws",
        repositories=[],
        entities=[],
        claims=[],
        relationships=[],
        skills={"commit-style.md": signed},
    )
    load_artifact(brain, verify=True)  # ADR-0003 seal holds over the signed bytes
    served = Path(brain / "skills" / "commit-style.md").read_text(encoding="utf-8")
    assert verify_signature(served)[0] == SIGNED
