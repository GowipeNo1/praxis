# ADR-0009 — Certified skills record who approved them (S-R4)

**Status:** Accepted (2026-07-25) — implemented as S-R4, eval-first (RED→GREEN).
**Relates to:** ADR-0002 (a skill's authority *is* that a named human approved it), ADR-0003 (served skills are sealed in the brain hash), ADR-0007 (per-user GitHub-linked local identity). Realizes frozen invariant #2 ("Moat = certification + accountability … governance artifacts a named human approved").

## Context

ADR-0002 makes the moat *accountability*: a certified skill is authoritative because a named human approved it. `CLAUDE.md` invariant #2 says the same. But `approve_skill` copied bytes from `drafts/` to `certified/` and recorded **no approver, no timestamp, nowhere** — the accountability the whole moat rests on existed only in prose. The design-partner kit tells partners "your name is on it" and its own evaluation lens asks "is the accountability trail clear?" — a partner testing exactly that found nothing in the artifact.

## Decision

**1. Identity source.** The approver is the local `UserIdentity` at `~/.praxis/profile.json` (ADR-0007) — `name`, `email`, `device_id`, and any linked GitHub username. No new identity infrastructure; approval reuses the same `IdentityService` the rest of the CLI uses.

**2. What is recorded.** At approval, three fields are stamped into the certified skill's YAML frontmatter:
- `approved_by` — the approver's name and email (`Name <email>`), plus `(@github)` when a GitHub account is linked.
- `approved_at` — UTC ISO-8601 timestamp of the approval.
- `device_id` — the profile's `device_id`, disambiguating two approvers who share a name.

They live in the frontmatter (not a sidecar) so the accountability travels with the file into the brain's `skills/` namespace and is covered by the ADR-0003 hash seal automatically.

**3. No anonymous approval.** Approving with **no** profile fails loudly (non-zero exit, "run `praxis login`") rather than certifying with a blank approver. A skill with an empty accountability trail is worse than no skill — it launders authority.

**4. Surfaced.** `praxis skills list` shows the approver and date next to each certified skill, so the trail is visible without opening the file.

## Consequences

- The sealed brain carries the approver through `load_artifact(verify=True)`: the stamped bytes are part of the hashed `skills/<name>` file, so a tampered approver line fails the seal.
- The design-partner kit's "your name is on it" claim becomes true.
- **Honest ceiling:** the approver is whoever holds the local profile — this is *attributable local identity*, not cryptographic non-repudiation. A determined operator can edit their own `profile.json` before approving. GitHub-linked identity (ADR-0007) raises the bar but does not make it unforgeable; that is a deliberate trade for a local-first, offline product, not an oversight. Signed approvals are a post-YC escalation if a partner needs them.
