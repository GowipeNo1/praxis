# ADR-0028 — The skills list serves a routing block, not filenames

## Status

**Proposed** (2026-08-07). Draft. Not accepted; no code depends on it yet.
Depends on ADR-0026 (Accepted) — that ADR makes the routing block trustworthy; this one
makes it visible. Implementing this one first would serve a field the faithfulness gate
does not yet cover, so the order is not negotiable.

## Context

`mcp_server.py:489` — `skills` with no `name` argument returns:

```python
return {"files": sorted(p.name for p in skills_dir.glob("*.md"))}
```

Filenames. Nothing else. An agent choosing among a partner's certified skills sees
`implement-autoformat-capabilities.md` and a list of its siblings, and must either read
every file or guess from the slug. Reading every file is what progressive disclosure exists
to avoid, and it scales linearly with the certified corpus — the thing the moat says will
grow (CLAUDE.md invariant 2).

The comparison that surfaced this: PrimeIntellect's prime-agent (MIT) puts name +
description of every skill in the system prompt as structured metadata and loads the full
`SKILL.md` only when a task matches — *"only descriptions are always in context, full
instructions load on-demand"* (`docs/skills.md`). Its harness overview goes further, capping
each entry at a ~180-character summary with an explicit `+N more` line and a stated "these
are routing hints; inspect the entry when detail matters."

Praxis has the two ends of that ladder — a bare list and a full read — and nothing in the
middle. The consequence is not a quality problem, it is a governance one: an agent that
cannot tell which certified rule applies will either read everything (slow, and at partner
scale impractical) or pick on a slug (arbitrary). A correctly certified skill that never
gets selected governs nothing.

This composes with ADR-0026 rather than duplicating it. ADR-0026 found that `description`
is generated prose the faithfulness gate never checked; it constrains the field. This ADR
observes that the same field **is not served on the path where routing happens**, so fixing
it alone changes nothing an agent can see.

## Decision

**`skills` with no `name` returns each skill's routing block — `name`, `description`, and
ADR-0026's `applies_to` — not a filename list.**

1. **Read from the artifact, not recomputed.** The block is parsed from the certified file's
   frontmatter, which is inside `brain_hash` and the ADR-0021 Merkle root. Serving it adds no
   new trust surface; it exposes what is already sealed.
2. **Bounded, with the truncation visible.** Descriptions render to a stated character cap
   and the response carries an explicit count of what was omitted. Silent truncation on a
   governance surface is the failure mode this repo treats as worst — a caller must be able
   to tell a short list from a truncated one.
3. **The full read path is unchanged.** `skills(name=…)` still returns content plus its
   inclusion proof. This ADR adds a rung; it removes nothing.
4. **The block is non-normative**, per ADR-0026 — it routes, it never instructs. Only cited
   steps in the body carry normative content, and the response should not be shaped so that a
   careless consumer could mistake one for the other.

## What does not change

- No frozen invariant. Faithfulness, sealing, and the proof block are untouched.
- No new field is computed or stored — this serves what ADR-0026 already puts in frontmatter.
- Skills remain cited prose served over MCP. Nothing here makes them invocable, and no
  material may describe them as callable on the strength of the prime-agent comparison.

## Consequences

- **The list response grows** from N filenames to N blocks. At a partner's realistic corpus
  size that is the point; at 10,000 certified skills it is its own problem, which the cap in
  clause 2 bounds but does not solve. Naming it now so the next person does not discover it.
- **A skill certified before ADR-0026 has no `applies_to`.** The response must render those
  honestly — name and whatever description exists, marked as pre-block — rather than
  synthesising one. This is the same mixed-store question ADR-0026 leaves open, arriving on
  the serving side, and it resolves the same way ADR-0026 resolves it.
- **No claim is made that this improves agent skill selection.** Unmeasured, exactly as in
  ADR-0026. The supported claim is narrower: routing currently has no signal to work from
  beyond a slug. Whether a richer signal changes selection is open, and the sprint must not
  quote the change as an improvement without measuring it.
- Slug collisions become visible here first — two clusters that normalise to the same
  `_slug()` currently overwrite silently in the drafts directory. That is a distinct defect
  and it is scoped into S-D2 rather than smuggled into this ADR.

## Enforcement points

- `src/praxis/brain/mcp_server.py` — `_skills(None)` returns routing blocks with a bounded
  description and an explicit omitted-count.
- `tests/` — a listing carries descriptions; a truncated listing says so; a pre-ADR-0026
  skill lists without a fabricated `applies_to`; the named-read path and its proof block are
  byte-identical to today.
- **Open, and named rather than left implicit:** whether a large certified corpus needs
  server-side ranking rather than a flat capped list. That is a retrieval problem, not a
  governance one, and it should not be solved inside this ADR.
