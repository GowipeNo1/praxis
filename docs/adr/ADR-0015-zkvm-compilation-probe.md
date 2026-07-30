# ADR-0015 — zkVM-backed compilation: a bounded probe, not a rewrite

## Status

Proposed (2026-07-29). Founder decision to bring forward one Year-2 research item (see `docs/STRATEGY_5Y.md`, amended same date) as a timeboxed Year-1 probe. Not yet baselined RED per the sprint gate — this ADR authorizes scoping and eval design, not implementation.

## Context

`docs/STRATEGY_5Y.md`'s Year 2 gate lists a provisional patent on the compilation method (verbatim-bound claims, cryptographic sealing, named-human certification, drift detection) as the deep-tech IP item, filed as a Computer Related Invention under Section 3(k) — scoped to the *existing* mechanism (ADR-0001/0003/0009), not to unbuilt cryptography (see `SESSION_NOTES_2026-07-29.md` for the reasoning that rejected a zkVM/zk-MCP/neuro-symbolic/hardware-key bundle as premature roadmap items).

The founder has now decided to bring the zkVM piece forward as research, not as a claim the product makes today. The question a zkVM receipt would answer: *can a third party verify that the compiler kernel's substring-check (ADR-0001) actually ran, and ran correctly, without re-running the compilation themselves and without seeing the source?* Today that guarantee is "trust it because it runs locally and the code is auditable" — a zkVM receipt would make it "verify this cryptographically," which is a stronger claim, if it's real.

This ADR does not decide that the stronger claim is worth shipping. It decides what a probe must prove before that question is even askable.

## Decision

**Scope of the probe (bounded, timeboxed — not the full architecture described in the rejected blueprint):**

1. **One function, not the whole compiler.** Target only the ADR-0001 substring-check (`claim.object in chunk.text`) — the smallest, most mechanically simple invariant in the pipeline. Do not attempt to prove the distiller, the judge tier, or the seal in this probe.
2. **One zkVM, chosen by a spike, not a commitment.** Evaluate SP1 (Succinct Labs) against RISC Zero for: (a) Rust toolchain fit with the existing Python kernel — likely requires a Rust reimplementation of just the substring-check, not the surrounding pipeline, (b) proving time for a representative batch of claims, (c) receipt size.
3. **A verifiable receipt for one representative extraction run**, checked by a standalone verifier script that does *not* re-run the extraction — this is the actual thing being tested, not "does zkVM tooling exist."
4. **No production integration in this ADR's scope.** The cloud gateway (`brain/artifact.py`, `cloud/gateway.py`), `praxis build`, and the served artifact format are untouched. If the probe succeeds, integrating it into the real pipeline is a separate ADR and sprint.

**Explicitly out of scope for this probe** (each was rejected as a bundled pivot in `SESSION_NOTES_2026-07-29.md` and stays rejected until this probe, or a later one, earns them individually):
- The zk-MCP security gateway (DLP proxy between local dev and external LLM providers).
- The neuro-symbolic AST validation engine.
- Hardware-key (YubiKey/Secure Enclave) signing of certifications.

## Eval-first gate (must be baselined RED before any implementation)

Per `CLAUDE.md` gate rule 1 — capability + regression evals before implementation:

1. A verifier (given only the receipt + the public claim text, no source access) accepts a genuine receipt and rejects a tampered one (claim text altered post-proof).
2. Proving time and receipt size measured on a representative batch (reuse the cached ruff corpus already used for ADR-0001/0002 evals) — recorded, not assumed.
3. The Rust reimplementation of the substring-check is itself faithfulness-tested against the existing Python implementation's behavior on the same corpus (same accept/reject decisions) — a zkVM proof of a buggy reimplementation proves nothing useful.

## Consequences

- **Positive, if the probe succeeds:** a real, measured answer to "can this specific invariant be cryptographically verified without re-running it," with actual numbers (proving time, receipt size) instead of the blueprint's unmeasured claims.
- **Cost:** Rust toolchain work with no reuse from the existing Python kernel; a research spike with a real kill criterion (see `STRATEGY_5Y.md`'s Year 1 amendment) — if proving time or receipt size make this impractical for a real repo's claim volume, the item drops back to Year 2+.
- **Not a claim change:** until this probe succeeds *and* a follow-up ADR authorizes production integration, nothing in the served product, the pitch, or any grant application may claim zkVM-verified compilation. `CLAUDE.md` invariant 3 (only real, measured numbers) applies to this exactly as it does to extraction precision.

## Enforcement points

- No code yet — this ADR is the scoping document. Next artifact is the eval harness (item 1 above), baselined RED, per the sprint gate.
