# DPIIT Startup Recognition — application draft (Part A ordinary, Part B Deep Tech)

*Prepared 2026-08-01 (S-IN2). **Nothing here has been submitted.** This is the
source-of-truth draft to paste into the portal yourself, once incorporation exists.*

**Rule for this doc, same as `docs/itnt/registration_answers.md` and
`docs/yc/application_form_2026_fall.md`:** every value is either verified in this repo
or flagged **[TODO — founder input]**. Every measured figure below occurs verbatim in
the file named beside it, and `tests/test_dpiit_traceability.py` fails the build if it
does not. **Recognition has not been granted** — neither ordinary DPIIT recognition nor
the Deep Tech sub-category — and no sentence in this draft, or in any material derived
from it, may say otherwise until DPIIT actually grants it (`CLAUDE.md` invariant 3,
`docs/adr/ADR-0019-india-deep-tech-first-pivot.md`).

## The rule set this is written against

**DPIIT Gazette Notification G.S.R. 108(E), dated 4 February 2026** (Ministry of
Commerce and Industry, F. No. P-38015/19/2025-STARTUP INDIA), published in the Gazette
of India Extraordinary Part II §3(i) No. 102. It is **issued in supersession of
G.S.R. 127(E) dated 19 February 2019** — the 2019 rules no longer apply, and a draft
written to them would answer the wrong criteria. Source PDF:
`https://www.dpiit.gov.in/static/uploads/2026/02/119e52e2a36f652215a32c3ccc5f9c66.pdf`
(fetched 2026-08-01; quotations below are from the English text at pp. 6–10).

This notification defines a **'Deep Tech Startup'** for the first time (para 1(n)) and
is what makes Part B possible at all. Two structural facts about it matter before
anything is drafted:

1. **Deep Tech is a sub-category of Startup, not a parallel track.** Para 1(n) reads
   *"A 'Deep Tech Startup' means a 'Startup' that has the following attributes, **in
   addition to** the criteria detailed in para (1)(a)"*, and the proviso deems a Deep
   Tech Startup to be a Startup. Part A is therefore a prerequisite of Part B, and both
   are the **one** application at `nsws.gov.in` (para 2(i)) — not two filings.
2. **The deep-tech determination framework is not published.** Para 1(n)'s second
   proviso: the determination *"shall be made in accordance with such framework,
   parameters, and guidelines as may be issued by the Department, and based on the
   documents and information furnished by the applicant in the manner specified by the
   Department."* Para 2(i)(c) likewise defers the document list to *"documents and
   information as may be specified in the online application portal."* **No such
   framework or portal document list was locatable on 2026-08-01.** Part B is therefore
   drafted to the four notified attributes themselves. **Re-check the portal for
   published guidelines before submitting** — if they exist by then, they govern, not
   this draft.

## Blocking prerequisite (not agent-executable)

- [ ] **Incorporation.** Para 1(a)(i) requires an incorporated/registered entity, and
      para 2(i)(a) requires a copy of the Certificate of Incorporation with the
      application. Chennai registration is in progress per founder
      (`docs/itnt/plan.md` Step 0). **Nothing below can be filed until this exists.**
- Sequencing, worth not rediscovering: incorporate → DPIIT recognition (this doc) →
  file the provisional → iTNT/TNDTSP. Ordinary recognition is what qualifies the
  startup fee schedule on patent Form 28; filing before it is money spent for nothing.

---

# Part A — ordinary DPIIT recognition

## A1. Eligibility against para 1(a), limb by limb

| Limb | Notification text (abridged) | Status |
|---|---|---|
| (a)(i) | incorporated as a private limited company / partnership firm / LLP / cooperative society | **[TODO — founder]** Private Limited likely; must match the COI exactly |
| (a)(ii) | within ten years of incorporation | **Holds** once incorporated (2026) |
| (a)(iii) | turnover not exceeding ₹200 crore in any financial year since incorporation | **Holds** — pre-revenue, ₹0 |
| (a)(iv) | working towards innovation, development or improvement of products/processes/services, **or** a scalable business model with high potential of employment or wealth creation | **Holds** — see A3 |
| proviso 2 | not formed by splitting up or reconstruction of an existing business | **[TODO — founder confirm]** — believed to hold; no predecessor entity |

Note the ₹200 crore ceiling and the ten-year window are the **2026** figures (raised
from ₹100 crore in the 2019 notification). If the entity is later recognised as a Deep
Tech Startup, para 1(a)'s first proviso replaces these with **twenty years** and
**₹300 crore**.

## A2. Application contents required by para 2(i)

