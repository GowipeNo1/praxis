# ADR-0020 — Reproducible-compilation attestation: the rung below the zkVM

## Status

Accepted (2026-07-30). Built and gated in the same session (S-X4, `docs/SPRINTS.md`); the eval was baselined RED before the manifest field existed. Schema: `docs/attestation-schema.md`.

## Context

Compilation is deterministic by frozen invariant (`CLAUDE.md` 6, ADR-0005/0006) and `artifact.py`'s module docstring already promises byte-identical rebuilds. But that promise was only checkable by someone who happened to own both artifacts and knew to diff them: nothing in a shipped brain said *which inputs* produced it, under *what* compiler and config. A consumer asking "is this the artifact my source compiles to?" had to be told the answer rather than check it.

ADR-0015 proposes the strong form of the same question — verify the compilation *without* source access, via a zkVM receipt — and deliberately leaves the probe's target boundary open. Guessing at that boundary before the cheap rung exists gets the probe's scope wrong.

The reuse ladder (`CLAUDE.md` gate rule 5) points at the cheap rung first: everything needed already exists. `_collect_hashable_files` + `_compute_hash` seal the output (ADR-0003); `package_artifact_in_memory` recomputes a hash without touching disk; `local_docs._iter_doc_files` already enumerates exactly what the docs connector reads. What was missing was a record, not a mechanism.

## Decision

1. **`praxis build` emits an attestation** into `manifest.json`: `inputDigests` (sha256 per input file the compiler read, including certified skills folded into the artifact), `toolchain`, `config`, `source`, `outputHash`, optional `compiledBy`. Full schema and per-field comparison rules: `docs/attestation-schema.md`.

2. **It lives in the manifest, which `brainHash` excludes.** Recording how an artifact was compiled therefore cannot change the artifact — the seal semantics of ADR-0003 are untouched, and old brains without an attestation still load. Asserted, not assumed: `test_attestation_does_not_change_brain_hash`.

3. **`praxis verify [--recompute]`** is the checking surface. Bare `verify` is the ADR-0003 seal check. `--recompute` re-derives the input digests, recompiles through the same connector, and compares `inputDigests`, `config`, and `outputHash`, naming every divergent input. It reuses `package_artifact_in_memory`, so verifying never writes into the artifact under test.

4. **Reproducibility is claimed only where it holds.** `config.deterministic` is false whenever an LLM tier (`PRAXIS_LLM_JUDGE` / `PRAXIS_LLM_BACKUP`) was in the loop, and `--recompute` then fails outright instead of comparing hashes it has no right to expect to match. Toolchain and identity differences are reported as notes, never as failures — a verifier legitimately differs there, and a real divergence surfaces as an `outputHash` mismatch.

5. **Identity is never invented.** `compiledBy` is populated from `PRAXIS_IDENTITY` when the compiling machine states one, and is `null` otherwise. ADR-0009's approver stamping lives in the client repo (`praxis-cli`), not here; this ADR does not claim it.

## Consequences

**What this buys.** Third-party verifiability *today*, for any party with source access, using zero new dependencies (stdlib `hashlib` only). And it defines ADR-0015's probe boundary precisely rather than by guesswork: the zkVM's job is exactly the delta — verification *without* source access, and attestation of the toolchain itself. What is left uncovered is now a measured line, not an estimate.

**Honest limits.**
- **Source access is required.** This is not a zero-knowledge proof and must never be described as one.
- **The toolchain is recorded, not attested.** A modified compiler on the verifier's machine yields a mismatch, not an explanation of one.
- **Cross-machine determinism is tested across processes, not across platforms.** `test_independent_compiles_agree` varies cwd, `HOME`/`TMP`, both stores, and the absolute source path across two subprocesses; OS and interpreter build are not varied, and that residual is recorded as untested in `SHARED_TASK_NOTES.md` rather than papered over.
- **`--cache` inputs are digested by directory sweep** (every file under the cached-threads dir) rather than by the connector's own enumeration, since dispatch reads an index plus per-thread files. That is a superset of what is compiled: it can over-report a change, never under-report one — the safe direction.

## Alternatives rejected

- **Wait for ADR-0015.** Leaves the cheap, shippable form of the guarantee unbuilt for months and leaves the probe unscoped. Rung 1 of the ladder, skipped.
- **Put the attestation inside the seal.** Circular: the attestation carries the output hash. Excluding `manifest.json` was already the design.
- **Sign the attestation now.** Signing needs the key story ADR-0018 probes (S-IN3a); an unsigned attestation is already checkable by recomputation, and a signature added later is additive.
