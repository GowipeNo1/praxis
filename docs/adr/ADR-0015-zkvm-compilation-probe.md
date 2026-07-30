# ADR-0015 — zkVM-backed compilation: a bounded probe, not a rewrite

## Status

Probe RUN and CONCLUDED (2026-07-31, S-IN3d, `ece433b`). Proposed 2026-07-29; companion to ADR-0016/0017, same founder decision.

**Result: all three eval-gate clauses were cleared on a real, non-dev-mode RISC Zero 3.0.6 receipt — and the measured cost fires this ADR's own kill criterion, so the probe stays a probe.** A verifier holding only `{receipt, public claim text, image id}` — no source access, no re-run — accepts a receipt covering 100 proved claims and rejects an altered claim, a corrupted receipt, and the *thorough lie* (journal and public claims rewritten together at equal length, catchable only by `receipt.verify`). The Rust reimplementation agrees with the Python kernel on 121/121 corpus cases. **Cost, 12 CPU cores, `RISC0_DEV_MODE=0`:** 100 claims over 265,057 source bytes → **565.95s proving, 3,178,496 cycles, 4 segments, 1,106,640-byte receipt** — ≈5.7s and ≈11KB **per claim**, i.e. order 12 CPU-days and 2TB for a ~190K-claim brain. That is impractical for a real repo's claim volume, so per the Consequences below the item drops back to Year 2+ and **nothing in the product, the pitch or any grant application may claim zkVM-verified compilation.**

**Scope held.** One function (the ADR-0001 substring-check), one zkVM (RISC Zero, chosen over SP1 on toolchain fit: SP1 has no Windows path either and RISC Zero's `rzup` installed cleanly under WSL), and **no production integration** — `praxis build`, `brain/artifact.py`, `cloud/gateway.py` and the served artifact format are untouched; the probe is wired into nothing. **What the receipt does NOT prove:** the statement is *"I held a text whose SHA-256 is D and this claim occurs in it verbatim"* — D commits to evidence the verifier never sees, so a receipt proves the check ran, **not** that D is the real source chunk. Binding a digest to a real repo is ADR-0020's attestation; joining the two is unbuilt and would be a separate ADR.

Artifacts: `evals/zkvm_substring_batch.json`, `evals/zkvm_probe_result.json`, `evals/zkvm_receipt/`, `tools/zkvm_batch.py`, `tools/zkvm_probe/`, `tests/test_zkvm_probe.py` (baselined RED, 9 failing, before implementation).

---

Originally proposed (2026-07-29). Founder decision to bring forward one Year-2 research item (see `docs/STRATEGY_5Y.md`, amended same date) as a timeboxed Year-1 probe. Not yet baselined RED per the sprint gate — this ADR authorizes scoping and eval design, not implementation.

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
