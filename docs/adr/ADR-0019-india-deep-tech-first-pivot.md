# ADR-0019 — India deep-tech-first: incorporate, file provisional patent, deep tech precedes YC this year

## Status

Accepted (2026-07-30). Founder decision, explicit and out-of-band from the standing Year-1/Year-2 sequencing in `docs/STRATEGY_5Y.md` (drafted 2026-07-28, amended 2026-07-29). This ADR records the reversal and what stays true despite it.

## Context

`STRATEGY_5Y.md` sequenced deep-tech claims to Year 2, gated on: a provisional patent scoped to the *already-shipped* mechanism (verbatim-bound claims, cryptographic sealing, named-human certification), four Year-1 research probes (ADR-0015–0018) that may not be cited in pitch/grant material until their own eval gates are green, and DPIIT recognition as an *ordinary* Recognised Startup in Year 1 — deep-tech status explicitly deferred until "novel method under development, IP filed, R&D visible, and genuine unresolved technical uncertainty" exist as fact, not aspiration.

The founder has now decided: incorporate in India, file the provisional patent, and treat the deep-tech/India track as this year's primary focus — YC runs in parallel but subordinate, since "YC is going to take a month" and the deep-tech filings can start now. This collapses the Year-1/Year-2 boundary for the patent and DPIIT-deep-tech items specifically.

**[Amended 2026-07-30, same session]** The founder further clarified: the four cryptographic/regulatory products from the 2026-07-29 blueprint — zk-MCP Gateway, DORA Orchestrator, Neuro-Symbolic Compliance Engine, SS-ZKR Mesh — are **in scope for this pivot**, not excluded. What does *not* change is the mechanism by which they get built: each is still eval-first, still probe-gated, still forbidden from appearing in product/pitch/patent/grant material until its own gate is green. Reopening them means committing engineering time to running their probes and, where a probe succeeds, building the real thing — it does not mean claiming they exist before they do. ADR-0015/0016/0017 already scope three of the four (zkVM receipt, zk-MCP Phase 0, one AST rule class); this ADR adds scoping for the remaining two (DORA Orchestrator, SS-ZKR Mesh) below.

## Decision

**What moves to now:**

1. **Incorporation in India** — a legal/administrative action for the founder, not something this session can execute. Praxis/agent role: keep docs consistent with an India-incorporated entity once the founder confirms the entity is filed; do not assert incorporation is complete until it is.
2. **Provisional patent** — scoped, per ADR-0015's own instruction, to the mechanism **already built and tested**: verbatim-bound claim extraction (ADR-0001), cryptographic artifact sealing (ADR-0003), named-human certification with device/identity binding (ADR-0009). This does *not* require any of the zkVM/zk-MCP/neuro-symbolic probes to succeed first — it is a truthful description of what ships today. Drafting the technical disclosure is in scope for this session; **filing requires a patent attorney's review before submission** (Section 3(k) risk was already flagged as real in `STRATEGY_5Y.md` — that flag stands).
3. **DPIIT recognition** — apply as a Recognised Startup now (unchanged from the original Year-1 plan). Applying under the **deep-tech** sub-category is a separate, higher bar (IMB evaluation of R&D intensity, novel IP, TRL) — pursue it, but the honesty gate (`CLAUDE.md` invariant 3, restated in `STRATEGY_5Y.md`'s refusal list) still forbids claiming deep-tech *status* before the IMB actually grants it. Docs should say "applying for" / "pursuing," never "is a DPIIT-recognized deep-tech startup," until that is a fact.
4. **ADR-0015–0018 probes** — unchanged in scope, but reprioritized: they are now the evidentiary backbone of the DPIIT deep-tech application (R&D intensity, technical uncertainty) rather than optional Year-1 research. Running them sooner is now directly load-bearing for the funding thesis, not just curiosity.
5. **The zk-MCP Gateway and Neuro-Symbolic Compliance Engine** — reopened as committed build targets, gated on their existing probes (ADR-0016 Phase 0, ADR-0017 one rule class) landing first. A successful probe authorizes building the real thing as a follow-up sprint; a failed probe is a documented negative result, not silently dropped (S-R11's precedent).
6. **DORA Orchestrator — new probe required before any build.** Scope for a Phase 0, mirroring ADR-0016's shape: pick one narrow, concrete DORA requirement (e.g., Article 28 ICT third-party asset classification, expressed as a checkable property of a service manifest), build a labeled test set of compliant/non-compliant examples, and test whether the *existing* certified-skill mechanism (a DORA clause distilled into a cited, certified skill an agent's action is checked against) already satisfies it — before assuming a new "orchestrator" product is needed at all. Kill criterion: if the existing skill-certification pipeline already expresses DORA clauses as certified skills with no new code, the "Orchestrator" collapses to a content pack (DORA clauses as skills), not a new engineering system.
7. **SS-ZKR Mesh — new probe required before any build.** Scope for a Phase 0: does Praxis's architecture currently have more than one agent routing node in production? (As of this ADR: no — S-M3 live co-presence is founder-gated and not built, and there is no multi-agent routing layer today.) Kill criterion: without a real multi-agent deployment, there is no routing problem to solve yet — the probe's first job is confirming whether this is needed *now* or is premature relative to actual product surface area. If confirmed premature, it is recorded as a Year-2+ item, not built speculatively.

**What does not move:**

- No product material, patent claim, or grant application may cite a number that hasn't been measured in this repo (`CLAUDE.md` invariant 3, unchanged) — reopening these four for *engineering* work does not relax the rule that nothing ships as a claim before its eval gate is green.
- YC submission continues — it is not cancelled, only no longer the sole or primary framing this year.

## Consequences

- `docs/STRATEGY_5Y.md` Year 1/Year 2 sections need rewriting to reflect the new sequencing (patent + DPIIT-deep-tech application pulled into Year 1, explicitly still probe-gated on the four ADRs for any technical claim used in the filing).
- `docs/yc/positioning.md` needs a note that YC is now a parallel track, not the sole company narrative — the India/deep-tech positioning is a distinct pitch with a distinct audience and must not blend claims across the two (a YC partner reads "developer productivity, multiplayer governance"; a DPIIT examiner reads "technical effect, Section 3(k) CRI" — mixing them weakens both).
- `docs/SPRINTS.md` needs a new track for the India/deep-tech administrative and drafting work (incorporation checklist, provisional patent technical disclosure draft, DPIIT application draft) — these are document/legal-prep sprints, not code sprints, and should be marked as needing founder/attorney action at the point code-agent scope ends.
- Nothing about the frozen invariants in `CLAUDE.md` changes. Faithfulness, the reuse ladder, and the honesty gate apply to patent and grant drafting exactly as they apply to product docs.

## Enforcement points

None yet — this ADR authorizes the doc rewrites (this session) and the technical-disclosure drafting (this session, attorney-reviewed before filing). Incorporation and actual patent submission are founder/attorney actions outside this session's scope.
