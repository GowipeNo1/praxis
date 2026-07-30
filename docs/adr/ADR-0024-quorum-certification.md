# ADR-0024 — Quorum certification: m-of-n approval for high-blast-radius skills (S-X5)

**Status:** Accepted (2026-07-30) — implemented as S-X5, eval-first (RED→GREEN).
**Relates to:** ADR-0009 (a certified skill records who approved it), ADR-0002 (a skill's authority *is* that a named human approved it), ADR-0003 (served skills are sealed in the brain hash), ADR-0023 (certification transparency log), ADR-0018 (hardware-key signing — the upgrade path for authorship).

## Context

ADR-0009 made certification attributable: one named human approves, and the name
travels into the sealed artifact. That is the right default, and for most rules it
is enough. But the moat's unit is a *governance artifact*, and some rules are
expensive to get wrong — a deploy convention, a data-handling rule, a
security-review step. For those, "one person clicked approve" is a thinner control
than the blast radius deserves, and it is the control an auditor asks about first.

The whole mechanism to build on already exists: ADR-0023's transparency log is an
append-only, hash-chained record of governance acts, and ADR-0003 seals the
certified file's bytes into `brain_hash`. Threshold approval is not new
infrastructure — it is a counting rule over the log plus a stamp in the file.

## Decision

**1. The policy lives in the draft's frontmatter.** A draft may declare:

```yaml
quorum: 2
certifiers: alice, bob, carol
```

`quorum` is the threshold *m*; `certifiers` is the named set *n*. The policy is
authored on the draft by a human, not passed as a CLI flag, so it is part of the
bytes every approver sees and part of the bytes the seal covers. Absent or
`quorum: 1` → today's ADR-0009 path, byte-for-byte unchanged.

**2. Approvals are transparency-log events, not a new state file.** `approve`
joins `certify` and `revoke` as an event type. An approval that does not yet meet
quorum appends an `approve` entry and leaves the draft where it is; the *m*-th
distinct approval promotes the file and appends `certify` as before. There is no
separate pending-approvals store to fall out of sync with the log — the log is
the record, which is the property ADR-0023 was built for.

**3. An approval is bound to the exact draft bytes.** Each `approve` entry carries
the draft's `contentHash`. Approvals only count toward quorum if they match the
draft's *current* content and postdate that skill's last `certify`/`revoke`. So
editing a draft between the first and second approval silently resets the count
rather than letting a second approver ratify text the first never saw. This is the
attack the naive counter invites, and it is the reason to hash rather than tally.

**4. No anonymous approval under quorum, and no approval from outside the named
set.** Both are refused before anything is logged. Counting distinct approvers
requires distinguishable identities; a null certifier cannot be counted twice as
one person or once as two. (The single-certifier path keeps ADR-0009's own
behaviour, including its anonymous-in-this-repo case — `praxis-cli` is where the
`praxis login` profile requirement lives.)

**5. The seal binds all of them.** On promotion, an `approvals:` block is stamped
into the certified file's frontmatter, one line per approver with their UTC
timestamp — next to ADR-0009's `approved_by` and ADR-0018's `hw_*` stamp, and
covered the same way: it is part of the `skills/<name>` bytes, so `brain_hash`
and the ADR-0021 Merkle root both commit to it. Altering one approver's name in a
sealed brain fails `load_artifact(verify=True)` closed.

## Consequences

- A partner can require two people on the rules whose failure is expensive, and
  the requirement is mechanical rather than a convention someone remembers.
- The transparency log gains a third event type; `verify_log` is unchanged, so
  every S-X3 property (chain, reorder detection, seal fold) carries over as-is.
- **Honest ceiling, inherited whole from ADR-0009 and ADR-0023.** Quorum raises
  the number of identities needed, not the strength of any one of them. Identity
  here is still `PRAXIS_IDENTITY` / a local profile, so one operator with access
  to the store can approve as `alice` and then as `bob` and the result verifies —
  this defeats *unilateral* certification by a distinct person, not an operator
  impersonating the set. It becomes a real m-of-n control only when each approval
  carries an ADR-0018 hardware assertion from a distinct registered key; that
  binding is deliberately out of scope here and is the next rung.
- **Also inherited:** the log proves self-consistency, not authorship (ADR-0023) —
  a wholesale rewrite from entry 0 still verifies. No material may call quorum
  certification "multi-party non-repudiable" until key-signing binds the approvals.
