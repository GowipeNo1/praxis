# Eldrion — five-year direction (drafted 2026-07-28)

*Company: **Eldrion**. Product: **Praxis** (see `docs/yc/positioning.md` for naming.)*

**Status of this document.** Years 1–2 are a plan: the work is scoped, the gates are
falsifiable, and the dependencies are real. Years 3–5 are **hypotheses with entry
gates**, not commitments — each one is contingent on the prior year's gate passing, and
each carries a kill criterion. A five-year plan written pre-revenue that reads as five
years of certainty is a fiction; this one is written to be checked against.

---

## The spine

> **Tools that improve AI → a corpus no one else has → a model only that corpus can train.**

The founder's framing — *first build AI tools that improve AI, then build our own AI
focused on coding* — is right, and the sequencing is **forced by data, not preference**.

The model at the end is not a general coding model. Eldrion cannot win a capital race
against frontier labs, and that layer is commoditizing from above. The defensible asset
is a model conditioned on **certified organizational knowledge** — rules a named human
approved, each bound to the source line it came from — because that corpus is created by
the product and exists nowhere else. It cannot be scraped, and it accumulates only after
customers use the thing.

That is why the model cannot come first. Year 4 depends on a corpus that Year 1–3
customers produce.

## The invariant that survives all five years

**ADR-0001 holds throughout.** Every model in this plan either:
- **selects** (returns spans/indices, never authors text — selection cannot fabricate), or
- **generates code conditioned on certified rules**, where the *rules* stay cited and
  certified and the output is checked against them.

The faithfulness invariant governs **claims**, not generated code — so governed
generation in Year 4 is not a violation, provided the rules it is conditioned on remain
evidence-bound and the output is verified against them. Any design that puts unconstrained
generation into the claim path breaks the moat and is out of scope permanently.

---

## Year 1 (2026–27) — India deep-tech-first, YC in parallel, corpus starts

**[Amended 2026-07-30, ADR-0019] Founder reversed the sequencing below: incorporation,
provisional patent, and the DPIIT deep-tech application are pulled forward from "ordinary
recognition only" to this year's primary track. YC submission continues but is now
subordinate — "YC is going to take a month," the India filings start now. The four
research probes are no longer optional Year-1 curiosity; they are the evidentiary
backbone of the deep-tech application. Nothing below about eval-first gating or the
honesty invariant changes — deep-tech *status* is still not claimed until DPIIT actually
grants it, per `CLAUDE.md` invariant 3 and ADR-0019.**

**Thesis:** you cannot train on a corpus you have not collected, and you cannot file a
truthful deep-tech application before you have measured evidence of technical
uncertainty and R&D intensity. Year 1 now does both in parallel: product work that grows
the corpus, and the India filings that need what's *already shipped* (ADR-0001/0003/0009)
as their technical substance.

- **Incorporate in India** — founder/legal action, not agent-executable; docs stay
  accurate to actual status, not aspirational.
- **Provisional patent** — draft the technical disclosure now, scoped to the shipped
  mechanism (verbatim-bound claims, cryptographic sealing, named-human certification);
  attorney review before filing (Section 3(k) risk stands, unchanged from the original
  Year-2 plan).
- **DPIIT recognition** — apply as Recognised Startup now; apply under the deep-tech
  sub-category too, but the docs say "applying for," never "is," until the IMB grants it.
- Close the fork (**S-P1**), make everything shipped reachable (**S-P2**).
- Finish the connector track (**S-K3–S-K5**) and the onboarding wedge (**S6**) — each
  written once, post-unification.
- Ship multiplayer accountability (**S-M1** who-executed, **S-M2** revoke).
- Convert design partners to paying customers.
- **[2026-07-29] Four deep-tech items, each scoped as a bounded probe, not a rewrite —
  now reprioritized as DPIIT-application evidence, not just research.** None block
  S-P2/S-K3+, none delay paying-customer work, none may be claimed in product/pitch/grant
  materials until their own eval gate is green (`CLAUDE.md` invariant 3):
  - **ADR-0015 — zkVM-backed compilation.** Can the ADR-0001 substring-check run inside a
    zkVM (SP1/RISC Zero) and produce a verifiable receipt? Kill: no verifiable receipt in
    the timeboxed spike, or proving cost makes `praxis build` impractical.
  - **ADR-0016 — zk-MCP security gateway.** Phase 0 asks whether a deterministic policy
    filter solves the leak-prevention threat model before any cryptography is scoped.
    Kill: undefined until Phase 0 either succeeds (no ZK needed) or fails with a precise
    problem statement for a Phase 1.
  - **ADR-0017 — neuro-symbolic AST validation.** One structural rule class, evaluated
    in-sample and out-of-sample like the existing extraction judge. Kill: doesn't clear a
    precision/recall bar comparable to ADR-0002's judge tier on a held-out repo.
  - **ADR-0018 — hardware-key certification signing.** Lowest risk — closes a limitation
    ADR-0009 already named, using standard FIDO2/WebAuthn, no novel cryptography. Kill:
    minimal — mostly an integration-scope question, not a research-viability one.
  See `SESSION_NOTES_2026-07-29.md` for why the original bundled pitch (all four as one
  pivot, deferred to Year 2) was rejected as a bundle, and why each survives individually
  as a scoped, falsifiable probe instead.

