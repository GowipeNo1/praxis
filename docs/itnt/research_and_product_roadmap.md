# Research paths and product extensions — what else, built on the same base

*Prepared 2026-07-28. Every item below is tied to code or a finding that already
exists in the repo — nothing here is invented from a blank page. Where an idea
conflicts with a decision already made in `docs/STRATEGY_5Y.md`, that's flagged
explicitly rather than silently overridden — these are options to decide on, not
a plan already adopted.*

---

## Research paths, ranked by buildability × fundability

Each one is scored on: does the data/code already exist, does it fit the TNDTSP
R&D Grant's TRL ≤ 4 band, and does it produce something publishable (which feeds
both the DPIIT "R&D visible" attribute and the provisional patent).

### 1. Span-selection ranker — *the anchor, already scoped*
Already the Year-2 gate and the Stage-B evidence packet. Not repeated here in
detail — see `docs/itnt/plan.md`. Everything below is *additional* to this, not a
replacement for it.

### 2. The weak-supervision negative result, written up — *cheapest, fastest win*
`src/praxis/eval/label_model.py` already contains a real, clean empirical finding:
three independent precision estimators (naive moment, correlation-corrected
triplet, direct labels) disagree wildly on low-base-rate repos — moment 0.45,
triplet 0.92, ground truth 0.058 — and the module's own docstring already
diagnoses why (shared topic-homogeneity read as shared correctness when true
positives are rare). This is **zero new engineering** — it's a write-up of work
already done and already validated (leave-one-repo-out). A short technical note
or preprint ("when agreement-based weak supervision fails: a case study in
low-base-rate text classification") is achievable in days, not weeks, and is
immediately citable as "R&D visible" evidence — the single fastest deep-tech
credibility item available. Do this first, in parallel with everything else,
because it costs almost nothing.

### 3. Semantic drift detection past v0 — *already flagged as open, not yet scoped in detail*
`governance.py`'s `skill_drift` admits in its own docstring it's "Drift v0: polarity
flips only" — a regex stub. The real question (does a certified rule still hold
against the code/conversation it was distilled from, as both evolve) is genuine
NLI/entailment territory. `governance_drift`'s docstring also names the next step
explicitly: "Port code-AST checks in Sprint 55+." Buildable now: label a small set
of (certified rule, later code change) pairs as drift/no-drift, try an entailment
or diff-aware classifier, compare against the polarity-flip baseline. Smaller
scope than the ranker; good second research track once the ranker experiment is
running, not a competitor for the same time.

### 4. Context-efficiency of governed retrieval — *infra already built, never run at scale*
`src/praxis/eval/token_delta.py` measures bytes-served via the brain vs. raw-file
scanning for a real question — and it's written with real discipline (labeled as
a bytes proxy, not a token count; makes no assumption about which side wins). This
has never been run across a real question set at scale. It's a genuine, falsifiable
empirical question — "does certified-skill retrieval actually reduce what an agent
has to read to act correctly, and by how much, honestly measured" — and the harness
to answer it already exists. Low effort, real result either way (a negative result
here would be as useful and as honestly reportable as the label_model.py one was).

### 5. Provenance/sealing as a security-research angle — *reuses `artifact.py`, feeds the patent*
The sort-then-hash sealing in `brain/artifact.py` (deterministic, tamper-evident,
content-addressed) sits in the same territory as supply-chain provenance research
(SLSA, in-toto, sigstore-style attestation) — but applied to *knowledge* artifacts
rather than build artifacts, with the added property that identity (approver name)
is bound inside the seal. This is the mechanism the provisional patent (per
`STRATEGY_5Y.md`) is meant to cover — writing the formal property up (what
guarantee does the hash chain actually give, under what threat model) does double
duty: strengthens the patent claims *and* is a legitimate systems-security note on
its own.

