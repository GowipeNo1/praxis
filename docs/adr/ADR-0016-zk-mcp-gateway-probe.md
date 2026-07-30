# ADR-0016 — zk-MCP security gateway: probe the threat model before the cryptography

## Status

Proposed (2026-07-29). Companion to ADR-0015; same founder decision to bring forward Year-2-or-later research as a bounded Year-1 probe. Not baselined RED — this ADR scopes the question, it does not authorize implementation.

## Context

The rejected blueprint (`SESSION_NOTES_2026-07-29.md`) proposed a proxy between local dev environments and external LLM providers that intercepts agent tool-call payloads, checks them against DLP policy, and generates a zero-knowledge proof of compliance without exposing raw source to the provider.

Before scoping any zero-knowledge cryptography, the reuse ladder (`CLAUDE.md` invariant 5) requires asking a cheaper question first: **does this threat model need a zero-knowledge proof at all, or does a deterministic policy filter already solve it?** ADR-0006 already keeps compilation local and serves only the sealed artifact — that data path is closed. The threat this gateway targets is a *different* one: an agent's live tool-call payload (during use, not during compile) leaking sensitive content to whichever external LLM the agent is talking to. That's a request-inspection problem, not obviously a cryptographic-proof problem.

## Decision

**Phase 0 (this ADR's scope): does a deterministic gate suffice?**

1. Define a concrete, testable threat: an agent tool-call payload containing raw file content or credentials beyond what a certified skill's scope permits.
2. Build a bounded test set — N known-bad payloads (should be blocked) and N known-good payloads (should pass) — drawn from realistic MCP tool-call shapes.
3. Test whether a deterministic policy filter (allow/deny rules on payload shape and content patterns, no cryptography) catches all bad payloads without false-positiving on good ones.

**Only if Phase 0 fails** — i.e., the distinction between "safe to send" and "not safe to send" genuinely can't be made deterministically and needs a proof that a hidden policy was honored without revealing the policy or the payload — does a zero-knowledge design become the next probe. This ADR does not authorize that phase; it authorizes finding out whether it's needed.

**Explicitly out of scope:** the zkVM compilation piece (ADR-0015, separate and independent), any actual proxy deployed in front of real agent traffic, any claim in product materials that this exists.

## Eval-first gate

1. Phase 0 test set (bad/good payloads) with a labeled ground truth, checked into the eval harness.
2. Deterministic filter's precision/recall against that set, measured and recorded — not assumed.
3. If precision/recall is insufficient, document *specifically* what class of payload the deterministic filter can't distinguish — that becomes the actual spec for a ZK phase, if one is pursued.

## Consequences

- **If Phase 0 succeeds:** the entire zk-MCP gateway collapses to a deterministic policy filter — no cryptography needed, a much smaller and more defensible build, no research risk.
- **If Phase 0 fails:** a precise, evidence-backed problem statement for a ZK design, instead of the blueprint's unmeasured "generates a zero-knowledge proof of compliance."
- Either outcome is real information; both are cheaper than starting with the cryptography.

## Enforcement points

None yet — next artifact is the Phase 0 test set and the deterministic filter, baselined RED first per the sprint gate.
