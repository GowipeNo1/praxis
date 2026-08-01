# Deep-tech execution plan — sprint order + patentable innovation (2026-07-30, ADR-0019)

Companion to `docs/adr/ADR-0019-india-deep-tech-first-pivot.md` and the S-IN track in
`docs/SPRINTS.md`. This document sequences the work and identifies what, specifically,
is patentable — with the honesty gate intact: nothing here becomes a filed claim until
it is built and measured.

---

## Part 1 — Sprint order

The ordering principle: **the patent's priority date is the clock.** A provisional
filing (Form 2) locks a 12-month window to file the complete specification, and
everything built inside that window can be folded into the complete spec. So the
sequence is: file the provisional on what's *already shipped* as early as possible,
then run the probes and builds inside the 12-month window so the complete
specification is thicker than the provisional.

### Phase A — file on what exists (weeks 1–4)

| # | Sprint | What | Why this position |
|---|--------|------|-------------------|
| 1 | **S-IN1** | Provisional patent technical disclosure, scoped to the shipped ADR-0001/0003/0009 chain | Earliest possible priority date; needs zero new code — the mechanism is built, tested (597 kernel tests, 2026-08-02), and measured |
| 2 | *(founder)* | Incorporation + ordinary DPIIT recognition application | Prerequisite for Form 18A expedited examination and every grant in S-IN4; agent prepares checklists, founder executes |
| 3 | **S-IN2 (part 1)** | Ordinary DPIIT Recognised Startup application draft | Low bar, met today; unlocks startup patent-fee tier and Form 18A eligibility |

### Phase B — probes as evidence (weeks 3–10, overlaps A)

Run in this order — cheapest/highest-certainty first, so early wins fund the narrative
while the hard one runs long:

| # | Sprint | Probe | Order rationale |
|---|--------|-------|-----------------|
| 4 | **S-IN3a** | ADR-0018 hardware-key certification signing (FIDO2/WebAuthn) | Lowest risk, mostly integration; closes a limitation ADR-0009 already names; strengthens the patent's "human certification" claims with hardware binding |
| 5 | **S-IN3b** | ADR-0016 Phase 0 — deterministic policy filter for the zk-MCP threat model | Pure eval work, no cryptography; either outcome is a result (filter suffices → smaller product; filter fails → precise ZK spec) |
| 6 | **S-IN3c** | ADR-0017 — one AST rule-class checker, in-sample + held-out | Bounded, mirrors the existing judge-tier discipline; the neuro-symbolic engine's go/no-go |
| 7 | **S-IN3d** | ADR-0015 — zkVM receipt for the substring-check (SP1 vs RISC Zero spike) | Longest and riskiest (Rust reimplementation, proving-time unknowns); start it early but expect it to finish last |

### Phase C — builds gated on probe results (months 3–9, inside the provisional window)

| # | Sprint | Build | Gate |
|---|--------|-------|------|
| 8 | **S-ZK1** *(new, open when S-IN3b resolves)* | zk-MCP Security Gateway — deterministic-filter version OR ZK version, whichever Phase 0 said is needed | ADR-0016's own consequence clause decides the shape |
| 9 | **S-NS1** *(new, open when S-IN3c passes)* | Neuro-Symbolic AST engine — second and third rule classes, integration with certified-skill pipeline | Each rule class individually evaluated, per ADR-0017 |
| 10 | **S-DORA1** *(new, needs its own Phase 0 first — ADR-0019 §6)* | DORA clause → certified-skill content pack, or orchestrator if the probe shows the existing pipeline can't express it | Kill criterion: if certified skills already express DORA clauses, this is a content pack, not a system |
| 11 | **S-IN2 (part 2)** | DPIIT **deep-tech** application — filed once probes give it real R&D evidence | IMB wants R&D intensity + technical uncertainty; probe results (including negative ones) are exactly that |
| 12 | **S-IN4** | iTNT Foundation Fund / TANSEED / IVP / IITMIC applications | Each gated on its own verified eligibility; several require DPIIT recognition first |

### Phase D — deferred by its own kill criterion

- **SS-ZKR Mesh** — ADR-0019 §7: no multi-agent routing layer exists in the product
  today, so there is no routing problem yet. Repriced when S-M3 (live co-presence) or a
  real multi-agent deployment exists. It stays in the complete specification as a
  described embodiment if the attorney advises, but no engineering until the
  precondition is real.