**Gate:** paying customers with certified skills executing against real agents; the
per-actor audit chain (approver → skill → evidence → executor) readable end to end.
**Kill criterion:** if certified skills are created but never executed, the flywheel does
not exist and Years 2–5 do not follow.

## Year 2 (2027–28) — research track opens; deep tech becomes arguable

*(Note: the zkVM item once scoped for this year moved to Year 1 as a probe — see above.
Everything else below is unchanged.)*

**Thesis:** the first genuinely novel work, chosen because it is already a measured
failure rather than a guess.

- **Span-selection model.** Train a small ranker that selects normative-claim spans from
  heterogeneous team discussion. Attacks the recorded cross-repo precision ceiling
  (~0.06 flask, 0.0 express) that lexical rules provably cannot close. Preserves ADR-0001
  by construction, removes the Gemini escalation tier, and the weights are novel IP.
- **Semantic drift detection** beyond today's polarity-flip v0 — when does a certified
  rule stop matching the code it was distilled from?
- **Provisional patent filed** (drafted Year 1 per ADR-0019, attorney-reviewed, filed
  here if not already filed in Year 1) — covers the compilation method (verbatim-bound
  claims, cryptographic sealing, named-human certification) plus drift detection once
  it exists. *Section 3(k) risk is real regardless of filing year.*
- **Publish** the faithfulness invariant and label-free precision estimation.
- R&D run as its own cost centre and its own sprint track, visible in the books.

**Gate:** DPIIT deep-tech attributes 1–4 become defensible **here, not before** — novel
method under development, IP filed, R&D visible, and genuine unresolved technical
uncertainty. **Kill criterion:** if the selection model does not beat the deterministic
extractor on held-out repos, the research thesis is wrong and Year 3 re-scopes.

## Year 3 (2028–29) — the corpus becomes the asset *(hypothesis)*

- Certified-skill corpus at cross-company scale, with governance metadata (who approved,
  what evidence, what drifted, what was revoked).
- Cross-company pattern learning **without cross-company data leakage** — the hard
  problem, and the one that decides whether this is a company or a tool. Federated or
  privacy-preserving training, since raw partner data never reaches us by invariant.
- Governance becomes measurable as a product: drift, coverage, decay of certified rules.

**Entry gate:** enough customers that the corpus has statistical power. **Kill criterion:**
if privacy-preserving training cannot be made to work against the residency invariant,
the model thesis stops at single-tenant and the company stays an infrastructure business —
still viable, materially smaller.

## Year 4 (2029–30) — the coding model, scoped honestly *(hypothesis)*

**Not a frontier model. A governed one.**

A code model conditioned on a company's certified rules, where every suggestion carries
the rule it followed and the human who approved that rule. The differentiator is not raw
capability — frontier labs win that — it is that the output is **attributable and
governed**, which is what regulated and accountable engineering orgs actually need.

Most likely shape: fine-tuning or adapter layers over an open-weights base, not
pretraining. Capital-realistic; the corpus is the moat, not the parameter count.

**Entry gate:** Year 3's privacy-preserving training works and customers ask for
generation rather than governance alone. **Kill criterion:** if frontier models plus
retrieval over the certified corpus match a fine-tuned model, do not train — ship the
retrieval and keep the capital.

## Year 5 (2030–31) — category *(hypothesis)*

Certification as infrastructure other tools build on: an agent, wherever it runs, can ask
whether an action is governed by a rule a named human approved, and get a cited answer.
Revenue from hosted serving and governance, compounding with corpus size.

---

## What this plan deliberately refuses

- **Breadth as a substitute for depth.** Atlas and Echo are surfaces over the brain, not
  separate companies; the physical-world direction was closed 2026-07-27. Research split
  three ways produces neither a deep-tech case nor a shipped product.
- **A general coding model.** Named here so it is not revisited: unwinnable at this
  capital, and commoditizing from above.
- **Any model in the claim path that generates rather than selects.** That trades the only
  mechanical guarantee Eldrion has for a capability everyone already has.
- **Claiming deep-tech status before DPIIT actually grants it** (ADR-0019: the
  *application* moved to Year 1, the *status* is still not a fact until the IMB says so).
  DPIIT determines it from documents furnished by the applicant; overclaiming is a
  filing-integrity risk and contradicts `CLAUDE.md` invariant 2.

## The dependency, stated once

Year 4's model requires Year 3's corpus, which requires Year 1–2's paying customers, which
requires the product being reliable. **There is no path that starts with the model.**
