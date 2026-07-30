# ADR-0021 — Merkle-sealed brain: partial verification without the whole artifact

## Status

Accepted (2026-07-30). Built and gated in the same session (S-X1, `docs/SPRINTS.md`); the eval was baselined RED at collection before `praxis.brain.merkle` existed.

## Context

The ADR-0003 seal is a single sha256 over every file in the artifact. It answers "is this whole artifact intact?" and it can only be checked by a party holding the whole artifact.

That is the wrong shape for the consumer we actually ship to. S-F's fileless `connect --remote` agent never downloads a brain: it asks the hosted gateway for one skill and is handed back some text. Under ADR-0006 our cloud serves a sealed artifact statelessly — but from the agent's side, `brainHash` proves nothing about the four kilobytes it just received. The honest description of that consumer today is: it trusts the gateway.

Verification of one item against a commitment to many is the textbook use of a Merkle tree, and the mechanism is stdlib `hashlib` (reuse-ladder rung 2). What was missing was the commitment, not the algorithm.

## Decision

1. **A Merkle root is sealed *alongside* `brainHash`, never replacing it.** `manifest.merkleRoot` covers exactly the file set `brainHash` covers (`_collect_hashable_files`), ordered by path so it is build-order-independent. Two seals with different jobs: the hash proves the artifact was not repackaged; the root lets one file be proved without the artifact.

2. **`load_artifact(verify=True)` fails closed on either.** A root mismatch raises `BrainError` even when `brainHash` checks out — which is reachable, because `manifest.json` is outside `brainHash` by construction, so the root can be edited without disturbing the hash.

3. **Backward compatible.** A pre-S-X1 artifact carries no `merkleRoot` and remains governed by `brainHash` alone; verification skips a check it has no commitment for rather than rejecting old brains.

4. **Tree shape follows RFC 6962**, and both deviations from the naive construction are load-bearing:
   - **Domain separation.** Leaves are hashed under a `0x00` prefix, internal nodes under `0x01`, so an internal node's digest can never be replayed as a leaf.
   - **Odd nodes are promoted, not duplicated.** Duplicating the last node (the Bitcoin construction) lets two different file sets produce the same root — CVE-2012-2459. Promotion does not.

5. **The path is bound into the leaf** (`sha256(0x00 ‖ path ‖ 0x00 ‖ content)`). Real bytes with a real proof therefore cannot be re-served under a different, more privileged skill name — the forgery a path-free leaf would allow.

6. **`verify_inclusion` returns `False`, never raises.** A malformed or hostile proof is a verification failure, not a traceback in the consumer's process.

## Consequences

**What this buys.** A consumer holding nothing but the root and a log-size proof can verify a served skill — the mechanism S-X2 needs before an *answer* (rather than an artifact) can be made verifiable, and the first structural answer to "what stops your hosted gateway lying?".

**What it does not buy, and must not be described as buying.** The root is a commitment, not an authenticity claim: it says a skill belongs to the artifact whose root you hold, and says nothing about where you got that root. A consumer trusting a root the same gateway handed it has gained nothing. Distribution of the root out-of-band — the transparency log (S-X3) or a signed manifest — is what closes that, and it is not in this ADR.

**Scope shipped.** `merkleRoot` is sealed by both `write_artifact` and `package_artifact_in_memory` (the pushed artifact is what the gateway serves), and `inclusion_proof_for(brain_dir, rel_path)` produces `{path, content, proof, root}`. MCP responses do **not** yet carry proofs — that is S-X2's gate, deliberately not pre-empted here.