| Required item | Status |
|---|---|
| (a) copy of Certificate of Incorporation / Registration | **[TODO — upload]**, blocked on incorporation |
| (b) a write-up on the nature of business highlighting how it works towards innovation, development or improvement of products/processes/services, or its scalability in terms of employment generation or wealth creation | **Drafted — A3 below** |
| portal fields: entity details, address, authorised representative, directors/partners, startup activities, self-certification | **[TODO — founder input]**; reuse the verified values in `docs/itnt/registration_answers.md` (**two co-founders, team size 2, one of them part-time**, Chennai/Tamil Nadu, B2B, pre-seed, bootstrapped, **zero customers and zero confirmed users**) |

The application is filed through the **National Single Window System** (`nsws.gov.in`)
→ Add Approvals → Central Approvals → *Registration as a Startup*.

## A3. Nature-of-business write-up (para 2(i)(b)) — paste as-is

> Praxis is a company brain whose output AI coding agents are bound by rather than
> merely query. It compiles a team's fragmented knowledge — source code, pull-request
> threads, design documents and decision records — into evidence-cited claims, and those
> claims into certified skills that AI coding agents execute. The mechanism, not the
> framing, is what is novel: every claim's assertion is enforced to be a **verbatim substring**
> of the source text it was drawn from, checked mechanically on every build and failing
> closed when it does not hold, so an agent consuming the output cannot be handed a
> fabricated convention. Each certified skill additionally carries the name of the human
> who approved it and a hash-chained record of that approval, making the output an
> auditable governance artifact rather than a model output. The compilation step runs on
> the customer's own machine with no outbound calls to any third-party model provider;
> only a sealed, tamper-evident artifact is pushed to hosted serving.
>
> This is an improvement to a process (how engineering teams govern what autonomous
> agents are permitted to assert about their codebase) rather than a new consumer
> product, and it is delivered as per-seat B2B software with a hosted serving tier,
> which is the scalable model referred to in clause (a)(iv).

**Every mechanism named above is shipped and tested**, which is what distinguishes this
write-up from a plan: the verbatim invariant is `tests/test_conversation_faithfulness.py`
(`test_invariant_holds_on_real_ruff_data` runs it against 992 real chunks of
`astral-sh/ruff` data, not fixtures); sealing and inclusion proofs are
`src/praxis/brain/merkle.py` and `src/praxis/brain/attestation.py`; the certification and
revocation chain is `src/praxis/brain/governance.py`. **597 tests pass in this
repository** (run 2026-08-02; 5 further tests skip, gated on a security key or a WSL
toolchain absent from this machine) and 1,217 in the client repository (re-run
2026-08-02).

## A4. Supporting document for the portal upload

One supporting document is expected alongside the COI. The strongest honest option is
the **provisional patent technical disclosure**, `docs/patent/PROVISIONAL_DISCLOSURE.md`
— but see B3: it is **drafted, not filed**, so it may be offered as a technical
write-up and **must not be described as a patent application** until Form 1/2 are
actually lodged. A pitch deck (outline in `docs/itnt/plan.md`) is the alternative.

---

# Part B — Deep Tech Startup sub-category (para 1(n))

Each of the four notified attributes is answered below with an explicit verdict.
Three of the four are honest partial fits and one does not hold; **that assessment is
the point of this section**, because para 1(n) reads as a conjunctive list and a
reviewer who finds the weak limb before we disclose it is a worse outcome than
disclosing it.

### Attribute (i) — new scientific or engineering knowledge, yet to be developed

> *"It is working on producing a solution based on new knowledge/advancements within a
> scientific or engineering discipline or multiple disciplines, which is yet to be
> developed or is in the process of being developed"*

**Partially holds**. The tension is that a working product already exists, and the limb
asks for something *yet to be developed*. Both halves are true here and the application
should say so in that order.

*What is already developed* — the compile → judge → distill → certify → seal → serve
pipeline, deployed and tested.

*What is genuinely in the process of being developed*, each with a documented open
technical question rather than a roadmap bullet:

- **Span-selection ranking.** Extraction reaches judge-tier precision 1.000 / recall
  0.778 on the `astral-sh/ruff` holdout (`tests/test_conversation_precision.py`) and
  collapses on repositories with a low base rate of stated conventions: **flask 0.058**,
  **express 0.0** (same file). The weak-supervision label model built to close this gap
  (`src/praxis/eval/label_model.py`) did not — the ceiling is a measured property of
  lexical methods on low-base-rate corpora, not a tuning failure.
- **Corpus-shape prediction.** A pre-registered density signal
  (`src/praxis/eval/corpus_shape.py`) separates the three labelled corpora — ruff
  0.0806, express 0.0533, flask 0.0345 — but **does not order them by precision**, and
  **inverts on document-structured prose**: this project's own decision records, the
  most canonically in-scope corpus that exists, score **0.0119**, below every casual
  discussion corpus (`docs/adr/ADR-0025-icp-structured-governance-prose.md`,
  `tests/test_corpus_shape.py`, whose `test_ranks_ruff_above_flask`,
  `test_signal_does_not_order_the_out_of_region_corpora_by_precision` and
  `test_the_signal_inverts_on_document_structured_normative_prose` pin the
  separation and both of its limits). Three
  labelled corpora are the entire evidence base. This is a hypothesis about corpus
  shape, **not a proven predictor**, and must never be presented as an accuracy.
