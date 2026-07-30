# ADR-0023 — Certification transparency log

## Status

Accepted (2026-07-30, S-X3)

## Context

ADR-0002 makes certification the governance act: a named human promotes a draft to
`certified/`, and ADR-0009 stamps who. ADR-0003/0021 seal what a brain *currently*
contains. Nothing recorded the *history* of that act. A certified skill could be
approved, served, and then quietly un-approved — or approved and later back-dated —
and the artifact would look identical to one where it never happened. "A named human
approved this" is only as strong as the record that they did, and the record was a
file appearing in a directory.

## Decision

`praxis skills approve` and `praxis skills revoke` append to a **hash-chained,
append-only transparency log** at `<skills-store>/transparency.log` (JSONL, one event
per line, certificate-transparency shape applied to governance events).

Each entry carries `seq`, `event` (`certify` | `revoke`), `skill`, `content_hash`
(sha256 of the certified bytes), `certifier` (ADR-0009 `PRAXIS_IDENTITY`, never
invented — `null` when the machine states none), `at`, `prev` (the previous entry's
hash, `""` for the first), and `hash` = sha256 over the canonical JSON of the entry's
other fields. Deleting, reordering, or editing any historical entry breaks every hash
from that point on, so tampering is detectable without trusting whoever holds the file.

`praxis build` folds the log into the artifact as `governance/transparency.log`, so it
sits inside `brain_hash` and the Merkle root: a served brain carries its own
certification history, sealed, and a revocation is visible in the artifact rather than
only as an absence.

## Consequences

- Revocation is now a first-class, recorded act (`praxis skills revoke`), not a
  `rm` in the certified directory.
- The log is folded into `write_artifact` **and** `package_artifact_in_memory` —
  otherwise `praxis verify --recompute` would compare a brain that contains it against
  one that does not.
- **Scope, stated honestly:** the chain proves *self-consistency*, not authorship.
  Anyone who can write the file can rewrite the whole chain from entry 0 forward, and
  the result verifies. What it defeats is selective history edits, not a wholesale
  forge. Binding the chain to a signature — ADR-0018 hardware keys, once a physical key
  exists on a build machine — is the upgrade path, and until then no material may call
  this log non-repudiable against its own holder. Sealing it into the brain does raise
  the bar for a *served* brain: a rewritten log changes `brain_hash`, so a consumer
  holding an earlier hash catches it.
- No gossip, no witness, no external log server: a single local file. Cross-party
  detection (the property real CT gets from auditors) is not claimed.