### 6. Agent-compliance auditing — *new territory, but grounded in real infra*
The skill-read counter already exists (referenced in the YC application: "a
skill-read counter that fired on a real agent call"). The open research question
nobody in the "AI governance" space actually answers well: does an agent that
*read* a certified rule actually *comply* with it in its output, and how would you
measure that without a human reading every diff? This is closer to an evaluation-
methodology contribution than a model — instrument real agent sessions, define a
compliance signal, measure adherence vs. violation rate. Higher risk/lower
buildability than items 1–5 (no existing harness to build on), but it's the one
most directly aligned with what regulated-industry buyers in the YC positioning
doc actually care about, so it's worth scoping even if it starts later.

### 7. Cross-tenant privacy-preserving training — *Year 3, still premature*
Unchanged from the earlier assessment: no multi-tenant data to test against yet.
Listed here only so it's not forgotten, not because it's actionable now.

**Suggested sequencing:** run #2 immediately (it's nearly free and fastest to a
citable artifact), #1 as the main allocation (it's the actual gate), #4 as a
low-cost parallel harness run, #3 and #5 as the next tier once #1 has a result,
#6 after that, #7 held until Year 3's entry condition is real.

---

## Product paths — extensions of the same compiler vs. new companies

**Important tension to name directly:** `STRATEGY_5Y.md` already has a section
titled "What this plan deliberately refuses," and it explicitly kills breadth —
Atlas and Echo are named as surfaces, not separate companies, and "a general
coding model," "breadth as a substitute for depth," and horizontal expansion are
all ruled out on the record. Some of what follows would reopen that decision.
I'm listing the options anyway because you asked what else is possible with this
base — but where an idea conflicts with a decision you already made deliberately,
I'm saying so rather than quietly proposing it as new work.

### Extensions that don't reopen the "no breadth" decision
These reuse the exact same compiler/certification core, just widen its input or
its framing — not a new product, a new connector or a new buyer language for the
same one.

- **New connector verticals.** The connector framework (`connectors/`) already
  handles GitHub/GitLab/Bitbucket threads, Slack exports, local docs. Adding
  Jira/Confluence/Linear as sources is pure surface-area growth on the existing
  extraction pipeline — no new research, no new company, just more evidence into
  the same claim/certification path.
- **Compliance/audit packaging.** The certified-skill audit trail (approver name,
  evidence, timestamp, sealed) is exactly the evidence trail a SOC2/ISO auditor or
  a regulated-industry compliance officer wants for "prove your AI-assisted
  changes followed policy." This isn't new tech — it's the same product, sold with
  compliance-officer language instead of tech-lead language, to the same
  regulated-industry buyer the YC positioning doc already targets. Low effort,
  no scope creep.

### Ideas that WOULD reopen the "no breadth" decision — flagged, not recommended by default
- **A legal-document compiler** (verbatim-cited clause extraction + named-approver
  certification, applied to contracts instead of code). The architecture maps
  almost exactly — which is exactly the kind of horizontal-expansion temptation
  the strategy doc pre-committed against. Real market, real malpractice-risk
  argument for why "who approved this reading of the clause" matters even more
  there than in engineering — but it's a second company's worth of go-to-market,
  not a research extension.
- **Reviving Atlas or Echo as their own funded tracks** — already explicitly
  decided against ("surfaces over the brain, not separate companies").
- **A general-purpose AI agent memory layer** — already explicitly killed in the
  YC application's "other ideas considered" section, for a stated reason (too
  horizontal, no wedge, commodity problem).

**My read:** the connector-vertical and compliance-packaging extensions are free
— they strengthen the existing bet without diluting it, do them whenever it's
useful. The legal-compiler idea is the one genuinely tempting reopening of the
"no breadth" rule, and it's tempting for a real reason (the architecture really
does map), but the discipline in your own plan exists precisely to stop good-
sounding adjacent ideas from fragmenting a pre-revenue, two-person company's
attention. I'd hold it as a noted option for a later year (maybe an Eldrion-for-
legal spinout once the core corpus/certification IP is proven), not start it now.

---

## What this changes about the funding plan

Items #2 and #4 above are worth folding into the R&D grant application alongside
the ranker — they cost almost nothing to produce and each is independently
"technical data, proof-of-concept results" in Stage B's own language. A Stage A/B
packet with three small, honest results (weak-supervision failure characterized,
context-efficiency measured, ranker benchmarked) is a stronger application than
one big bet alone, and it's not more work — #2 and #4 are both write-ups of
existing code and findings, not new builds.
