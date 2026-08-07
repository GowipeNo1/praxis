# ADR-0026 — A certified skill carries a derived routing contract, not authored prose

## Status

Accepted (2026-08-07). Founder call. Implemented by **S-D1** (`docs/SPRINTS.md`), which must
also settle the migration question left open under Consequences before it ships.

Prompted by reading PrimeIntellect's continual harness (`prime-agent`,
`src/core/refinement/refinement.ts`, MIT). Its refinement subsystem *hard-requires* that any
skill edit carry a `reference` object (`{type, import, callable, call_pattern}`) and an
`arguments` object describing accepted inputs — a skill that cannot be called is rejected as
a skill. That constraint does not transfer literally: praxis skills are cited prose served
over MCP, not Python callables. What transfers is the underlying rule — **an artifact whose
consumer cannot mechanically decide when it applies is not finished** — and applying it here
surfaces a live faithfulness seam.

## Context

ADR-0002 makes the body of a certified skill unauthored: every step is a verbatim claim
`object` with its permalink, and `[uncited]` blocks `approve`. That guarantee covers the
`## Requirements` / `## Prohibitions` / `## Conventions` sections and nothing else.

The frontmatter is a different story. `draft_skill`
(`src/praxis/distiller/skill_distiller.py:286`) composes:

```
Team conventions for {topic} (covering {verbs}), compiled from discussion with
evidence links. Use when working on {topic}.
```

This is generated prose. It is not a claim `object`, it has no `evidence_url`, and
`critique_skill` does not examine it — the critique's sole violation type is a step with no
permalink. So the `description` field is, by construction, the one part of a certified
governance artifact that the faithfulness gate does not cover, sitting inside a file a named
human signs under ADR-0009 and that ADR-0021 seals as if all of it were evidence-backed.

Today this is safe *because* the template is fixed: `topic` and `verbs` are both derived from
the cluster, so the sentence cannot assert anything the claims did not contain. The risk is
not present-tense harm. It is that the field is unconstrained by any mechanism — the next
person who wants a better description has nothing stopping them from making it an LLM call,
and CI will stay green.

The second problem is the consumer's. `description` is the only routing signal
`brain/mcp_server.py` hands an agent choosing among skills, and every description is the same
sentence with two slots filled. Routing therefore depends on a prose string that was never
designed to carry the decision, and an agent that picks wrong gets a *faithful* skill for the
wrong situation. Extraction precision is explicitly not the moat (CLAUDE.md invariant 2), but
serving the wrong certified skill is a governance failure, not a quality one.

## Decision

**A certified skill's applicability is a derived, structured block. The `description` field is
demoted to a rendering of that block and is mechanically constrained to contain nothing else.**

1. **`applies_to` becomes explicit frontmatter**, projected from the cluster the draft was
   built from — no new inference, no LLM, no new object type:
   - `topic` — the normalized cluster subject already in `SkillDraft.topic`
   - `verbs` — the cluster verb set already computed for the description
   - `sources` — the distinct repositories/threads the cited claims came from, read off the
     existing `evidence_url`s
   - `claim_count` — how many claims survived into steps

   Every field is already computed or already present; this ADR moves them out of an English
   sentence and into machine-readable frontmatter.

2. **`description` is generated *from* `applies_to` by a pure function and may contain nothing
   that is not in it.** Enforced as an equality check, not a style rule: the certification path
   recomputes the description from the frontmatter block and refuses the draft when the stored
   description differs. An authored or LLM-written description cannot survive `approve`.

3. **The `applies_to` block is non-normative and must say so in the rendered file.** It routes;
   it never instructs. Only cited steps carry normative content. A consumer that treats
   `applies_to` as a rule is misreading the artifact, and the artifact should state that
   plainly rather than rely on convention.

4. **`critique_skill` gains one violation type**: a description not reproducible from
   `applies_to`. It joins uncited-step as a condition that blocks `approve`, in the same
   fail-closed shape.

## What does not change

- No frozen invariant in `CLAUDE.md` moves. This *extends* ADR-0001's reach to a field it did
  not previously cover; it does not weaken it anywhere.
- Step rendering, clustering, dedup, and the `[uncited]` rule are untouched.
- Nothing here makes skills invocable. Praxis skills remain cited prose. The prime-agent
  parallel is the enforcement discipline, not the execution model, and no material may
  describe praxis skills as callable functions on the strength of this ADR.

## Consequences

- **Certified files change shape**, so any brain built before this and any brain built after
  differ in `brain_hash` for unchanged underlying evidence. This needs a stated migration:
  either re-certify (a human act, correctly expensive) or scope the block to newly drafted
  skills and accept a mixed store. **Unresolved — the sprint that implements this must pick
  one and record it, and re-certification is not obviously wrong given that certification is
  the product.**
- **The equality check is the whole enforcement.** If the description template ever needs to
  vary by skill kind, the check becomes a template-family check and weakens accordingly. Say
  so at that point rather than quietly relaxing it.
- Routing gets a structured surface but **no measured improvement is claimed**. Whether
  `applies_to` actually improves an agent's skill selection is unmeasured, and this ADR must
  not be cited as evidence that it does. The claim made here is narrower and fully supported:
  routing currently depends on a field the faithfulness gate does not check.
- `sources` exposes repository and thread identity in the served artifact. For a partner brain
  that is already true of every `evidence_url`, so this adds no new disclosure — but it does
  make provenance *aggregable* at a glance, which is worth naming before a partner discovers
  it.

## Enforcement points

- `src/praxis/distiller/skill_distiller.py` — `draft_skill` emits `applies_to`;
  `render_skill` writes it into frontmatter with the non-normative notice; `critique_skill`
  gains the description-reproducibility violation.
- `src/praxis/commands/skills.py` — `approve` refuses a draft whose description is not
  reproducible from its `applies_to`, alongside the existing `[uncited]` refusal.
- `tests/test_skill_distiller.py` — the new violation blocks approve; and a guard asserting
  that no field of a rendered skill outside `applies_to` is generated prose.
- **Open, and named rather than left implicit:** the migration decision above, and a
  measurement of whether structured routing changes skill selection at all.
