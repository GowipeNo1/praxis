# ADR-0003: A served skill is sealed inside the brain hash

## Status

Accepted (2026-07-22)

## Context

S3 turns a certified skill into something an agent executes: `praxis skills approve`
promotes a draft, `praxis build` compiles the corpus into a brain artifact, and the
`skills` MCP tool serves it. The question is *how* a certified skill reaches the
served set — and what stops an unapproved or altered skill from being served.

The moat (CLAUDE.md invariant 2) is accountability: a skill is a governance artifact
a **named human approved**. That guarantee is only real if what an agent executes is
*provably* what was approved. If a certified file could be dropped into the served
directory after the fact, or edited in place, the "human approved this" claim
launders whatever is actually on disk — the exact failure ADR-0001 forbids one level
up (a citation that doesn't support its claim), now at the skill level.

The brain artifact already has the mechanism: `write_artifact` folds every file into
`brain_hash`, and `load_artifact(verify=True)` re-hashes on load and refuses a
mismatch (`brain/artifact.py`). Skills were already a first-class `skills=` input to
that writer. The only open decision was whether serving should honor that seal or
bypass it (e.g. read a live `certified/` directory outside the hash).

## Decision

**A skill is served only by being folded into the brain artifact at build time, so
`served ⇔ certified ⇔ hashed`. There is no serve path that reads skills outside the
sealed artifact.**

- **`praxis skills approve`** promotes `drafts/<name>` → `certified/<name>`, refusing
  any `[uncited]` step (ADR-0002). The certified store is the human-approval record.
- **`praxis build`** compiles the cached corpus into the brain at `get_brain_dir()`
  and folds **every certified skill** into the artifact via `write_artifact(skills=…)`.
  Certified files land in the artifact's `skills/` namespace and enter `brain_hash`.
- **The `skills` MCP tool** reads exactly `brain_dir/skills/*.md` — the hashed set.
- **`load_artifact(verify=True)`** (which `praxis mcp` always uses) re-hashes before
  serving. A skill dropped in post-build, or a served skill edited in place, changes
  the hash and the load **fails closed** — it is never served.

`build` is spike-scoped (its connector is the cached ruff threads); the
compile → fold → seal path is identical once real connectors land.

## Consequences

- **Positive:** the citation an agent reads is provably the one a human certified —
  not a later substitution. Tamper-evidence is mechanical, not procedural. Serving
  inherits the artifact's determinism (byte-identical rebuilds).
- **Cost:** a newly certified skill is served only after a `build` (no hot-drop into a
  live brain). Correct — a hot-drop is precisely the unsealed path this ADR rejects.
- **Enforced by** `tests/test_skill_serving_e2e.py`: a certified ruff skill serves
  over the live `skills` tool with clickable permalinks; a smuggled-in file and an
  edited served skill each make `load_artifact(verify=True)` raise.