### Product work continues in parallel (unchanged order)

S-P2 → S-K3 → S-G1–G3 → S-K4/K5 → S-M1/M2. The deep-tech track must not starve the
paying-customer track — Year 1's kill criterion ("certified skills created but never
executed") still governs, and the DPIIT deep-tech application is *stronger* with a
live customer than without one.

---

## Part 2 — What is actually patentable (Section 3(k) analysis)

Under the CRI Guidelines 2025 / *Ferid Allani* line, the claim must be a **technical
effect in a system read as a whole** — not an algorithm, not a business method. The
strongest candidates, ranked by defensibility:

### Tier 1 — file now (shipped, measured, novel as a combination)

**1. The fail-closed verbatim-provenance pipeline (ADR-0001 + 0002 + 0003 + 0009 as
one system).** The inventive step is not any single check — substring matching,
hashing, and signing are each old. It is the *chain*: (a) an extraction stage whose
output is mechanically constrained to verbatim substrings of source evidence (the
LLM cannot author, only select); (b) a distillation stage constrained to compose and
cite, never generate; (c) a certification stage that refuses uncited steps and binds
a named human identity + device to the artifact; (d) a seal such that served ⇔
certified ⇔ hashed, failing closed on any mismatch. **Technical effect:** a
tamper-evident knowledge artifact whose integrity is verified at load time with a
single hash check rather than re-running compilation — a concrete, reproducible
improvement in data-integrity verification cost, and a secure-transmission property
(the seal holds across the network, per the S-F gateway tests). This is the
provisional's core claim and it needs nothing unbuilt.

**2. Anti-retention artifact lifecycle (the S-F transient-local model).** Compile
client-side → push sealed artifact → delete local copy → serve statelessly, with
`connect --remote` never materializing the artifact on consumer machines. **Technical
effect:** data-residency enforcement by construction (raw source never crosses the
network; only selected spans inside a sealed artifact do) — a network-security and
privacy-boundary effect, which the 2025 guidelines recognize. Novelty angle: the
combination of content-addressed blob storage keyed on the artifact hash with
load-time cryptographic verification on the consumer side, so tampering anywhere in
transit or storage fails the load.

**3. Drift detection over certified rules (polarity-flip/value-swap v0).** A method
for mechanically invalidating a certified governance artifact when later evidence
contradicts it. Thin alone; strong as a dependent claim under #1.

### Tier 2 — fold into the complete specification if the probes land (the 12-month window)

**4. Hardware-bound certification (S-IN3a / ADR-0018).** FIDO2 signature over the
certification event, inside the hash seal. Extends claim #1's identity binding from
software-recorded to hardware-attested. Low research risk — likely the first probe
to finish, and it converts "named human approved" into "cryptographically
non-repudiable human approval," which is a clean technical effect.

**5. Verifiable-compilation receipt (S-IN3d / ADR-0015).** If the zkVM probe
succeeds: a third party verifies the faithfulness invariant ran correctly *without
re-running compilation and without source access*. This is the deepest claim in the
whole portfolio — but it may only be claimed if the probe produces a real receipt
with measured proving cost.

**6. Pre-transmission policy gate (S-IN3b / ADR-0016).** Whichever form Phase 0
selects — deterministic filter or ZK proof — a gateway that verifies an outbound
agent payload complies with a sealed policy artifact before it reaches an external
model. The DLP-for-agents claim.

**7. Structural-convention verification bound to cited evidence (S-IN3c /
ADR-0017).** The neuro-symbolic angle: AST-level rule checking where each rule
traces to certified, cited provenance — formal verification whose rule base carries
an accountability chain. Novel at the intersection; neither AST linting nor
citation alone is new.

### What to keep OUT of the claims

- Anything DORA/regulatory-specific — compliance orchestration reads as a **business
  method** (the *OpenTV* bar); the technology underneath it is claims #1/#6.
- The SS-ZKR mesh — no implementation, no measurements, and differential-privacy
  perturbation + renormalization is prior art (the report's own citation shows it);
  without a built system there is no technical effect of *ours* to claim.
- Any number not measured in this repo. Third-party benchmarks (proof sizes, TEE
  overheads, percentage speedups from the report) do not enter the specification as
  our results — the CRI guidelines reward quantified technical effects, and ours
  must be ours: the faithfulness suite, the 597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02), the measured
  precision/recall, TTFCS, and whatever the probes produce.

