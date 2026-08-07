# ADR-0027 — Revision is a governance event, and rollback is one too

## Status

**Proposed** (2026-08-07). Draft. Not accepted; no code depends on it yet.

Extends ADR-0023 (certification transparency log). Prompted by PrimeIntellect's continual
harness (`prime-agent`, `src/core/refinement/refinement.ts`, MIT), whose refinement ledger
records `before`/`after` per edit and supports `refine.run(rollbackId=...)` — replaying a
prior change's inverse as a new recorded event rather than restoring a file. Praxis already
has the stronger primitive (a hash chain; theirs is a plain JSONL append). What it lacks is
the *edit* vocabulary that makes the chain a history of decisions rather than a history of
file states.

## Context

ADR-0023 gave certification a tamper-evident history: `certify`, `revoke`, and — under
ADR-0024 — `approve`, hash-chained, sealed into the artifact by `praxis build`. That is a
correct record of *whether a skill is currently blessed*.

It is not a record of how a skill changed. Consider the ordinary lifecycle this repo already
generates: a skill is certified; new threads are ingested; `detect_drift`
(`skill_distiller.py:480`) finds a claim that contradicts a certified step; the skill is
re-distilled and certified again. The log now holds two `certify` entries with different
`contentHash` values and **nothing connecting them**. Reconstructing "this superseded that,
because drift #3, approved by Y" requires guessing from ordering and skill name. Two
independent skills certified in sequence and one skill revised twice are the same shape on
the wire.

Three specific gaps follow:

1. **No supersession link.** A revision is indistinguishable from an unrelated re-certification
   of a skill that happens to share a name.
2. **No reason.** ADR-0023 records who and what, never why. Drift detection produces exactly
   the "why" — a contradicting claim with a permalink — and it is discarded at the moment it
   would become durable.
3. **No rollback.** Reverting a bad certification today means writing the old bytes back and
   appending a fresh `certify`. The log then says the old content was certified twice and
   never says the intervening version was withdrawn as wrong. The historical record survives
   tampering and still misdescribes what happened.

The gap matters because of what praxis sells. The moat is not that a skill is correct; it is
that a named human is accountable for it (CLAUDE.md invariant 2). Accountability over a
mutable artifact requires knowing *which version* a person signed and what they were
responding to. A chain of unlinked snapshots does not carry that.

## Decision

**Add `supersede` and `rollback` as governance events, each carrying an explicit link to the
version it acts on and an evidence-backed reason. Rollback is never a file restore.**

1. **`supersede`** replaces the second and later `certify` for a given skill. Additional
   fields beyond ADR-0023's: `supersedes` (the prior entry's `hash`, not its `contentHash` —
   the chain entry is the identity) and `reason`.

2. **`rollback`** withdraws a specific prior entry and re-instates its predecessor's content.
   Fields: `rollbackOf` (the withdrawn entry's `hash`) and `reason`. The reinstated bytes are
   written to `certified/` as a consequence of the event, never the other way round: the log
   is the source of truth for what is certified, and the directory is its projection.

3. **`reason` is structured and, where it comes from drift, cited.** A drift-triggered
   revision carries the contradicting claim's `object` and its `evidence_url`, which are
   already in hand at `detect_drift`. A human-initiated revision carries free text and is
   marked as such. **Free-text reasons are not evidence and the field must distinguish the two
   cases** — an unmarked prose reason inside a sealed artifact is exactly the laundering
   ADR-0002 forbids one level up.

4. **The new fields join `_SIGNED_FIELDS`**, so they are inside the hash and inside
   `brain_hash`. A revision reason cannot be edited after the fact any more than a certifier
   can.

5. **`verify_log` gains referential checks**: `supersedes` and `rollbackOf` must name an
   earlier entry for the same skill, and a `supersede` may not target an entry already
   superseded or rolled back. A chain that is hash-consistent but claims an impossible lineage
   is broken and must fail the same way.

## What does not change

- The hash chain, `prev`/`hash` construction, append-only shape, and fold into the artifact are
  ADR-0023's and are untouched.
- `revoke` keeps its meaning: the skill is withdrawn, full stop. `rollback` is narrower — an
  earlier *version* returns. They are not interchangeable and both are kept.
- ADR-0024 quorum counting reads `approve` entries and is unaffected. Whether a `supersede`
  requires the same quorum as the original `certify` is **left open** — it is a governance
  policy question for the founder, not a mechanism question, and guessing it here would put an
  unratified policy in an ADR.

## Consequences

- **The honest-scope caveat from ADR-0023 carries over undiminished and must be restated
  wherever this is described:** the chain proves self-consistency, not authorship. Whoever can
  write the file can rewrite it from entry 0 forward, reasons and all, and the result verifies.
  Richer events do not make the log non-repudiable against its own holder; ADR-0018 hardware
  signing is still the only upgrade path. No material may describe a recorded reason as proof
  that the reason was given.
- **Existing logs contain the ambiguity this fixes and cannot be repaired.** Chains written
  before this ADR hold unlinked `certify` entries whose lineage is now unrecoverable —
  inferring it retroactively would fabricate a history, which is worse than a gap. Migration is
  forward-only: old entries stay as they are, and the referential checks apply from the first
  `supersede` onward.
- **`certify` becomes ambiguous unless the writer is disciplined.** Nothing in the format stops
  a caller emitting a second `certify` instead of a `supersede`. The check belongs in
  `append_event`: refuse `certify` for a skill that already has a live `certify` in the chain.
  Without that, this ADR is a convention rather than a mechanism, and conventions are what it
  is trying to replace.
- Drift stops being ephemeral. A drift finding that triggers a revision becomes permanently
  attached to the version it produced, which is the first point at which the drift detector's
  output has consequences beyond a console warning.
- Log size grows with revision history rather than skill count, and the whole log is sealed
  into every artifact. Unbounded at partner scale; **not addressed here** — a checkpoint or
  window is a separate decision, and it needs one, because it trades away exactly the property
  the log exists for.

## Enforcement points

- `src/praxis/brain/transparency.py` — `EVENTS` gains `supersede` and `rollback`;
  `_SIGNED_FIELDS` gains `supersedes`, `rollbackOf`, `reason`; `append_event` refuses a
  duplicate live `certify`; `verify_log` gains the referential checks.
- `src/praxis/commands/skills.py` — a re-certification of a live skill emits `supersede`;
  a new `praxis skills rollback <skill> <entry-hash>` emits `rollback` and projects the
  reinstated bytes into `certified/`.
- `src/praxis/distiller/skill_distiller.py` — `detect_drift` output is threaded into the
  revision reason rather than discarded.
- `tests/` — a broken lineage fails `verify_log`; a rollback re-instates prior content *via*
  the log; a second `certify` for a live skill is refused.
- **Open, and named rather than left implicit:** whether `supersede` requires ADR-0024 quorum,
  and the unbounded-log-growth question above.
