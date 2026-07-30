# ADR-0018 — Hardware-key certification signing

## Status

Proposed (2026-07-29). Companion to ADR-0015/0016/0017; same founder decision. Lowest research risk of the four — see Context.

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

## Enforcement points

None yet — next artifact is the eval harness (item 1 above), baselined RED per the sprint gate, then the `python-fido2` integration.