### Filing mechanics (for the founder + attorney, not agent-executable)

Provisional (Form 1 + 2) on Tier 1 immediately after incorporation → DPIIT
recognition → Form 18A expedited examination (startup tier) → complete
specification within 12 months, folding in whichever Tier 2 probes landed. The
attorney review is non-negotiable before any filing — Section 3(k) drafting is
exactly where a good CRI attorney earns the fee, and `STRATEGY_5Y.md` flagged this
risk before the pivot and it is unchanged by it.

---

## Part 3 — Original innovation (added 2026-07-30; sprint detail in `docs/SPRINTS.md` S-X track)

Six inventions of **ours** — extensions of the shipped architecture, not the report's
borrowed frameworks. Each is drafted as an invention disclosure candidate for the
complete specification, and each has a real sprint with a falsifiable gate:

| # | Invention | The claimably-new part | CRI technical effect |
|---|-----------|------------------------|----------------------|
| S-X4 | **Reproducible-compilation attestation** | Signed manifest (input digests + toolchain → brain hash) makes the deterministic compile third-party checkable *today*; defines the exact boundary the zkVM (ADR-0015) must cross — verification without source access | Verification cost collapses to hash comparison; scopes, and may partly obviate, the expensive cryptographic path |
| S-X1 | **Merkle-sealed brain** | Per-claim leaves under the ADR-0003 seal → one skill verifiable via log-size inclusion proof, no artifact download | Reduced bandwidth/memory with preserved tamper-evidence — the guidelines' named effect class |
| S-X2 | **Verifiable answers** | Every served claim carries its inclusion proof + certifier — the *response* is verifiable, trust moves from server to proof | Secure transmission; removes the trusted-gateway assumption the hosted model otherwise carries |
| S-X3 | **Certification transparency log** | CT-log shape applied to governance rules; retroactive rewriting of certification history becomes detectable | Tamper-evident audit trail as a systemic property |
| S-X5 | **Quorum certification** | m-of-n named-human threshold approval inside the hash seal | Extends the accountability chain to threshold governance |
| S-X6 | **Staleness binding** | Certified rule pinned to AST-fingerprint of governed code; mechanical stale-on-drift | Automatic invalidation of governance artifacts — the drift-v0 upgrade path, made concrete |

Together with Tier 1, these give the complete specification a coherent claim family:
**one independent claim on the fail-closed provenance chain, dependent claims on
partial verification (X1/X2), attestation (X4), transparency (X3), threshold
certification (X5), and drift invalidation (X6)** — every one buildable inside the
12-month window, every one measurable in this repo before it is claimed.

## Master order (all tracks merged)

1. **S-IN1** — provisional disclosure (Tier 1, needs nothing new) · founder files after attorney review
2. *(founder)* incorporation + ordinary DPIIT → Form 18A eligibility
3. **S-X4** — attestation (cheapest, scopes ADR-0015)
4. **S-IN3a** — hardware-key signing (ADR-0018)
5. **S-X1 → S-X2** — Merkle seal → verifiable answers
6. **S-IN3b** — zk-MCP Phase 0 (ADR-0016)
7. **S-X3 ∥ S-X5** — transparency log, quorum certification
8. **S-IN3c** — AST rule class (ADR-0017) → **S-X6** staleness binding
9. **S-IN3d** — zkVM probe (ADR-0015), now scoped by S-X4's boundary
10. **S-ZK1 / S-NS1 / S-DORA1** — as each probe resolves (`docs/SPRINTS.md` gated-builds section)
11. **S-IN2 part 2** — DPIIT deep-tech application, filed on the accumulated evidence
12. **S-IN4** — iTNT / TANSEED / IVP / IITMIC applications
13. Complete specification filed inside the 12-month window, folding in everything that passed its gate

Product track (S-P2 → S-K3 → …) runs in parallel throughout — a live paying customer
makes every filing above stronger.

## The one-line version

File the provisional on the chain that already exists, run the four probes inside
the 12-month window ordered cheapest-first, gate each build on its probe, keep DORA
as content and SS-ZKR as a described-embodiment-at-most, and let the complete
specification be exactly as deep as the measured results allow — no deeper.
