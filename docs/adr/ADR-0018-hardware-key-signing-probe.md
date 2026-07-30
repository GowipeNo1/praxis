# ADR-0018 — Hardware-key certification signing

## Status

**Accepted and implemented (2026-07-30, S-IN3a)** — with one leg of the gate open, see Gate result below. Proposed 2026-07-29 as a companion to ADR-0015/0016/0017; same founder decision. Lowest research risk of the four — see Context.

## Context

ADR-0009 already names this exact gap as its own honest ceiling: *"the approver is whoever holds the local profile — this is attributable local identity, not cryptographic non-repudiation. A determined operator can edit their own `profile.json` before approving... Signed approvals are a post-YC escalation if a partner needs them."* Unlike the other three probes, this one isn't new speculative research — it's an already-anticipated hardening of an existing, named limitation, and the underlying mechanism (FIDO2/WebAuthn) is a mature, widely-supported standard with existing libraries, not novel cryptography to invent.

## Decision

Per the reuse ladder (`CLAUDE.md` invariant 5): use an existing FIDO2/WebAuthn library (e.g. `python-fido2`), not custom crypto.

**Scope:**
1. Extend `praxis skills approve` to optionally require a hardware-key touch (YubiKey or platform authenticator/Secure Enclave via WebAuthn) before certification completes.
2. On successful touch, embed the resulting signature alongside the existing `approved_by` / `approved_at` / `device_id` fields (ADR-0009) in the certified skill's frontmatter — before the file enters the ADR-0003 hash seal, same as the existing fields.
3. Approving *without* a registered hardware key falls back to today's behavior (local-profile attribution) unless a workspace policy requires hardware keys — this is additive, not a breaking change to ADR-0009.

**Explicitly out of scope:** any claim that this makes the *whole* accountability chain "non-repudiable" — it raises the bar on who could have produced the signature (requires possessing the physical key), it does not by itself prove the human intended what they signed, and it doesn't change ADR-0009's stated honest ceiling for workspaces that don't opt in.

## Eval-first gate

1. Approval without a registered key behaves exactly as today (regression test against existing ADR-0009 behavior).
2. Approval with a valid hardware-key touch embeds a verifiable signature; a verifier can confirm the signature without needing the key present.
3. Altering the frontmatter after signing invalidates the signature check (in addition to already breaking the ADR-0003 brain hash) — a genuine second, independent check, not a duplicate of the existing seal.

## Consequences

- **Positive:** directly closes a limitation ADR-0009 already named, using a standard mechanism, with no new cryptographic research risk.
- **Cost:** WebAuthn/FIDO2 integration work, and workspace-level policy for whether hardware keys are required or optional — a real but bounded scope, unlike the other three probes.
- **Not a claim change alone:** "non-repudiable" language should not appear in product materials until the eval gate above is green and a workspace has actually opted into requiring it.

## Gate result (S-IN3a, 2026-07-30)

Suites baselined RED first (`ModuleNotFoundError: praxis.brain.hardware_signing`; `ImportError: hardware_registry_path`), then implemented.

| Gate item | Result |
|---|---|
| 1. Approval without a registered key behaves exactly as today | **MET** — `praxis/tests/test_hardware_key_signing.py` (unsigned reports `UNSIGNED`, never raises) + `praxis-cli .../test_hardware_key_approval.py::test_approve_without_a_key_is_unchanged` (no `hw_*` fields). The pre-existing ADR-0009 suite `test_skill_approval_identity.py` is untouched and green. |
| 2. A valid touch embeds a signature a verifier can confirm without the key | **MET for the crypto, OPEN for the touch** — verification is real ECDSA over real WebAuthn-shaped bytes and succeeds after the signer is destroyed. But the assertion in both suites comes from a *software* authenticator injected at the `signer` seam: **no physical FIDO2 key was available on the machine that built this**, so the CTAP-HID path (`surfaces/cli/services/hardware_key.py`) has never executed. That is the open leg. |
| 3. Editing after signing invalidates the signature, independently of the seal | **MET** — six parametrised tamper cases (approver, device id, timestamp, skill name, a rule's text, an evidence permalink), plus signature-lifting between skills and truncated/garbage fields, all fail closed. Independence shown by `test_signed_skill_travels_into_the_sealed_brain`: the ADR-0003 seal verifies over the signed bytes and the signature check is a separate assertion on top. |

**Open item (founder, needs hardware):** plug in a FIDO2 key, run `praxis keys register --label "<name>"` then `praxis skills approve <skill> --hardware-key`, and confirm `praxis skills verify` reports `signed`. Until that has happened, no material may describe hardware-key certification as *exercised* — only as *implemented and verified against a software authenticator*.

### Design notes worth recording

- **What the signature covers:** the certified file minus its own `hw_*` lines — so `approved_by` / `approved_at` / `device_id` and every evidence permalink are inside the signed payload. The challenge is `sha256(payload)`, carried in `clientDataJSON` the way WebAuthn already carries challenges, so no custom signing scheme was invented.
- **Why a registry as well as an embedded public key:** embedding the COSE key makes verification self-contained (gate item 2's literal requirement). It cannot, alone, stop a forger who embeds *their own* key beside their own signature. `hardware_keys.json` beside the skills store is the allow-list that answers "may this authenticator certify here"; `verify_signature(registry=…)` refuses an unregistered credential and refuses a registered id whose public key was swapped.
- **Verify-before-consume:** the assertion is checked before the draft is deleted, so a failed touch is a no-op rather than a half-certified skill.
- **RP id `praxis.local`:** certification is a local governance act (ADR-0005/0006); there is no server to bind an origin to. A naming convention, not a security property.

## OSS adoption

`fido2` 2.2.1 (Yubico) — **BSD-2-Clause**, confirmed from the distribution's own `License` metadata at adoption, not from a directory listing. Pulls `cryptography` (Apache-2.0 OR BSD-3). Both permissive, both allowed by the `CLAUDE.md` gate rule 8. Declared as the optional `hardware` extra in both repos so the core still installs without them; `verify_signature` refuses to skip the check when a signature is present and the extra is missing, rather than silently passing.

## Enforcement points

- `src/praxis/brain/hardware_signing.py` — payload definition, stamping, registry, verification (fail-closed).
- `praxis-cli surfaces/cli/commands/skills.py` — `approve --hardware-key`, `skills verify`; `commands/keys.py` — `keys register` / `keys list`.
- `praxis-cli surfaces/cli/services/hardware_key.py` — the single CTAP-HID seam, deliberately thin because it is the part CI cannot reach.
