# ADR-0022 — Verifiable answers: every served claim carries its inclusion proof

- **Status:** Accepted
- **Date:** 2026-07-30
- **Sprint:** S-X2
- **Extends:** ADR-0021 (Merkle-sealed brain), ADR-0003 (artifact seal), ADR-0006 (hosted serving)

## Context

ADR-0021 made the *artifact* partially verifiable: a consumer holding the root
can check one file from a log-size inclusion proof. But the product surface is
not the artifact — it is the **answer**. `ask`, `search`, `skills`, and
`get_context` are what an agent actually consumes, and until now the honest
answer to *"what stops your hosted gateway from lying?"* was "nothing but our
good behaviour". Hosted serving is the default deployment (ADR-0006), so that
gap sat under the revenue path.

## Decision

**The answer proves itself.** Every served claim carries `{id, sealed,
merkle_path, root, certifier}` alongside its human-facing fields, and every
served skill carries `{merkle_path, root, certifier}`.

Three changes make that possible:

1. **Per-claim leaves.** The sealed tree is taken over `sealed_units(files)` —
   every artifact file **plus one leaf per claim**, keyed `claim/<id>`, whose
   bytes are that claim's line in `claims/claims.jsonl` verbatim. A file-level
   tree can only prove `claims.jsonl` as a whole, which would mean shipping
   every claim with every answer. The leaves are *derived* from the file, never
   stored twice, so there is no second source of truth to drift.

2. **Sealed bytes travel with the answer.** `sealed` is the exact leaf preimage.
   The consumer re-derives the leaf from it, and separately checks that the
   displayed fields (`object`, `subject`, `predicate`, `evidence_url`,
   `statement`) equal that record's own values. Without this cross-check a
   gateway could prove one claim while printing another.

3. **A standalone verifier.** `tools/verify_answer.py` — stdlib only, no praxis
   import, no network, no artifact access. Copy it anywhere.

**Trust model: the root is pinned out-of-band** (from `praxis push`, or a
previously verified artifact). Everything else in the response is untrusted and
must prove itself against that root. A response whose `root` field disagrees
with the pinned one is rejected before any hashing.

`certifier` is `manifest.attestation.compiledBy` (ADR-0009 identity) and is
`null` when the artifact states none — never invented.

## Consequences

- Trust moves from the gateway to the proof. A gateway that alters one word of
  a served claim is caught by the display cross-check; one that alters the
  sealed bytes as well is caught by the pinned root. Both are tested.
- **The root value changes.** An artifact sealed between S-X1 and S-X2 carries
  a files-only root and now fails `load_artifact(verify=True)` fail-closed with
  the existing "re-run `praxis pull`" message. Pre-S-X1 artifacts, which carry
  no root at all, still load under `brainHash` alone (unchanged).
- Proof cost is `O(log n)` per served item; the unit map is read once per
  server, the artifact being immutable while served.
- Unprovable items report `root: null` rather than a proof shape that would
  verify against nothing — the consumer's check then fails closed.

## Alternatives rejected

- **File-level proof + ship `claims.jsonl`.** Correct, and free to build, but
  hundreds of KB per answer on a real corpus. Rejected on cost, not honesty.
- **A second root for claims.** Two roots is two things to pin and two ways to
  be out of sync. One tree, one root.
- **Signing answers with a server key.** Proves *the server* said it, which is
  exactly the party the consumer is trying not to trust.