- **Deciding sensitivity by meaning.** A deterministic policy filter over served claims
  measures precision **0.786** / recall **0.733** on a labelled payload set
  (`src/praxis/brain/policy_filter.py`, `tests/test_mcp_policy_filter.py`), and its
  three miss classes — a credential stated in prose, content confidential by meaning
  rather than by pattern, and over-collection from an *allowed* path — are provably
  unreachable by any pattern rule. The next phase is a classification problem, unbuilt.

### Attribute (ii) — high R&D expenditure as a percentage of revenue/funding

> *"It has a high percentage of expenditure on research and development (R&D)
> activities as a percentage of revenue/funding"*

**Partially holds**, and the reason is arithmetic rather than substantive: revenue is
₹0 and external funding is ₹0 (bootstrapped, per `docs/itnt/registration_answers.md`),
so the ratio the limb asks for is **undefined, not high**. There is no way to answer
this limb honestly in percentage terms before the entity exists and books a first
financial year.

What can be evidenced instead, and should be offered explicitly as a substitute measure:
essentially all effort to date has gone to research and development rather than to
sales, marketing or operations. The repository holds **25 architecture decision
records**, **nine labelled evaluation sets** under `evals/`, and four bounded research
probes of which **three failed their own pre-registered gates** (B4). Zero of that
effort is customer-facing: there are **zero paying customers and zero confirmed
users**.

**[TODO — founder input]:** actual R&D expenditure in rupees, once the entity is
incorporated and has a first set of books. Until then this limb is answered
qualitatively and the application should say that, not invent a percentage.

### Attribute (iii) — owns or is creating significant novel IP, with commercialisation steps

> *"It owns or is in the process of creating significant novel intellectual property
> (IP) and taking steps to commercialize the same"*

**Partially holds**. The limb has two halves and they resolve differently.

*Creating novel IP* — a patent-attorney-ready technical disclosure exists
(`docs/patent/PROVISIONAL_DISCLOSURE.md`), framed for Section 3(k) / CRI Guidelines
2025 around technical effects rather than an algorithm in isolation, with every
technical claim traceable to a file or test in this repository and mechanically
enforced by `tests/test_disclosure_traceability.py`. **It has not been filed.** Filing
(Form 1 / Form 2 / Form 18A) is a founder-and-attorney action. So the honest phrasing
for this limb is *in the process of creating* — which is what the notification's own
wording permits — and **not** *owns*, which would be false. **No material may describe
this as a patent application, a pending application, or a granted right.**

*Steps to commercialise* — a per-seat B2B model with hosted serving, a deployed
gateway, and one prospective design partner to whom the product was sent on 2026-07-28.
**Installation and usage were never confirmed**, so the honest external-user count is
**zero**. These are real steps and they are thin; the application should present them
as steps taken, not as traction.

### Attribute (iv) — extended timelines, long gestation, high capital and infrastructure, large uncertainty

> *"It is facing extended development timelines, long gestation periods, high capital
> and infrastructure requirements, and carrying large technical or scientific
> uncertainty"*

**Does not hold** as written. This is a conjunctive list of four conditions and the
project satisfies one of them strongly, one weakly, and two not at all. Splitting it:

| Condition | Assessment |
|---|---|
| large technical or scientific uncertainty | **Strongly evidenced** — see B4; three of four pre-registered probes failed their own gates, and the extraction ceiling is a documented negative result |
| extended development timelines | **Weak** — the open questions are real, but the project is months old and has no long-timeline track record to point at |
| long gestation periods | **Not evidenced** — same reason |
| **high capital and infrastructure requirements** | **Does not hold.** This is a two-person software project on commodity hardware. Even its most compute-intensive experiment — the zero-knowledge proving run — completed on a 12-core workstation (`evals/zkvm_probe_result.json`). There is no lab, no fabrication, no instrument, and no capital requirement of the kind this limb describes. *(The second co-founder joined 2026-08-02 and is part-time and non-technical; headcount is not what this limb measures, so the verdict is unchanged.)* |

**Founder decision this forces, and it should be made deliberately rather than by
filing:** the capital-and-infrastructure limb is where a reviewer can reject the Deep
Tech claim, and it is not a drafting problem — it is a fact about the product. Two
defensible options:

- **(1) File Part A now, Part B later.** Ordinary recognition is met today and is the
  prerequisite for the patent fee schedule, iTNT registration and the TNDTSP track. It
  is not blocked on anything in Part B. This is the recommended sequence.
- **(2) File Part B now anyway**, arguing that the notification's own second proviso
  leaves the framework to the Department, so the conjunctive reading may not be how it
  is applied in practice. This is a real argument and it is a gamble on unpublished
  guidelines; a rejection recorded against the entity is harder to walk back than a
  later application would be. The same TRL-mismatch warning already sits in
  `docs/itnt/plan.md` for the TNDTSP grant, for the same underlying reason.

Either way, **do not soften the (iv) answer to make it fit.** Attribute (i)'s open
research questions are the honest path to a stronger Part B later — a ranker result on
held-out data would give a genuine timeline-and-uncertainty story that this draft
cannot manufacture today.

## B4. Evidence annex — technical uncertainty, with the failures kept in

This is the section the Deep Tech attributes actually rest on, and its persuasive force
comes from the failures rather than the successes: each probe below was pre-registered
with a gate, run once, and recorded with its measured outcome whether or not it passed.
A documented negative result is what "unresolved technical uncertainty" means in
evidence rather than in adjectives.

| # | Probe | Measured outcome | Verdict | Source |
|---|---|---|---|---|
| 1 | Extraction precision on low-base-rate repositories | ruff recall **0.778** at precision 1.000; **flask 0.058**; express 0.0 | **Ceiling confirmed** — weak supervision did not close it | `tests/test_conversation_precision.py`, `src/praxis/eval/label_model.py` |
| 2 | Deterministic policy filter over served claims (Phase 0) | precision **0.786**, recall **0.733** on 30 labelled payloads; on **190,505** real served claims a realistic scope policy blocks at rate **0.8664**, and the content rules caught **zero** credential or private-content leaks | **Failed its own Phase 0** — the filter is scope enforcement, not a sensitivity judgment; it is wired into no live path | `src/praxis/brain/policy_filter.py`, `tests/test_mcp_policy_filter.py`, `evals/mcp_policy_base_rate.json` |
| 3 | Structural (AST) convention rule with inferred applicability | in-sample precision 1.000 / recall 1.000; held-out on `pallets/flask`, never tuned against: precision **0.700**, recall **0.875** | **Failed clause 3** — held-out precision does not clear the 1.000 bar; `test_no_threshold_satisfies_both_repos_at_the_judge_tier_bar` pins that no threshold clears both splits. Wired into nothing | `src/praxis/compiler/ast_rule.py`, `tests/test_ast_rule.py` |
| 4 | zero-knowledge proof of the verbatim invariant (RISC Zero 3.0.6, non-dev-mode) | 121/121 agreement with the Python kernel; 100 claims over 265,057 source bytes → **565.95** s proving, **3,178,496** cycles, **1,106,640**-byte receipt on 12 cores; a verifier holding no evidence accepts the genuine receipt and rejects an altered claim, a corrupted receipt, and a journal-and-claims rewrite of equal length | **Works cryptographically; the cost kills integration** — ≈5.7 s and ≈11 KB per claim, i.e. ~12 CPU-days and ~2 TB per brain at the 190,505-claim scale of row 2. The probe's own kill criterion fired; wired into nothing | `tools/zkvm_batch.py`, `evals/zkvm_probe_result.json`, `tests/test_zkvm_probe.py` (`test_verifier_never_reads_the_source_chunks`) |
| 5 | Hardware-bound certification signing | implementation exists; the physical-key *touch* clause is unverified — no security key on the build machine | **Open** | `src/praxis/brain/hardware_signing.py` |

## B5. What must not be said, in this application or anything derived from it

Carried forward from `docs/patent/PROVISIONAL_DISCLOSURE.md` §9 and the sprint records
in `docs/SPRINTS.md`. Each of these was a real overclaim risk, not a hypothetical:

1. **No status that has not been granted.** Not DPIIT recognition, not the Deep Tech
   sub-category, not TNDTSP approval, not a patent. "Applied for" only once applied.
2. **No claim that any of the four probes is a shipped feature.** Rows 2–4 above are
   wired into no pipeline, no CLI command and no skill. Saying a policy gateway or a
   zero-knowledge-verified compilation exists would be false.
3. **No user or customer count above zero.** The product was sent to one prospective
   design partner; usage was never confirmed.
4. **No corpus-shape figure quoted as an accuracy or a precision predictor** — it is
   neither, by its own test.
5. **No unmeasured number, ever**, and no number from another paper presented as this
   system's own (`CLAUDE.md` invariant 3).

## B6. Traceability

`tests/test_dpiit_traceability.py` enforces this document mechanically: every path cited
in backticks must exist, every named test must be collected by pytest, every measured
figure must occur verbatim in the file named as its source, all four attributes must
carry an explicit verdict, attribute (iv) may not claim to hold in full, and none of the
unheld-status phrases in B5 may appear. It runs in the ordinary suite, so the draft
cannot drift away from the code without the build going red.
