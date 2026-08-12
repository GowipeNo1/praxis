# Praxis Sprints — criteria loaded by /sprint <id>

One sprint per session. Every sprint: restate the Gate first, eval-first, /faithcheck green + commit at the gate. Frozen invariants + gate rules: `CLAUDE.md`. Session bridge: `SHARED_TASK_NOTES.md`.

## Sprint status & run order (compiled from `SHARED_TASK_NOTES.md`'s Done log, 2026-07-30)

**Completed / shipped.** S0, S1, S2, S3, S4, S5 (closed via S-R11's label-model result), S-A, S-B, S-F, S6, S7, S8, S10, S11, S12, S-R1–S-R10, S-R11 (CLOSED), S-K1, S-K2, S-K3 (gate met on clause 2, NARROWED on clause 1 — no real space touched, see below), S-P1 (gate met — two clauses founder-blocked, see below), S-P2, S-IN1, S-IN3a (clause 2's *touch* open), S-X4, S-G1, S-X1, S-X2, S-G2, S-IN3b (gate met; the probe's own Phase 0 failed — see below, that failure is the deliverable), S-G3 (gate met; speedup is corpus-dependent and does **not** apply to the default build corpus — see below), S-K4 (gate met on all three clauses, NARROWED — no real Slack workspace touched; public channels only, threaded replies not fetched — see below). S-X3 (gate met on all three clauses; the chain proves self-consistency, **not** authorship, and cannot see a truncated tail — see below), S-X5 (gate met on all four clauses; quorum raises the number of identities required, **not** the strength of any one — one operator holding the store can still approve as each name in turn — see below), S-IN3c (sprint Gate met — the probe ran to its own eval discipline; **the probe FAILED ADR-0017's clause 3**, held-out precision 0.700 against a 1.000 bar, so the checker ships wired into nothing and S-NS1 does not open — see below), S-K5 (gate met against the *track's* standing gate — the sprint shipped none of its own; **Jira only, Linear not implemented**, and no real Jira site touched — see below), S-M1 (gate met on all three clauses; the executor end of the audit chain now exists, but **attribution is only as strong as the identity behind it** — local execution is `PRAXIS_IDENTITY`/profile, so one operator can execute as any name; only the gateway's session `sub` is authenticated — see below), S-IN3d (gate MET on all three clauses — a real non-dev-mode receipt verifies without source access; **and the measured cost fires ADR-0015's own kill criterion**: ≈5.7s proving and ≈11KB of receipt per claim, so the probe ships wired into nothing — see below), S-M2 (gate MET on all four clauses, security-reviewer clean of CRITICAL/HIGH; **the `members.json` read-modify-write is thread-safe but not cross-process atomic**, so a multi-instance deployment can resurrect a just-removed member, and removal revokes authorization but never the brain a member already pulled to their own disk — see below), S-ICP1 (gate MET on all four clauses — the pre-registered corpus-shape signal separates the three measured corpora, so ADR-0025's narrowing is a mechanism rather than a slogan; **but density is not a proxy for precision** — it does not order the two out-of-ICP corpora by their measured precision — **three points is a hypothesis, not a proven predictor**, and **the signal is thread-specific — it INVERTS on document-structured prose** (praxis's own `docs/adr` scores lowest of everything measured), so the check is scoped to `--cache` and a per-connector re-baseline is blocked on labelled holdouts that do not exist — see below. `build` warns as well as `precheck` since `a71de96`), S-IN2 (gate MET — both DPIIT application halves drafted against the primary notification, every quoted figure mechanically bound to the file that pins it; **and deep-tech attribute (iv) does not hold** — the notified limb asks for high capital and infrastructure requirements and this is a single-founder software project, so Part A is recommended now and Part B deferred until a held-out ranker result exists — see below), S-R12 (gate MET on all five clauses — **the first measured extraction precision on a document corpus: `kubernetes/community` 0.3583**, ~6× flask and about half of ruff, so **the single-medium limitation is LIFTED with a number**; and the corpus with the second-highest precision has the second-lowest density, which demonstrates across media what S-ICP1 could only show within one — see below), S-IN4 (gate MET — a per-target eligibility checklist read from each program's own page; **four of the five targets were described wrongly in this file** and are corrected below, **R2S could not be verified to exist**, and **exactly one target — iTNT PATHFINDER — is actionable today**), S-N0 (gate MET on four clauses, **NARROWED on certification and on scale** — the holdout target is derived (385/medium at ±0.05) and the split is pinned and stable under corpus growth, but flask/express stay founder-uncertified and every medium is **361–379 rows short**; **the probe is the deliverable**: an independent blind relabel measured κ=0.753/87.5% agreement and found the stored labels apply two criteria the written rubric never states, which also establishes that the recorded document precision 0.5250 is **conservative, not inflated** — see below).

**All pushed as of 2026-08-07** (`origin/main` = `583caa5` — ADR-0026 accepted, ADR-0027 proposed, S-D1 registered; praxis-cli `origin/main` = `070954d`, unchanged). The four sessions that recorded "push blocked — network" were misdiagnosed: `.git/hooks/pre-push` ran an unbounded `praxis build` before git opens a connection (`816e27e`). **Corrected 2026-08-12:** praxis-cli has since shipped `services/autosync_service.py`, a fail-open installer that writes a `timeout`-bounded hook and swaps older blocks for the current one, so `praxis push` no longer re-installs the unbounded version and the hang is fixed. **The failure mode moved rather than closed:** every push now prints `brain auto-sync skipped this push`, i.e. the bounded build+push loses its own race on every run, so the brain silently never syncs. Quieter than a hang and easier to stop noticing. See S-CB5.

**Blocked on the founder, not agent-executable.** S-C, S-D, S-E (need the real design partner's own actions — onboarding him is still separately open per `SHARED_TASK_NOTES.md`); S-P1's two recorded-not-forced clauses (CI 3.10–3.14 matrix needs a `PRAXIS_CORE_TOKEN` repo secret; the *deployed*-gateway check needs a production redeploy); S-R9 carry-in #9 (Eldrion docs redeploy).

**Not started, in the order they should run:** *(merged 2026-07-30, ADR-0019 — the product
chain and the S-IN/S-X deep-tech chain are independent dependency graphs; one sprint per
session, `CLAUDE.md` rule 4, means they interleave rather than one fully blocking the
other. Neither chain is forced behind the other — this order picks whichever chain has a
real dependency ready to unblock next, cheaper first on ties. A founder call can reorder
freely; nothing below is a hard dependency across chains, only within each.)*

1. ~~**S-IN1**~~ — DONE 2026-07-30 (`8f3612e`)
2. ~~**S-P2**~~ — DONE 2026-07-30 (`6a0e728`); gate MET on all three clauses. **S-K3 and the whole product chain below are now unblocked**, and adding a connector means adding one `praxis.connectors.sources` row, not four call sites
3. ~~**S-X4**~~ — DONE 2026-07-30 (`f122c43`, ADR-0020); the zkVM probe's boundary is now measured, not guessed
4. ~~**S-K3**~~ — DONE 2026-07-30 (`48d6e30`); Confluence connector + `praxis auth` CLI, gate MET on clause 2, **NARROWED on clause 1** — `ATLASSIAN.client_id` ships empty, so the fetch half is tested against a local fake serving documented v2 payload shapes and **no real space has been touched**. Until a founder registers a public 3LO client, no material may say Confluence ingest is *exercised* — only *implemented and tested against documented payload shapes*
5. ~~**S-IN3a**~~ — DONE 2026-07-30 (`2911ee5` + praxis-cli `698ea58`); gate MET on clauses 1 and 3, clause 2's *touch* OPEN (no physical key on the build machine — see ADR-0018)
6. ~~**S-G1**~~ — DONE 2026-07-30 (`9a08b74`); gate MET on all four clauses — resolved-bucket precision 1.000 (111/111) on a 150-row hand-audited holdout, flat `confidence=0.9` replaced by six strategy bands, ADR-0001 unchanged. **S-G2 is now unblocked** (its strategy chain and its `external` bucket both exist)
7. ~~**S-X1 → S-X2**~~ — DONE 2026-07-30 (`0f89938`, ADR-0021; `79e5192`, ADR-0022); Merkle-sealed brain → every served claim carries its inclusion proof, verifiable by a stdlib-only script that never imports praxis. **Limit that survives both:** the root is a commitment, not an authenticity claim — a consumer taking the root from the same gateway has gained nothing, so no material may call hosted serving "trustless". Out-of-band root distribution is S-X3
8. ~~**S-G2**~~ — DONE 2026-07-30 (`cf4062b`); gate MET. Manifest scan resolves a declared bare specifier internally at 0.90, and tree-sitter claims gained the `evidence_url` they never had. **The stated motive did not hold on our corpus:** eldrion-os declares no npm/cargo/uv/go workspace, so S-G1's 34/150 `external` bucket shrinks by **zero rows** there — no material may claim a measured reduction on the donor tree. **S-G3 is now the only open S-G sprint**
9. ~~**S-IN3b**~~ — DONE 2026-07-30 (`49436dc`); gate MET (all three clauses: labeled test set checked in, precision/recall measured, undetectable classes documented) — **and Phase 0 itself FAILED, which is the result.** A deterministic filter scores precision 0.786 / recall 0.733 on a 30-payload set and structurally cannot see credential-in-prose, semantic-confidential, or over-collection-from-an-allowed-path. The filter ships unwired; no gateway exists and no material may say one does. **S-ZK1 stays closed** — the next phase must decide sensitivity *by meaning*, which is a classification problem prior to any proof
10. ~~**S-G3**~~ — DONE 2026-07-30 (`2671274`); gate MET on both clauses. A no-op recompile does zero extraction work; a single-file diff re-extracts only that file's chunks, identical to a full rebuild row-for-row and in order. **Two honest limits travel with it:** the saving is 78% on a clean fully-tracked checkout but only ~10% on the live praxis worktree (110 of 170 doc paths are untracked, and untracked paths are never reusable), and **the default `praxis build` corpus `data/cache/ruff` is gitignored, so diff-scoping does not apply to the default path at all** — only to `--docs`/`--code`. Ingest is still full; only extraction is scoped. **The S-G track is now closed** (the deferred YAGNI items below stay deferred)
11. ~~**S-K4**~~ — DONE 2026-07-30 (`c0bb30a`); live Slack fetch writes the documented export layout so the S7 ingest is the only ingest path — parity is structural. Gate MET on all three clauses, **NARROWED on "live workspace"**: no real workspace has been fetched (local fake serving documented Web API shapes), so no material may say live Slack ingest is *exercised*. **Public channels only, and threaded replies are not fetched** — on a threaded channel the live ZIP is a subset of a manual export
12. ~~**S-X3**~~ — DONE 2026-07-30 (`c02c8f3`, ADR-0023); certify/revoke are now hash-chained and sealed into the brain, so a revocation is a recorded act, not an absence. **Limit that travels with it:** the chain proves *self-consistency, not authorship* — whoever can write the file can rewrite it from entry 0 and it still verifies (selective edits are caught, a wholesale forge is not), and a truncated tail is invisible without a pinned head. No material may call it non-repudiable until ADR-0018 key-signing binds it
13. ~~**S-X5**~~ — DONE 2026-07-30 (`5358f7a`, ADR-0024); a draft may declare `quorum: 2` / `certifiers: …` and does not seal until m distinct named approvers have signed; every approval is its own hash-chained log entry and all of them are stamped into the sealed frontmatter. **Limit that travels with it:** identity is still `PRAXIS_IDENTITY`/local profile, so **one operator holding the store can approve as each name in turn and it verifies** — this defeats unilateral certification by a distinct person, not impersonation of the set. Not multi-party non-repudiable until ADR-0018 key-signing binds each approval. **The S-X track now has only S-X6 open** (waiting on S-IN3c)
14. ~~**S-K5**~~ — DONE 2026-07-31 (`862c8fe`); Jira project connector — tickets *and* comments, each comment its own cited chunk; one registry row, so `--jira` builds and `verify --recompute` reproduces it. Gate MET **against the S-K track's standing gate, because S-K5 shipped no Gate line of its own** (recorded, not invented). **Two limits travel with it:** **Linear is not implemented** (it needs a new OAuth provider profile and a GraphQL client; only Jira reuses `oauth_core.ATLASSIAN`), and **no real Jira site has been touched** — the fetch half runs against a local fake serving the documented v3 shapes, so Jira ingest is *implemented and tested against documented payload shapes*, never *exercised*
15. ~~**S-IN3c**~~ — DONE 2026-07-31 (`280a4fc`, ADR-0017); the sprint's Gate is MET (the probe ran to its own eval discipline) and **the probe itself FAILED clause 3** — that failure is the deliverable. One rule class ("a def added to library code is fully annotated"), checker inferring from each file's own adherence whether the convention is in force at all: **in-sample 1.000/1.000, held-out (flask, never tuned against) precision 0.700 / recall 0.875**. Precision does not clear the judge-tier 1.000. **Limit that travels with it:** file adherence is not a sufficient signal for *is this convention in force* — no threshold clears both splits (0.25–0.30 → in-sample 1.000/1.000, held-out precision 0.700; 0.40 → held-out 1.000/0.875, in-sample recall 0.750), because praxis holds a low-adherence file to the convention and flask does not. **The checker is wired into nothing**, and **S-NS1 does not open** (its precondition was this probe passing). **S-X6** must now choose a fingerprinting approach that does not rest on this result
16. ~~**S-M1**~~ — DONE 2026-07-31 (`83f66d1` + praxis-cli `cc6779b`); gate MET on all three clauses — the execution log carries an actor, two gateway members are distinguishable in it, and `praxis skills chain` prints executed-by → skill → source line → approver from one command. **Limits that travel with it:** attribution is only as strong as the identity behind it — locally that is `PRAXIS_IDENTITY`/the local profile, so **one operator can execute as any name** (S-X5's limit, restated for the executor end); only the gateway's GitHub session `sub` is authenticated. Pre-S-M1 rows carry no actor and read as `unattributed` forever. The identity never enters the ADR-0008 telemetry counters, so no aggregate exists anywhere
17. ~~**S-IN3d**~~ — DONE 2026-07-31 (`ece433b`, ADR-0015); the zkVM probe ran end to end and **all three ADR-0015 clauses are MET on a real, non-dev-mode RISC Zero 3.0.6 receipt** — a verifier holding only `{receipt, public claim text, image id}` accepts 100 proved claims and rejects an altered claim, a corrupted receipt, and the *thorough lie* (journal + public claims rewritten together, caught only by the proof). **The measured cost is the finding:** 100 claims / 265KB of source → **566s proving, 3.18M cycles, 4 segments, 1.11MB receipt** on 12 cores — **≈5.7s and ≈11KB of receipt per claim**, against a real brain of ~190K served claims (the ADR-0016 base-rate figure). That is ~12 CPU-days and ~2TB of receipts per full brain, so **ADR-0015's own kill criterion fires: this does not integrate at real claim volume**, and the probe ships wired into nothing (`praxis build`, the artifact format and the gateway untouched). **Second limit:** what is proved is *"I held a text whose SHA-256 is D and this claim occurs in it verbatim"* — the digest binds evidence the verifier never sees, so the receipt proves the substring-check ran, **not that D is the real source chunk**; that binding is S-X4's attestation, and joining the two is unbuilt. **Third:** RISC Zero does not build on Windows — the whole zkVM half runs in WSL and its evals skip (loudly) without it
18. ~~**S-M2**~~ — DONE 2026-07-31 (`14d5341` + praxis-cli `070954d`); gate MET on all four clauses — owner lists, a removed member's next `/pull` and `/mcp` are 403 with no session flush, and a *member* is 403 on both list and remove. Security-reviewer pass clean of CRITICAL/HIGH. **Two limits travel with it:** the `members.json` read-modify-write is thread-safe but **not cross-process atomic**, so on a multi-instance deployment a concurrent add can resurrect a just-removed member (owner-triggered only; `ponytail:` note + upgrade trigger recorded); and removal revokes *authorization*, not the brain a member already pulled to their own disk. **The S-M track now has only S-M3 open, and it is founder-gated**
19. ~~**S-IN1b**~~ — DONE 2026-07-31 (`668852c`); gate MET on all five clauses. The patent disclosure's §9 denied code that exists — an attorney-facing falsehood with a 24-hour fuse — and is now enforced by the traceability suite. Section 3(k) posture added. Stale figures corrected repo-wide (flask **0.058**, not 0.091; 24 ADRs; 558+1,213 tests) and the design-partner overclaim struck from the government form draft. **Residual:** ADR-0017's historical text still cites 0.091
20. ~~**S-ICP1**~~ — DONE 2026-08-01 (`f026454`); gate MET on all four clauses. `praxis precheck <cache>` scores a corpus's **normative-rationale density** — the fraction of authored turns holding one sentence with *both* a deontic marker and a rationale connective — pre-registered in the test docstring before it was computed on any corpus even once. Measured, first and only computation, no tuning: **ruff 0.0806 (80/992) · express 0.0533 (94/1762) · flask 0.0345 (9/261)**, so ruff ranks above both. **Three limits travel with it:** (1) the signal does **not** order the two out-of-ICP corpora by precision — express scores *above* flask while measuring 0.0 against flask's 0.058 — so **density is not a proxy for precision** and no material may present it as one (pinned by its own test); (2) **three labelled corpora are the whole evidence base** — a hypothesis about corpus shape, not a proven predictor, and no separation figure may be quoted as an accuracy; (3) **the signal is thread-specific and INVERTS off `--cache`** — praxis's own `docs/adr`, the literal in-ICP shape, scores **0.0119**, below flask and express, because an ADR splits rule from reason across sections while a thread comment couples them in one sentence; the check is therefore scoped to `--cache` and says so elsewhere rather than warning (`00adad9`). Warns, never refuses: exit 0 on every path. **`build` warns too** (`a71de96`, founder ask same day) via an `on_chunks` callback on `compile_source`, so a partner is told at compile time and not only if they happen to run `precheck`
21. **S-D1** — skill routing contract (ADR-0026, Accepted 2026-08-07). Registered same day; not started. Cheap, self-contained, and it closes a live gap rather than opening a capability: `description` is the one field of a certified skill the ADR-0001 gate never covered, and it is signed and sealed next to content that *is* evidence-backed. Ordered here because nothing depends on it and it blocks nothing — but it should run **before** `praxis review` (PLATFORM_PLAN Phase 1) ships, since it adds a second `approve` refusal condition that the review queue has to surface. Full entry below.
22. **S-D2** — serve the routing block + slug-collision guard (ADR-0028, Proposed 2026-08-07). **Ordered strictly after S-D1**, which is not a preference: S-D2 serves the field S-D1 makes trustworthy, so running it first would publish a field the faithfulness gate does not yet cover. Full entry below.
23. **S-ZK1 / S-NS1 / S-DORA1** — gated builds. **S-ZK1: CLOSED by founder call 2026-07-31** — asked to open it, presented with the two conflicting re-scopes (SPRINTS.md's "ZK design scoped to the class the filter missed" vs ADR-0016's Gate result "classification by meaning first"), the founder chose to keep it closed rather than pick either. Not a probe result; a scope decision. Reopening requires a fresh founder call that also picks the scope. **S-NS1** stays closed on S-IN3c's result. **S-DORA1** still opens only on its own Phase 0
22. ~~**S-IN2**~~ — DONE 2026-08-01 (`dc882af`); gate MET — `docs/itnt/dpiit_application.md` drafts both halves against **G.S.R. 108(E) of 4 February 2026** (the notification that superseded the 2019 rules and defined a Deep Tech Startup for the first time), and `tests/test_dpiit_traceability.py` enforces the Gate's own words: every quoted figure must occur verbatim in the file named as its source. **The honest finding is that deep-tech attribute (iv) does not hold** — para 1(n) is conjunctive, and while its technical-uncertainty limb is this project's strongest evidence (three of four probes failed their own gates), its *"high capital and infrastructure requirements"* limb is false for a single-founder software project whose heaviest run fit on a 12-core workstation. **Recommendation recorded, not a status: file Part A (ordinary recognition) now** — met today, and the prerequisite for the patent startup fee schedule and the iTNT track — **and Part B once a held-out ranker result exists.** (i)/(ii)/(iii) are **Partially holds**; (ii) because revenue and funding are both ₹0, so the R&D percentage is undefined rather than high. **Second limit:** DPIIT has published no deep-tech determination framework or portal document list (both deferred by the notification's own provisos), so Part B is drafted to the notified attributes and says to re-check before submitting
23. ~~**S-IN4**~~ — DONE 2026-08-01 (`a3e7bb7`); gate MET — `docs/itnt/grant_eligibility.md` carries a per-target checklist, each criterion read from the program's own page with the date checked, enforced by `tests/test_grant_eligibility_traceability.py`. **The Gate's warning about the source report was correct: four of the five targets listed here were described wrongly.** The iTNT FOUNDATION Fund is **CCPS/direct equity**, not non-dilutive, and takes **no separate application** (PATHFINDER/iAccelerate only); **TANSEED** is an **equity-linked grant taking 3%**, its ₹15L band is Green Tech/Rural Impact/Women-led only (ours is ₹10L), and its window **closed 30 Jan 2026**; **EDII IVP is ₹3L/₹7L, not ₹5L**, and **nothing on EDII's page supports the patent-filing claim** — do not plan the attorney spend against it; **IITMIC is not DPIIT-gated** by any published criterion; and **the R2S Grant could not be verified to exist at all** (recorded **Unverified**, pinned by its own test). **Exactly one target is actionable today: iTNT PATHFINDER** (published bar TRL 3+ with a working MVP — met), which is also the only route to the FOUNDATION Fund. **No applications drafted** — correctly, since the one we qualify for takes a web form. **Method limit:** TANSEED and TECHPIONEER criteria come from aggregator listings and the TANSEED guidelines PDF, not a live cohort page (neither has one open); re-read at the next window
24. ~~**S-R12**~~ — DONE 2026-08-03 (`2e709ee`); Gate MET on all five clauses. **`kubernetes/community` (documents, held out) measures precision 0.5250** (0.3583 before the follow-up hard-wrap fix `c178572`) — ~6× flask, about half of ruff — so **the single-medium limitation is LIFTED with a number**, not merely acknowledged, and carried into the disclosure, `positioning.md`, `plan.md` and deck slides 6/10/11. **Sharper finding:** that corpus has the **second-highest precision and the second-lowest density (0.0164)** of the four we hold, which demonstrates "density is not a precision proxy" *across media with a wide gap* and confirms S-ICP1's inversion on an **external** corpus. **Limits:** one document corpus is a data point not a medium; the stride sample concentrates on two dense files; labels are agent-assigned. **ADR-0025's clause 3 is now answerable but was not amended — founder call.** *(was: labelled document-corpus holdout. NEXT)* The first measured extraction precision on a document corpus. One missing measurement is behind three separately-recorded gaps — ADR-0025 clause 3, the patent disclosure's single-medium limitation, and `positioning.md`'s "rests on one qualitative success, not a number" — and **we cannot currently quote any document-corpus precision at all**. Also produces the labelled data the ranker needs, which is why it runs first
---

### Roadmap from here (re-planned 2026-08-05, after `/sprint N1` could not open)

**Read this before picking a sprint.** The order below changed for one reason: S-N1 was
item 25 and turned out to be unrunnable — it has no Gate written, and its precondition
(S-R12's labelled data) is an order of magnitude too small to measure the thing S-N1's own
bar asks about. See the S-N track for the count and the arithmetic. Two structural facts
shape everything under it:

- **The binding constraint on the company is not in this file.** Confirmed external users
  are zero. S-C/S-D/S-E are blocked on the design partner's own actions; item 26 already
  records "adoption is the measured constraint, not payment rails." No sprint below fixes
  that, because it is founder work — outreach and onboarding, not code. **Every engineering
  item here is subordinate to it, and none of them substitutes for it.** Recorded plainly
  so a run of green gates never reads as progress on the thing that is actually stuck.
- **The deep-tech chain has one real critical path** — labels → ranker → DPIIT Part B /
  TNDTSP Stage B — and it is now three links, not two.

**~~25. S-N0~~ — DONE 2026-08-05 (`46872fd`); Gate MET on four clauses, NARROWED on two.**
Target derived (385/medium at ±0.05), provenance complete, split pinned and stable under
corpus growth, skew recorded. **NARROWED:** flask/express remain founder-uncertified (7
positives sit behind an uncertified label), and the corpus is **361–379 rows short per
medium** — the shortfall is instrumented, not closed, because closing it by agent labelling
would have multiplied agent-assigned labels tenfold while leaving provenance as weak.
**The probe is the finding:** an independent blind relabel measured κ=0.753 / 87.5%
agreement, and all three disagreements ran one way — the stored labels apply two criteria
("unresolved referent", "example not the rule") that **the written rubric does not state**.
Consequence: the rubric must be amended before labelling scales, **and the recorded 0.5250
is conservative rather than inflated**, so no downstream document is overclaiming.

**26. S-N1 — span-selection ranker.** *(NEXT in this chain, but see the two blockers.)* The
split it must report against is now pinned. **Still blocked on two things S-N0 could not
supply:** (a) the holdout is 361 rows short of the size its own bar needs — at n=24 the
half-width is ±0.20 against a 0.525 baseline, so the Gate remains unmeasurable; (b) the
founder call on learned-vs-deterministic under ADR-0006. **Do not open it on the current
corpus** — it would produce a number that cannot be defended in the one place it must be.
The cheapest unblock is a certified labelling pass, i.e. founder time, not agent time. **The three decisions are written up with their numbers in `SHARED_TASK_NOTES.md` under Blocked / Env** — setting the tolerance to ±0.10 alone collapses the document shortfall from 361 rows to 73, and certification is only needed on the ~19 pinned holdout rows, not all 229.

**27. S-G5 — graph-rank re-ranking for `ask`.** *(Ordered above S-G4 deliberately.)* ~60
lines of arithmetic, no new dependency, no model — and it improves the answer quality of
the surface a prospective user actually touches. Of the engineering items, it is the one
closest to the adoption constraint. **Its RED baseline is a real gate:** if bm25 alone does
not demonstrably rank a distractor above the right claim, there is no measured problem and
this sprint should not run.

**28. S-G4 — call-edge resolution.** Correctness and honesty work: kills the last flat
`confidence=0.9` in the compiler and gives non-Python languages call edges they do not have.
Unblocks nothing downstream, which is why it sits below S-G5 despite being the more
substantial port.

**29. S-X6 — staleness binding.** Unchanged from its previous position: **needs a re-scope
before it can run.** Its stated precondition was S-IN3c's AST probe, which failed clause 3,
so it must first pick a fingerprinting approach that does not rest on that result. That
choice is a founder call, not a sprint task.

**30. S9 — commercial (billing, GTM).** Unchanged: premature while confirmed users are
zero. There is nothing to bill. Promote it the moment the adoption constraint moves, not
before.

**31. S-CB0…S-CB6 — dogfood: praxis + praxis-cli + eldrion-os as one company brain.**
*(Planned 2026-08-12; full track below.)* Not adoption work and not a substitute for it.
Ordered here because one link in it — S-CB4 — produces **the TTFCS and token-delta numbers
S-C is blocked on**, using our own repos instead of the partner's. **S-CB0 outranks the rest of this
track and is bigger than it first looked**: the ingest walk has no boundary at all, and four
separate leaks run through that one hole — 450 of praxis's 532 markdown files are untracked
(dead permalinks by construction), 42 confidential business docs including the DPIIT filing
and patent disclosure are ingestible, 57 license-banned `.claude/` skill docs likewise, and
the radioactive blacklist is enforced only by an agent-facing PreToolUse hook that cannot
see `rglob`. All five verified 2026-08-12. S-CB1 is the cheap unblock (`build` cannot represent multiple
repos today), S-CB1b is a founder call on which binary compiles (kernel `--code` is
Python-comments-only and cannot see eldrion-os's 964 TS/TSX files), and S-CB2 is the honesty
precondition (our own corpus has never been measured, and it is the exact shape S-ICP1's
signal inverts on).

**Gated, and unchanged.** S-ZK1 (CLOSED, founder call 2026-07-31 — reopening requires a
fresh call that also picks the scope); S-NS1 (does not open — S-IN3c's clause 3 was not
cleared); S-DORA1 (opens only on its own Phase 0); S-K6 (Drive/Gmail) and S-M3 (live
co-presence) open only if a partner actually asks.

**Shelved with a reason, not forgotten.** `fuse.ts` cross-repo rank fusion — the problem is
structurally ours since a brain spans repositories, but its four hand-tuned floors are
calibrated against the donor's fixtures and importing them would be importing unearned
constants. Open when a real multi-repo brain exists to re-calibrate against. (S-G track,
second-donor section.)

**Founder-gated — only open if a partner actually asks (scope-honesty gate already recorded in each sprint):** S-K6 (Drive/Gmail), S-M3 (live co-presence).

---

## YC push (7-day) — ACTIVE track: S-A…S-E (ship to the first design partner)

Goal: **ship a praxis the first design partner (committed; friend's startup) installs and runs on HIS real data — his agents execute a certified skill encoding HIS team's rules, citing his source.** Submission ~2026-07-29. **Delivery is local-first (ADR-0005):** praxis-cli on his machine, his data never leaves it (partner pipelines deterministic-only or local Ollama — never a third-party LLM API); the hosted cloud of ADR-0004 is the post-YC scaling model, described in the app as roadmap. His AI pains, in priority order: token burn from whole-repo scanning → the compiled brain replaces scanning; hallucinations → verbatim cite-or-refuse; wrong architecture/libs, redone decisions, style → certified conventions. Supersedes the YC1–YC5 track (2026-07-23). Full plan + gap audit: `~/.claude/plans/lets-update-the-eldrion-streamed-sunset.md`. Guardrails (also `CLAUDE.md` auto-mode section): donors read-only + radioactive blacklist (hook-enforced by `donor_guard.py`), faithfulness first, proprietary throughout, auto sessions execute settled scope only.

### S-A — praxis-cli: the installable product

- **Goal:** a rebranded, tested, installable `praxis-cli` serving a praxis brain over MCP into Claude Code + Antigravity (compat is free — the two `artifact.py` are byte-identical, so `load_artifact(verify=True)` accepts a praxis brain unchanged).
- **Work:** confirm Antigravity's MCP config path/format FIRST (WebSearch; fallback = Claude Code auto + a manual-config doc for Antigravity). Copy `eldrion-cli/surfaces/cli/` **+ its 999-test suite** → `F:\Desktop\praxis-cli` (NEW repo); rebrand **user-facing strings only** (`eldrion`→`praxis`, `~/.eldrion`→`~/.praxis`, `ELDRION_*`→`PRAXIS_*`, MCP entry); repoint `get_brain_dir()` → `~/.praxis/brain` (honor `PRAXIS_BRAIN_DIR`); `connect` → Claude Code + Antigravity; park cloud commands (`login`/`push`/`pull` exit with "post-YC"). Add the honesty grep to the cli suite. Build a **wheel**; verify install in a clean venv.
- **Reuse:** the entire eldrion-cli CLI + its test suite; `build-error-resolver` agent for mechanical import breakage.
- **Tooling / guardrail:** **never touch** `PROTOCOL_VERSION="2024-11-05"` / `BRAIN_FORMAT_VERSION` / `BRAIN_SCHEMA_VERSION` (compatibility contracts). Donors stay unmodified (hook-enforced).
- **Gate:** cli suite green in the new repo; `praxis mcp` serves ≥1 certified skill with clickable permalinks (`verify=True`); `connect` idempotent (Claude Code + Antigravity-or-doc); wheel installs in a clean venv → `praxis --help` works. Commit (praxis-cli repo).

### S-B — Generalization on a real stand-in repo, deterministic-only

- **Goal:** prove the partner path on a repo that isn't ruff, with **zero LLM calls** (the partner privacy guarantee, demonstrated) — brain = repo history + repo docs, host-agnostic.
- **Work:** eval-first (`tests/test_local_docs_faithfulness.py`, baselined RED→GREEN). Diagnosis: `compiler/providers/markdown.py` emits structural `defines <heading>` claims with **no `evidence_url`** — not team rules. Fix (reuse ladder): a new `connectors/local_docs.py` (mirrors `github_threads.ingest`) walks a repo's `*.md`, paragraph-chunks them as `language="conversation"` with `metadata["url"]="<relpath>#L<start>-L<end>"`, then the **existing `ConversationCompiler`** claims verbatim rule-spans — faithfulness + permalinks for free, zero new extractor. Then full pipeline on a real stand-in repo → distill → a certifiable skill. (`git_history.py` architecture map + commit messages available as secondary sources; not needed to meet the gate.)
- **Reuse:** `connectors/github_threads.py` shape, `ConversationCompiler`, distiller — all existing.
- **Gate:** faithfulness 100% on the stand-in corpus, zero ruff-tuning, **zero outbound LLM calls** (auditable); ≥1 certifiable skill from docs conventions with working file+line permalinks; suite green. Commit. (The executions/week **skill-read counter** moved to S-C — it lives in praxis-cli's *serve* path, S-C's instrumentation home, G6a.)

### S-C — Onboard the design partner

- **Goal:** he installs it, builds HIS brain, and his agents execute his team's certified rules — the product moment and the YC traction artifact.
- **Work:** install the wheel on his machine (confirm his OS first); `praxis build` on HIS repo (**deterministic-only — no third-party LLM on his data, ever**); walk his 4 pains and certify the rules behind them (he approves — he is the named certifier); `praxis connect` into his IDE(s). **Instrument: (a) the executions/week skill-read counter in praxis-cli's mcp serve path (G6a, moved from S-B), (b) time the cold run end-to-end (TTFCS, first real number), (c) token before/after on ONE real task in his repo — same task with/without the brain, record IDE-reported usage, publish whatever it says.** Ask his consent for the demo video (offer redaction; fallback = record on the stand-in brain, keep his for metrics + quote).
- **Reuse:** everything from S-A/S-B; no new code expected beyond fixes.
- **Gate:** his agent executes ≥1 certified skill encoding HIS team's rule, citing his source; TTFCS + token-delta recorded honestly; **he is actually running it.** Commit (fixes + instrumentation only — his data never enters the repo).

### S-D — Conditional: MR-thread adapter OR ask surface

- **Only if** S-C shows his rules aren't covered by repo docs/history, pick the one that serves him more:
  - **MR-thread adapter** (his host, once confirmed): GitLab = plain REST via stdlib `urllib` (**`python-gitlab` is LGPL-3.0 — banned**); Bitbucket = `atlassian-python-api` (Apache-2.0, verify LICENSE at adoption). Clone the `github_threads.py` fetch/cache/ingest shape; per-comment chunks + permalinks.
  - **Cite-or-refuse ask surface** (light): answers composed ONLY from cited claims over the existing `ask`/`search` MCP tools; refuses when no claim covers the question. Doubles as the YC demo link (static/Vercel — not a backend).
- **Gate:** adapter claims permalinked + faithful on his real threads; or the ask surface demonstrably refuses uncovered questions and cites everything else. Commit.

### S-E — Capture + submit

- **Goal:** turn his usage into the YC application; submit.
- **Work:** metrics from real usage (TTFCS, token-delta, skill-reads); his consented, attributed quote into `positioning.md`; record the ~75s video (his brain with consent, else stand-in) — Claude Code beat + Antigravity cameo (model-agnostic MCP reach); rewrite `docs/yc/` to the design-partner + local-first story with hosted-SaaS as the articulated scaling model (**Fable writes the prose; a Sonnet honesty pass verifies every figure first — Fable never originates a number**); extend the honesty grep repo-wide (G3).
- **Reuse:** S4 docs + `tests/test_yc_gate.py`; the S-C artifacts.
- **Gate:** ≥1 real design partner using it; ≥1 real attributed quote; video exists; 4 `docs/yc/` docs; honesty grep zero repo-wide (both repos). Submit.

### S-F — Cloud serving gateway: local-compile → push sealed brain → serve (ADR-0006)

- **Goal:** the CLI links a local IDE to a **hosted** praxis brain the way eldrion-cli did, but stronger: compilation stays client-side (raw repo never crosses), only the hash-sealed artifact is pushed, and a **stateless** gateway serves it. Single-tenant lean cut; multi-tenant/billing stay post-YC (S8–S9).
- **Boundary (hard):** raw repo NEVER reaches our cloud; our cloud runs NO inference. Only the sealed `.tar.gz` (verbatim source spans inside) crosses, on explicit `push`. A mechanical eval asserts the push payload is the artifact and nothing else.
- **Transient-local model (ADR-0006, locked):** `push` **securely deletes `~/.praxis/brain/` on confirmed upload** (safe — the brain is a deterministic, reproducible derivative of the repo, never precious state); `connect --remote` serves from the cloud gateway and **writes no local brain dir** (employees never materialize the artifact). The brain lives in exactly one place — the endpoint — behind auth/subscription.
- **Work (eval-first, RED→GREEN before any cloud code):**
  1. **Round-trip eval:** compile → `package_artifact_in_memory` → push (to a test gateway) → pull → `load_artifact(verify=True)` succeeds and `brain_hash` matches; a byte-flipped blob fails closed (extends ADR-0003 across the network).
  2. **Serving-parity eval:** the HTTP/SSE gateway returns byte-identical tool results to the stdio server for `initialize`/`tools/list`/`skills`/`ask` (reuse `tests/test_skill_serving_e2e.py` harness against the ASGI route).
  3. **Auth eval:** missing/invalid bearer → 401; valid → served.
  4. **Privacy-boundary eval:** the push payload contains only artifact files (claims/graph/skills/manifest) — no raw repo paths, no files outside the brain dir.
  5. **Post-push-delete eval:** after a successful `push`, `~/.praxis/brain/` is absent on disk.
  6. **Remote-serve-is-fileless eval:** `connect --remote` returns the certified skill from the cloud gateway while **zero** local brain files exist on disk.
  Then implement: content-addressed blob store keyed on `brain_hash` (`<hash>.tar.gz`, filesystem for single-tenant) + a `workspace_id → brain_hash` ref (instant rollback); a stateless ASGI gateway (FastAPI/Uvicorn) whose MCP route **reuses `BrainMCPServer.handle_request` verbatim** over HTTP/SSE; CLI `push` (with delete-after-success)/`pull` (explicit opt-in, not the default)/`connect --remote` (unpark the donor cloud commands — `connect --remote` already scaffolded in `connect_service.py`); bearer-token auth in `~/.praxis` config (never in-repo).
- **Reuse:** `package_artifact_in_memory` + `load_artifact(verify=True)` (transport contract, exists); `BrainMCPServer.handle_request` (serving logic, exists); `connect_service` `remote=True` path (exists); eldrion `cloud/{mcp,storage,deploy}` **shape only** (read-only donor — harvest the shape, build lean, never port/edit).
- **Tooling / OSS:** FastAPI (MIT) + Uvicorn (BSD-3); `boto3` (Apache-2.0) only if S3-compatible storage is used (bucket is a service, not vendored code). **BAN: MinIO server (AGPL-3.0)** — copyleft trigger on a networked proprietary service; use filesystem or a managed S3 bucket instead. MCP HTTP/SSE framing hand-rolled over the existing JSON-RPC `handle_request` first; `modelcontextprotocol` Python SDK (MIT) only if hand-rolling the SSE transport fights the spec.
- **Gate:** all 6 evals green; a locally-run gateway serves a pushed brain to `connect --remote`-wired Claude Code with a certified skill returned **while no local brain dir exists** (post-push-delete + fileless-serve hold); tamper + bad-auth fail closed; suite green; `/faithcheck` green. Commit + push `GowipeNo1/praxis`. (Deploy config — Dockerfile + a free host — is a follow-on; the gate is a working local gateway, not a live public URL.)

---

## S1 — Precision-judge repoint (closes extraction)

- **Goal:** the Gemini backup becomes a judge over the 342 deterministic candidates (keep/drop + confirm verbatim), replacing the empty-turn escalation the recall probe showed adds ~nothing. Attacks the real weakness: precision (~50% of surviving candidates are discussion-shaped noise).
- **Work:** `gemini_judge_span(candidate, turn)` in `src/praxis/compiler/providers/llm_extract.py` (batched, rate-limited); repoint escalation in `conversation.py` behind `PRAXIS_LLM_JUDGE=1` (default off → suite stays free). Build a precision holdout: ~20 labeled ruff spans (real convention vs rule-shaped noise); measure precision before/after.
- **Reuse:** `llm_extract.py`, faithfulness gate, existing candidate pipeline.
- **Gate:** holdout precision ≥ 0.8 with recall not collapsing; faithfulness 100%; suite green. Commit.
- **Env:** fresh `GEMINI_API_KEY` in env (never in files; previous key burned + rotated).

## S2 — Distiller v0 (D4)

- **Goal:** cluster surviving claims by process signature → draft one SKILL.md per cluster via draft → critique(faithfulness) → revise; `[uncited]` steps block certification.
- **Work:** `distiller/skill_distiller.py` — cluster by (predicate + normalized topic + process-verb signature); simple counting, no sklearn. Drafts must conform to the Agent Skills spec (`docs/reference/agent-skills/`) so certified skills execute in any adopting runtime (Claude Code, Cursor, Copilot, Codex, Gemini CLI…). Critique asserts every step carries a real `evidence_url`. CLI `commands/skills.py`: `praxis skills draft|list|approve`.
- **Reuse:** `brain/artifact.py` + skills path in `brain/mcp_server.py`; command auto-load in `app.py`; `.claude/skills/skill-creator` as authoring reference.
- **Tooling:** near-dup clustering: stdlib `difflib` first; rapidfuzz (MIT) only if measurably too slow; **never `python-Levenshtein` (GPLv2)**.
- **Gate:** ≥1 SKILL.md, every step permalinked; `[uncited]` blocks `approve`; drafter faithfulness eval passes. Commit.

## S3 — Certify + execute + record (D5) — THE spike go/no-go

- **Goal:** approve one skill → serve via the `skills` MCP tool → Claude Code executes it citing real ruff URLs → screen-record. Also record the `get_context`/`search` coding beat on the praxis repo itself.
- **Work:** `praxis skills approve` → certified store served by `mcp_server`; register praxis MCP in Claude Code; execute; record raw.
- **Reuse:** `brain/mcp_server.py` skills tool, `commands/mcp.py` serve path; `.claude/skills/mcp-builder` references (Python MCP best practices + `evaluation.md` rubric).
- **Tooling:** test with `modelcontextprotocol/inspector` (MIT), **pinned ≥ 0.14.1** (CVE-2025-49596 fixed there). FastMCP (Apache-2.0) only as fallback if the ported stdio server fights Claude Code registration.
- **Gate (THE spike gate):** messy public threads → ≥1 certified evidence-cited skill → agent executes on video, citations clickable. Failure = precise breakage list (extraction? clustering? drafting?) → revise before any YC writing. Commit + archive recording.

## S4 — YC application (Part 3)

- **Goal:** `docs/yc/` written around S3's evidence; demo video; submit (don't wait for productization).
- **Work:** `positioning.md` (moat = governance artifacts; extraction commoditizes, we ride it; structural 80–90% margin, never anchor on token savings; prepared answers — "next model extracts natively?" → commoditizing extraction helps us; "why not Graphiti/Zep/Mem0?" → memory isn't governance: theirs is probabilistic and uncertified, ours is deterministic, verbatim-cited, human-approved). `application_answers.md` (real numbers only: 141k entities / 112k claims on eldrion-os, CLI v1.9.x shipped, 5 connectors, spike artifacts; solo-founder framing pre-empted). `metrics.md` (time-to-first-certified-skill, executions/week, faithfulness pass-rate). Demo 60–90s, 5 beats: RFS hook → cited claims → certified skill executes with clickable URLs (weighted beat, narrated "nothing executes without a human-approved, evidence-bound record") → turnover "why" beat → coding beat. Close: "One brain per team. Your company, compiled."
- **Reuse:** S3 recording; eng-leader quotes from the parallel non-code track.
- **Tooling:** study garrytan/gstack (YC CEO's published agentic-engineering discipline) for positioning/demo-framing signal.
- **Gate:** 4 docs + video exist; `grep docs/yc/` finds zero superiority/jitter refs; ≥3 eng-leader quotes included. Submit.

## S5 — Distiller hardening + drift v0

- **Goal:** production evals for both LLM steps; certified skills go stale when contradicted; extractor proven beyond ruff.
- **Deferred from S1 — judge recall 0.778 → ≥0.8.** S1 accepted precision 1.0 / recall 0.778 on `gemini-flash-lite-latest`; the last 2 misses are standing rules phrased as changelog/help text that the lite model drops. Recover here with (a) a more capable judge (paid Gemini tier or the product's local Ollama path — `gemini-flash-latest` 429s on free tier) and/or (b) a proper train/holdout split so the prompt can be tuned without overfitting the eval. Re-examine borderline label 161 (`evals/conversation_precision_holdout.json`) during the re-label. Lift `RECALL_FLOOR` in `test_after_precision_gate` back toward 0.8 as recall recovers.
- **Work:** grow evals 12→100 per LLM step (spike breakpoints = the backlog). Drift v0: a new claim contradicting a certified skill's evidence flags the skill stale (a projection over claims, no new object types). Second-repo validation: full extract pipeline on another high-discussion public repo; faithfulness + precision hold without ruff-specific tuning.
- **Reuse:** existing eval suites, claim store in `brain/artifact.py`, `connectors/github_threads.py` unchanged (different repo arg).
- **Tooling:** DeepEval (Apache-2.0, pytest-native) when pytest-parametrize strains; Inspect AI (MIT, UK AISI) as complement for MCP tool-use evals; promptfoo optional-only (OpenAI-acquired Mar 2026 — re-evaluate if license changes).
- **Gate:** 100+ evals green with a 20% untouched holdout; a manufactured contradiction flags its skill stale; second-repo faithfulness 100%. Commit.

## S6 — Onboarding wedge

- **Goal:** `praxis onboard <area>` — a compiled handover brief (files, owners, hotspots, open threads, why-chains) as a projection over existing claims; formalize `get_context(task)` MCP tool.
- **Work:** projection query + brief renderer; reuse `primitives/context_package.py` shape for `get_context`. Honest measurement: 5–10 real tasks with/without; publish whatever it says.
- **Reuse:** `ContextPackage`, existing claim/graph query in `brain/`.
- **Gate:** brief renders on praxis + ruff; measurement published. Commit.

## S7 — Private-data connectors

- **Goal:** Slack export-ZIP ingestion against a design partner's real workspace; PII redaction before claims persist.
- **Work:** `connectors/slack_export.py` mirroring `github_threads` (fetch/ingest split, one chunk per authored turn, permalink metadata; stdlib `json`+`zipfile` — no better parser exists). PII redaction pre-persist: Presidio (MIT, Python-native) primary vs Phileas (Apache-2.0) head-to-head — Phileas's versioned redaction policies align with the audit moat, but its Python port is tiny; expect Presidio to win. Then Slack API app via `python-slack-sdk` (MIT) + consent/DPA flow.
- **Reuse:** `github_threads.py` structure verbatim; conversation extractor unchanged (`language="conversation"`).
- **Tooling:** mine ECC AgentShield patterns for ingested-content guardrails (prompt-injection surface).
- **Gate:** Slack export → claims, faithfulness held; PII redacted pre-persist (recall spot-checked); consent flow. Commit.

## S8 — Team layer

- **Goal:** hosted workspace/members, hosted MCP gateway, certification queue as a thin web page (not Atlas).
- **Work:** rebuild (not copy) the workspace/members schema (reference eldrion `cloud/workspace/models.py`); real permission/DPA flow for third-party data; certification-queue page on FastAPI (MIT) + Uvicorn (BSD-3).
- **Gate:** two users — one certifies a skill the other's agent executes; audit trail clickable. Commit.

## S9 — Commercial

- **Goal:** billing + go-to-market + name.
- **Work:** `stripe-python` (MIT) (free solo / per-seat floor + skill-execution consumption); marketing page on eldrion.in (staratlas repo only, per standing rule); final product name decision (trademark/domain; rename = find/replace of `praxis`); design-partner conversions.
- **Gate:** billing works end-to-end; ≥1 paying design partner or committed pilot. Commit.

---

## Code-architecture brain + multi-forge threads — track: S10–S12

Two capabilities, three sprints, one session each. **S10 is praxis-cli; S11/S12 are the praxis kernel** — different repos, no ordering dependency between the two tracks. **Cut lines:** S10 ships alone and lifts every repo's brain immediately; S11 ships GitLab alone (the dispatcher makes S12 a small add); S12 is optional until a Bitbucket partner appears. Downstream (post-S12, not in scope): port the kernel connectors into praxis-cli the same mechanical way other connectors propagate.

## S10 — Code-architecture brain (praxis-cli)

- **Goal:** `praxis build --code <path>` compiles a repo's **source** into a faithful structure + architecture graph and merges it with docs conventions and git-history into **one sealed brain** the MCP server serves. A docs-free repo still yields a genuine brain. Reuse over rebuild: **port** the kernel's ast `SourceCompiler` — the code engine already exists in praxis-cli's sibling.
- **Decisions (user-confirmed):** (1) one merged brain — code + docs + git history in a single `build` pass; (2) true architecture graph — port the kernel ast compiler (`contains`/`imports`/`inherits`/`calls`), **no** LLM/semantic code summaries (paraphrase crosses ADR-0001); (3) `evidence_url` permalink on **every** code claim kind.
- **Work (eval-first):**
  1. **`runtime/connector/connectors/local_code.py`** (new, mirrors `local_docs.ingest → (documents, chunks)`): walk source by an extension→language map covering `SourceCompiler.supported_languages`; reuse `_SKIP_DIRS` + skip radioactive-blacklist filenames; one `DocumentContract` per file; chunk each with the existing `SourceChunker` (top-level-block + import-preamble chunks); set `metadata["url"]="<relpath>#L<start>-L<end>"`. Deterministic, offline, praxis-native (no `"eldrion"` literal).
  2. **Port the ast compiler → `runtime/compiler/providers/source.py`** (from kernel `src/praxis/compiler/providers/source.py`, imports rewritten): emits `contains`/`imports`/`inherits`/`calls` + inherits relationships; at every claim site set `metadata={"evidence_url": chunk.metadata.get("url",""), "human_readable": <object>}`. Parses `chunk.text`, degrades to the regex path (`chunk.metadata["declaration"]`) on `SyntaxError`. **Guard:** if replacing the regex provider reddens the existing compile suite, land it as `providers/source_ast.py` used only by `--code` and leave the regex provider untouched.
  3. **`compile_repo_code(repo_path, repo) -> (entities, claims, relationships)`** in `commands/skills.py` (mirrors `compile_repo_docs`): `local_code.ingest` → ast `SourceCompiler` → dict-dedup entities, concat claims + relationships.
  4. **Merge in `commands/build.py`:** generalize `_build_from_docs → _build_offline(docs, code, repo)`, add a `code: Path` option. Accumulate entities(dedup-by-id)/claims/relationships from whichever of `--docs`/`--code` are given; **fold git-history claims** when the target is a git repo (reuse the existing extractor behind `brain_export_service`); fold certified skills; one `write_artifact(...)`. Backward-compat: `--docs` alone = today's brain byte-for-byte.
- **Reuse:** kernel ast `SourceCompiler` (port), `SourceChunker`, `local_docs.py` shape, the `<relpath>#L…` permalink pattern, `write_artifact`, the git-history extractor, the `compile_repo_docs` dict-dedup shape.
- **Tooling / guardrail:** stdlib `ast` only, no new dep; offline, no LLM (ADR-0005). Never touch `PROTOCOL_VERSION`/`BRAIN_*_VERSION`. Honesty grep (`test_praxis_harvest.py`) must stay green on new files.
- **Gate:** new `tests/test_code_faithfulness.py` — over a sample with an import/subclass/call, **every** code claim has `object ∈ chunk.text` and `metadata["evidence_url"]` matching `<relpath>#L\d+(-L\d+)?`, and all four predicates appear; **docs-free** smoke (`build --code <no-md dir>` seals an architecture brain) + **merge** smoke (code + `.md` → both claim kinds in one brain) green. Full praxis-cli suite + honesty grep green. Commit `GowipeNo1/praxis-cli` (hold push for user okay, per praxis-cli convention).
- **Honest ceilings:** `calls` edges are name-based (0.9 confidence, no scope resolution). No NL summary of what code *does*. Optional later: route in-code docstrings/comments to `ConversationCompiler` as verbatim chunks for the stated "why" (deterministic, ADR-0001-safe) — not in this sprint.

## S11 — Multi-forge thread dispatcher + GitLab + `praxis fetch` (kernel)

- **Goal:** MR/PR discussion threads ingest from **any** forge, routed by the repo's host. Ship the dispatcher + GitLab (GitHub already works, untouched) + a `praxis fetch` command. Deterministic, stdlib-only, faithful. (This is the S-D "MR-thread adapter", built properly and host-agnostic.)
- **Work (eval-first):**
  1. **`connectors/thread_common.py`** (new): the shared helpers the new connectors need — `doc_id`/`chunk_id` (uuid5 over `workspace/host/repo/path`), `checksum` (sha256), `end_line`. `github_threads.py` stays **untouched** (working + tested); only the new connectors import these.
  2. **`connectors/dispatch.py`** (new): `parse_repo(url_or_slug) -> (host, slug)` (full URL for the three public hosts or a bare `owner/repo`; self-hosted GitLab via explicit `host=` override); `fetch_threads(url_or_slug, cache_dir, *, host=None, api_base=None, **kw)` routes + writes `host` into `index.json`; `ingest(cache_dir, workspace, repo)` reads `index.json["host"]` (default `"github"` for legacy caches) and routes.
  3. **`connectors/gitlab_threads.py`** (new, mirrors `github_threads.py`): stdlib `urllib`, `PRIVATE-TOKEN` header; `GET {api_base}/api/v4/projects/{enc-slug}/merge_requests?order_by=updated_at&per_page=100` then per-MR `/notes`; cache `threads/<iid>.json` + `index.json{"host":"gitlab"}`; one chunk per authored turn (MR description + each note), permalink = MR `web_url` + `#note_<id>`; `language="conversation"`.
  4. **`commands/fetch.py`** (new, auto-mounts via `app.py:load_commands`): `praxis fetch <url-or-slug> [--host] [--api-base] [--cache] [--max-threads] [--min-comments]` → `dispatch.fetch_threads`. Token per host env var.
  5. **Wire ingest to the dispatcher:** `commands/skills.py:compile_cached_threads` (and thus `build.py`) swap the hardcoded `github_threads.ingest` → `dispatch.ingest`. Default-github fallback keeps ruff/flask/express caches + their tests green with zero change.
- **Reuse:** `github_threads.py` fetch/cache/ingest shape (copy structure, don't edit), `ConversationCompiler` (faithfulness + permalinks free on `language="conversation"`), `tests/test_slack_export.py` fixture pattern, `app.py:load_commands` (zero wiring).
- **Tooling / guardrail:** **stdlib `urllib` only — zero new deps.** `python-gitlab` is **LGPL-3.0 → BANNED**. Tokens in env only. Live GitLab fetch is smoke-verified only with partner creds (honest — same as GitHub/Slack fetch); **ingest is fully fixture-tested.**
- **Gate:** `tests/test_dispatch.py` (parse_repo on 3 URL forms + bare slug + self-hosted override; ingest routes by host; legacy no-host cache → github) + `tests/test_gitlab_threads.py` (synthetic fixture: per-note chunks, permalink shape `gitlab.com/.../-/merge_requests/N#note_M`, deterministic uuid5 across two ingests, faithfulness `claim.object ∈ chunk.text`) + `praxis fetch --help` mounts. Full suite (baseline **258 pass / 4 skip**) + `/faithcheck` (38/38, real-ruff invariant must RUN) green → commit + push `GowipeNo1/praxis`.

## S12 — Bitbucket thread connector (kernel)

- **Goal:** add Bitbucket to the dispatcher — the isolated follow-on that completes three-forge coverage.
- **Work (eval-first):** **`connectors/bitbucket_threads.py`** (new, same shape as GitLab): stdlib `urllib`, `BITBUCKET_TOKEN` (Bearer or app-password Basic); `GET /2.0/repositories/{ws}/{repo}/pullrequests?pagelen=50` then per-PR `/comments`; cache `index.json{"host":"bitbucket"}`; permalink from PR `links.html.href` + `#comment-<id>`; comment body `content.raw`; one chunk per authored turn, `language="conversation"`. Register the host in `dispatch.py` (already extensible from S11).
- **Reuse:** the S11 dispatcher + `thread_common.py`; `gitlab_threads.py` as the direct template.
- **Tooling / guardrail:** stdlib `urllib` — `atlassian-python-api` (Apache-2.0) is **allowed but skipped** as an unnecessary dep for simple GETs (reuse-ladder rung 3). Live fetch partner-gated; ingest fixture-tested.
- **Gate:** `tests/test_bitbucket_threads.py` (synthetic fixture: per-comment chunks, permalink shape, determinism, faithfulness) + dispatch routes `bitbucket` correctly. Full suite + `/faithcheck` green → commit + push `GowipeNo1/praxis`.

---

## Demo-readiness + the untested half — track: S-R1…S-R10 (praxis-cli)

Origin: a 69-agent adversarial audit of the praxis-cli demo path, 2026-07-25. 59 findings, each reproduced by an independent verifier before being recorded; **all 12 blockers already shipped** in 0.1.9/0.1.10 (the `ask` honesty breach — a hardcoded 0.75 rendered as a measured confidence with the `[DRY RUN]` label stripped; the banner showing the donor's name + a fabricated "Version: 1.0.0"; `sync` sealing an empty brain OVER a good one on a repo-folder rename; missing `Any`/`Tuple` imports killing 30 modules on every Python < 3.14). Backlog + verified repros: `docs/DEMO_READINESS_AUDIT.md`. Re-triage found 10 of the 46 "open" items already fixed; **~36 reproduce, collapsing into ~14 root causes** — most findings are one defect seen from several commands, so sprints are grouped by cause, not by symptom.

**Standing rules for this track.** Docs are **duplicated byte-identically** in `praxis-cli/docs/` and `Eldrion/public/docs/` (served at eldrion.in/docs) — every doc fix lands in **both**, and the Eldrion commit redeploys the site. Every behavioural fix carries a regression test that fails without it (these bugs already slipped past a 1000+ test suite). Sprint order is deliberate: **S-R1 first** because it is the control that stops the whole class recurring; **S-R5 is the riskiest** (it moves chunk boundaries, so eval-first is mandatory). **Cut lines:** S-R1–S-R2 ship alone and are pure win; S-R8–S-R10 are the untested online half and can be deferred as a block, but **S-R9 contains a live data-loss defect** and should not wait long.

**Scope honesty:** S-R1…S-R7 close an audit of *one surface* (offline). They make the product coherent and honest, not complete. Still uncovered after all ten: the kernel repo has never been audited; scale/incremental compile is unproven; and claim **predicates are often semantically wrong** (`local/praxis-cli · prohibits · "Telemetry is stored on your machine…"`) — faithfully quoted, wrongly labelled. That last one is extraction quality, which `CLAUDE.md` says is explicitly not the moat; it is listed so it stays a decision, not an oversight.

## S-R1 — CI: the control that stops this class recurring

- **Goal:** the suite runs on every Python the package claims to support, not just the dev machine's 3.14.
- **Why first:** the 3.10–3.13 crash shipped *because* there is no CI — `.github/workflows` does not exist. This protects every sprint after it.
- **Work:** GitHub Actions workflow running `pytest` + the honesty grep on a **3.10 / 3.11 / 3.12 / 3.13 / 3.14** matrix (`requires-python = ">=3.10"`), plus a `python -m compileall` step so missing-import defects fail fast rather than at first call.
- **Reuse:** the existing suite and honesty grep (`tests/test_praxis_harvest.py`); no new tooling.
- **Gate:** matrix green on all five; **reverting one typing import must redden the 3.12 job** (proves the control actually works, not just that it runs). Commit `GowipeNo1/praxis-cli`.

## S-R2 — Truthful docs, no fabricated numbers

- **Goal:** nothing user-facing states a fact the code cannot produce. **Findings:** 6, 20, 28-residual, 30, 32, 37, 38, 39, 42.
- **Work:** `runtime/history/quality_gate.py:136` — no `judged == 0` guard, so `history gate` prints "Precision: 0%" computed from zero judged claims → report `n/a (0 judged)`, cap the sample rule at what exists (same honesty class as the 0.1.9 confidence fix). `commands/brain.py:58` `hits[:limit]` prints the capped count as the total → "showing N of M". `runtime/retrieval/ranker.py:11-15` hardcoded provider weights + `vector.py` `"mock-local"` / `score: 1.0` surface via `debug retrieve` as if measured → label the mock tier or suppress the score. `contracts/config_contract.py:6` `version = "0.1.0"` printed by `config list` → single-source from `current_version()` (already used by `version.py` + the banner). Kit `:75` claims TTFCS is "Printed by `build`" — `build` prints only elapsed time → drop the claim. Kit `:25` documents `praxis build --docs` with **no path**; the option requires a value. README `:78-86` shows a `graph` sample the code cannot emit (`imports` is a claim, never an edge; real output uses `→`, no path) → replace with real captured output.
- **Housekeeping:** mark findings 3, 4, 8, 10, 15, 17, 18, 25, 41 (+28 in part) fixed in `docs/DEMO_READINESS_AUDIT.md` so the backlog stops overstating what's open.
- **Gate:** **every** command string in README/kit/privacy docs executed and confirmed to exist and behave as written; no fabricated figure remains; both doc copies updated; Eldrion redeployed.

## S-R3 — Telemetry, actually wired (local-only) · ADR-0008 first

- **Goal:** make the privacy doc true by implementing what it already describes. **Findings:** 14, 19, 26.
- **Verified current reality:** **no telemetry is collected or transmitted at all.** `TelemetryService` is never instantiated outside its own tests; `~/.praxis/telemetry.json` is never created; the documented `praxis config set telemetry off` fails **twice over** — wrong key (`ConfigContract` has `telemetry_enabled`) *and* unaccepted value (`off`; only `true/false/1/0/yes/no`); and `is_enabled()` greps `./.praxis/config.toml` while `config set` writes `~/.praxis/config.json` — two files, two key names, wired to nothing. (User chose to implement rather than delete — the one exception to this track's docs-honest default.)
- **Work:** **ADR-0008 first** (gate rule 5): what is counted, that it is **local-only and never transmitted** (consistent with ADR-0006 residency), where stored, how to disable. Then instantiate the service in the container; record the counters the doc already claims (skill reads, builds); make **one** opt-out authoritative — the documented `praxis config set telemetry off` (alias `telemetry`→`telemetry_enabled`, accept `on/off`) **and** `PRAXIS_TELEMETRY=0`, both reading the same file the setter writes.
- **Guardrail:** **no network call, ever** — asserted by test, not by intent.
- **Gate:** the documented opt-out works verbatim; counters written locally; a test proves nothing leaves the machine; privacy doc matches behaviour in both copies.

## S-R4 — Certified skills record who approved them · ADR-0009 first

- **Goal:** make the **accountability** half of the moat real in the artifact. **Finding:** 13.
- **Why:** `CLAUDE.md` invariant #2 ("Moat = certification + accountability … governance artifacts a named human approved") and ADR-0002 ("a skill's authority *is* that a human approved it") — but `approve_skill` (`commands/skills.py:88-105`) copies bytes: **no approver, no timestamp, anywhere.** The kit tells partners "your name is on it" and its own evaluation lens asks "is the accountability trail clear?" — a partner will test exactly this and find nothing.
- **Work:** **ADR-0009 first** (identity source + what is recorded). Then stamp `approved_by` / `approved_at` / `device_id` into the certified skill's frontmatter at approval, and surface it in `skills list`.
- **Reuse:** `contracts/identity_contract.py:23` `UserIdentity` already carries name / email / device_id / linked GitHub username from `~/.praxis/profile.json` — **no new identity infrastructure.**
- **Gate:** approving records a real identity; `skills list` shows it; approving with **no** profile fails loudly rather than recording an anonymous approval; the sealed brain carries it through `load_artifact(verify=True)`.

## S-R5 — The deliverable: stop mangling evidence · eval-first, riskiest

- **Goal:** a certified SKILL.md that reads like prose a human would sign. **Findings:** 9, 11, 16, 29 (and makes README's graph sample true, 38).
- **Root cause:** `connectors/local_docs.py:61-75` `_paragraphs` joins hard-wrapped lines with `\n`; `providers/conversation.py:258-285` `_extract_spans` then splits on `splitlines()` — so **one wrapped sentence becomes fragments**. This is the true source of "It writes operational", which 0.1.9 only band-aided with an ellipsis in `explain`. Then `runtime/skills/skill_distiller.py:344` re-prefixes `- ` onto objects that already start with a bullet (doubled bullets).
- **Work:** unwrap hard wraps *within* a paragraph at ingest (preserve real breaks at blank lines and list boundaries); strip leading list markers before re-prefixing; `conversation.py:327` consume the `doc_path` `local_docs.py:101` **already emits**, so docs entities stop all being named after the repo slug; `runtime/compiler/providers/source_ast.py:135` emit a resolvable entity id as edge `target` instead of a bare base-class name, so inbound edges resolve and `graph` stops printing "(no relationships)" on nearly every row.
- **Risk:** this moves chunk boundaries, so evidence line ranges and claim substrings shift. **Eval-first is mandatory** — baseline the faithfulness suites RED→GREEN *before* touching extraction.
- **Gate:** `test_faithfulness.py` + `test_local_docs_faithfulness.py` + `test_code_faithfulness.py` green; **permalink line ranges still resolve to the quoted text**; a certified skill contains no mid-sentence fragment and no doubled bullets; `graph` shows real edges.

## S-R6 — No dead ends, no false success

- **Goal:** every terminal state names a real next step, and nothing reports success for work it did not do. **Findings:** 1, 2, 7, 12, 21, 27, 33, 34, 36, 46.
- **Work:** `commands/status.py:98` ticks brain "✓" on `manifest.json` merely existing, and `commands/build.py:141` writes the artifact *before* the empty check at `:148`, then prints `Next: praxis push` unconditionally → gate both on `knowledge_nodes > 0` / `repositories`. `commands/rebuild.py:70` calls `sync.callback`, but `sync` **is** the callback → `AttributeError` → silent `except` fallback, and `:76` prints "✓ Company Brain rebuilt" regardless → call `sync(...)` directly, delete the fallback **and the `unittest.mock.MagicMock` import sitting in production code** (`:68`). `commands/skills.py:268` still re-suggests `praxis skills draft --docs .` *after* that command produced nothing (the 0.1.9 fix landed only halfway) → gate the hint on whether the last action produced anything. `core/workspace.py:16` `exists()` disagrees with `list()` (`:91`), so the auto-heal in `commands/workspace.py:47-53` throws into a bare `except` → align the contract. `commands/repo.py:56` empty listing has no `praxis repo add` hint; `commands/connect.py:71-73` has no branch for "nothing detected"; `commands/init.py:129-130` points at `praxis sync` while every other surface says `build`, and prints `praxis ask "...."` (four dots).
- **Gate:** each fixed path has a test asserting the printed guidance names a command that **exists**; no command prints success for a no-op.

## S-R7 — Rendering integrity and path robustness

- **Goal:** what is printed is what the data says, at any terminal width, for any repo name. **Findings:** 22, 23, 24, 31, 35, 40, 43, 44, 45.
- **Work:** **Evidence fidelity (user-chosen):** render markdown as terminal styling — `**bold**` becomes actual bold — instead of deleting the markers, so nothing is removed from a string shown in quotes; add `--verbatim` to dump the exact stored object. Rewrite `clean_evidence` (`commands/explain.py:17-33`), which currently strips `**`/`__`/backticks *and then* prints the result inside `“ ”` — quoting altered text in a product whose whole claim is verbatim citation. `commands/graph.py:55,60` — unescaped brain text reaches Rich (`brain`/`explain`/`history` were escaped in `3f40e08`; `graph` was missed). Same class in Typer help: `skills.py:277` "Refuses any `[uncited]` step" renders as "Refuses any  step" — **one reword closes findings 35/40/43**. `core/console.py:20-21` add `soft_wrap` handling so long paths stop being chopped mid-word. `runtime/diagnostics/checks.py:119-120,:127` raw Python list reprs (`['local','mcp']`) in user-facing diagnostics.
- **Repo slug as a path component:** `f"{repo_name.lower()}.json"` turns `acme/backend` into a nested path with no parent → `FileNotFoundError`. **13 files** (`chunk_store`, `document_store`, `index/providers/*`, `scanner/manifest`, `services/*_service`, `policy_store`). One shared slug-flattening helper in `core/paths.py`, adopted mechanically — two private `_slug`/`_slugify` helpers already exist in `runtime/skills/` and should collapse into it.
- **Gate:** a repo registered as `org/name` completes build → status → explain → graph without error; help text shows `[uncited]`; no raw reprs; evidence display verified against the stored bytes.

## S-R8 — `ask` answers from the compiled brain, no model required · ADR-0010 first

- **Goal:** `praxis ask "<question>"` returns real, cited content on a machine with nothing installed but praxis.
- **Why:** today it returns a dry-run stub unless Ollama is running, and it is where the bare-`praxis` REPL routes **every** non-command line — so a partner's *first* question hits a non-answer, and nothing tells them a model is required. Answering from the brain also fits the invariants better than the current design: cite-or-refuse stops being a prompt instruction and becomes the **mechanism**, and **no inference runs at all** — strictly stronger than ADR-0006's local-only rule.
- **Work:** **ADR-0010 first** — `ask` defaults to deterministic retrieval over the sealed brain; the LLM path becomes explicit opt-in (`--live`). Then retrieve matching entities/claims, rank, and return them **quoted with permalinks**, refusing plainly when the brain holds no evidence — never generated prose.
- **Reuse:** `runtime/retrieval/` (ranker, context, registry) and the topic-matching already in `commands/explain.py`; `--live` leaves today's connector path unchanged.
- **Gate:** with **no model installed**, `ask` about a topic in the brain returns cited claims with working permalinks; about an absent topic it says so and cites nothing; **zero network calls asserted by test**; `--live` still reaches the connector.

## S-R9 — Online flow I: `push` must not destroy the only copy · data-loss first

- **Goal:** the cloud round-trip is proven, and no failure mode loses a compiled brain.
- **Confirmed defect (highest severity found so far; this path has never been executed by anyone):** `services/cloud_client.py:164-172` `push()` **deletes the local brain by default** — `delete_after=True`, `shutil.rmtree(brain_dir, ignore_errors=True)` — the moment the gateway returns a `brain_hash`. It does **not** compare that hash to the local artifact, does **not** read the artifact back, and keeps **no** backup. The docstring says "on confirmed upload"; "confirmed" means only that a POST returned JSON. `pull()` *does* verify (`load_artifact(verify=True)`) — verification exists, just not before the delete. `praxis push` is **step 6 of the partner kit**.
- **Work:** verify-then-delete — compare the returned `brain_hash` against the local manifest and read the artifact back before removing anything; on any mismatch keep the local copy and fail loudly. Make keeping the local copy the safe default (deletion an explicit opt-in). Then exercise `login` → `push` → `pull` → `whoami` / `members` against the live gateway, with credential handling reviewed (`~/.praxis/credentials.json`; tokens never logged).
- **Probe before scale (gate rule 3):** one round-trip on a **throwaway** workspace, logging exactly what was sent, before any real brain is pushed.
- **Gate:** a simulated gateway returning a wrong/short hash **leaves the local brain intact** (regression test); a real push→pull round-trip reproduces a byte-identical artifact under `verify=True`; no token appears in output or logs.

### Carry-in — leftovers audited at the close of S-R8 (added 2026-07-25, founder direction)

An audit of the whole track at S-R8 close found items that **no sprint owned**. They ride S-R9 because each is small and mechanical; the alternative is that they stay orphaned indefinitely. Item 5 is in the same data-loss family as this sprint's headline defect, so it belongs here on merit rather than convenience.

1. **Finding 5 — the only audit finding assigned to no sprint** (verified reproducing at S-R8 close). `praxis skills draft` with no args prints `No cache at data\cache\ruff — run the connector fetch first.` — **`connector fetch` is not a command** — and `skills draft --help` advertises `data/cache/ruff` and `astral-sh/ruff`, leaking a hardcoded third-party repo into partner-facing help. Fix per the audit: `commands/skills.py:291` fall back to the documented path (`if docs is None and not cache.exists(): docs = Path.cwd()`), and drop `DEFAULT_CACHE`/`DEFAULT_REPO` (`:39-40`) from the option defaults so `--help` stops advertising them.
2. **Re-mark the backlog.** Findings **1, 12, 13, 14, 19, 26** are fixed *and* regression-tested (`test_no_dead_ends.py`, `test_skill_approval_identity.py`, `test_telemetry_wired.py`) but still show open — the audit claims 7 open when only finding 5 is. Mark `[CLOSED]`. S-R2 did this once already and it has drifted back, so **re-marking is part of the sprint that closes a finding, not a later cleanup.**
3. **S-R1 close-out.** CI shipped and works (6 green runs on `GowipeNo1/praxis-cli`, one per sprint commit) but has **no Done entry**, and the gate's proof-half was never executed: *revert one typing import, confirm the 3.12 job reddens, restore.* A green control that has never failed is unproven, which was the entire point of running S-R1 first.
4. **False-success residual (S-R6 class).** `config set` on an unknown key prints `✗ Error:` and **exits 0**.
5. **Empty-artifact write (S-R6 residual; findings 8/34).** `build`/`sync` still *write* a 0/0 artifact **before** the empty check. S-R6 made the aftermath non-misleading (Next-step + status ⚠) but did not gate the write — same "destroys a good artifact with a bad one" family as `push`, hence its place in this sprint.
6. **Untested prior fixes.** Findings **3/25** (`registry.py` interspersed args) and **18** (`.pushed` marker) were fixed with **no regression test** — they can silently regress.
7. **Kernel `_search_substring` carries S-R8's ubiquitous-term flaw.** Masked today because the kernel's primary path is FTS5+bm25 (IDF handles it), but the fallback scores a corpus-ubiquitous `must` equally against every claim. Port `_discriminating_terms`, or record why the fallback doesn't need it.
8. **`ask` is undocumented.** S-R8 made `ask` answer offline from the brain with cited permalinks; README and the partner kit never mention `ask` at all, so the capability is discoverable only via `--help`. Doc change → **both copies** per the track's standing rule.
9. **HUMAN-GATED — Eldrion redeploy (outward-facing, founder executes).** `Eldrion/public/docs/` has **uncommitted** S-R3 changes; the last commit there is S-R2, so eldrion.in/docs still publicly states that the telemetry opt-out *does not work* — false since S-R3. Not agent-executable; carried here so it stops being invisible.

- **Carry-in gate:** finding 5 no longer reproduces and `--help` names no third-party repo; the audit's open count equals what actually reproduces; the CI negative control has been run and observed RED then restored; `config set` on a bad key exits non-zero; a no-op `build`/`sync` writes **no** artifact over a good one; findings 3/25/18 each have a failing-without-the-fix test; `ask` documented in both doc copies. Items 3 (negative control) and 9 (redeploy) are reported honestly if not executed — **recording an honest failure is a successful sprint outcome; faking the gate is not.**

## S-R10 — Online flow II: MCP serving into a real agent

- **Goal:** the thing the product exists to do — an agent consuming certified skills over MCP — is **demonstrated, not assumed**.
- **Work:** `praxis connect` (and `--remote`) wired into a real client; verify the served brain answers with citations through the agent; confirm the **skill-read counter** increments per read — the "executions/week" number the partner kit tells partners to measure, currently the only claimed metric with no verified source; check MCP protocol compliance and behaviour when the brain is absent, stale, or unreachable.
- **Guardrail:** **never touch** `PROTOCOL_VERSION` / `BRAIN_FORMAT_VERSION` / `BRAIN_SCHEMA_VERSION` — compatibility contracts (per S-A).
- **Gate:** a real agent answers a question from a certified skill with a working permalink; the counter increments and is readable; disconnect / stale-brain / no-brain paths degrade with a clear message rather than a traceback.

## S-R12 — labelled document-corpus holdout — COMPLETE (2026-08-03), Gate MET on all five clauses, **and the single-medium limitation is LIFTED**

**Why this and not the ranker.** Three separate recorded gaps are the *same* missing
measurement: ADR-0025's clause-3 open item ("a labelled document-corpus holdout — a
labelling effort, not a computation"), the patent disclosure's §7 limitation 1a (every
precision figure is single-medium), and `positioning.md`'s admission that the document
half of the ICP "rests on one qualitative success — not on a number." **We currently
cannot quote any document-corpus precision figure at all.** This sprint produces the
first one. It is also the cheapest way to create labelled document data the
span-selection ranker will need, which is why it runs before that and not after.

- **Goal:** the first *measured* extraction precision on a **document** corpus, plus a
  second data point for S-ICP1's inversion finding.
- **Corpus:** a **public** repository with a real ADR/RFC/CONTRIBUTING-shaped `docs/`
  tree, **never tuned against** and **not praxis's own** (`docs/adr` is in-sample and
  already measured for density). Pick it and freeze it **before** any number is
  computed; record why it was picked. Public data only — the deterministic path takes no
  LLM call regardless (`CLAUDE.md` invariant 6).
- **Probe before scale:** label a bounded **20-span** sample first to validate the
  rubric, then the full set. Log what was sampled and what was dropped; no silent caps.
- **Labels:** agent-assigned in one pass with a **reason code per label**, the same
  standing as the ADR-0016 base-rate audit and the ADR-0017 convention labels —
  re-checkable by a human from the eval file alone, and **recorded as agent-assigned**
  rather than presented as a hand key.
- **Gate — five clauses:**
  1. The corpus, the labelling rubric and the sample plan are **written down before**
     any precision number is computed on that corpus even once (the S-ICP1
     pre-registration discipline — selecting a winner after seeing the data is tuning).
  2. **≥100 labelled spans** from that corpus checked in under `evals/`, each with its
     reason code, and an eval baselined RED before the measurement code exists.
  3. Extraction precision is measured **once** and recorded **whatever it says.** A low
     figure is a result, not a failure — it is the same shape as S-R11's ceiling.
  4. The consequence is carried into the filing-bound docs either way: the single-medium
     limitation is **lifted with a number** or **confirmed with a number**. No outcome
     leaves those docs unchanged.
  5. The corpus-shape density is computed on the same corpus, giving S-ICP1's inversion
     a **second** data point — one measurement is an anecdote.
- **Then:** `/faithcheck` green, commit, push.
- **Explicitly out of scope:** the span-selection ranker itself, and any change to the
  frozen extraction path. This sprint measures; it does not tune.

**What it unblocks, in order:** ADR-0025 clause 3 → the patent disclosure's §7 breadth
argument → a defensible document-corpus claim in `positioning.md` and deck slide 6 →
labelled data for the ranker (**S-N1**, which should be scoped only once this lands, so
its training set is known rather than assumed).

---

**SHIPPED `2e709ee`. The measurement, taken once on the pre-registered corpus:**

| Corpus | Medium | Precision | Density |
|---|---|---|---|
| `astral-sh/ruff` (tuned on) | threads | 0.750 | 0.0806 |
| **`kubernetes/community` (held out)** | **documents** | **0.5250** *(0.3583 pre-fix)* | **0.0164** |
| `pallets/flask` (held out) | threads | 0.058 | 0.0345 |
| `expressjs/express` (held out) | threads | 0.0 | 0.0533 |

**The result: documents are not the weak medium we could not previously rule out.**
0.525 is ~9× the weakest thread corpus and about seven-tenths of the tuned-on one — after the
hard-wrap fix below; 0.358 before it. Measured with
the **same extractor and a rubric copied verbatim** from
`tests/test_conversation_precision.py` — changing the rubric would have made the
comparison to flask meaningless, which was the entire point. The document half of the
ICP now rests on a number instead of one qualitative success. Carried into disclosure
§7 limitation 1a, `positioning.md` (two places), `plan.md` item 4, and deck slides 6,
10 and 11 — **slide 10 had been asking iTNT to fund exactly this work**, so that ask is
replaced rather than left stale.

**The sharper finding, and it is stronger evidence than S-ICP1 could produce.** The
corpus with the **second-highest precision** of the four (0.358) has the **second-lowest
density** (0.0164) — *below* flask (0.0345 / precision 0.058) and express (0.0533 /
precision 0.0), both of which it beats by a wide margin. S-ICP1 showed density is not a
precision proxy using a narrow express-vs-flask gap; this shows it **across media with a
wide gap**, and confirms the inversion on an **external** document corpus rather than
only on our own ADRs. Pinned as
`test_density_ranks_this_corpus_below_every_thread_corpus_it_outperforms`.

**Limits that travel with it.** (1) **One document corpus is a data point, not a
medium** — no medium-wide claim may be made from it, and the deck says so. (2) The
stride sample **concentrates on a few dense convention documents** (`api-conventions.md`
16 rows, `api_changes.md` 13 of 120), so it is not a uniform sample of the corpus. (3)
Labels are **agent-assigned** in one pass with a reason code per row — the ADR-0016 /
ADR-0017 standing, re-checkable from the eval file, not a hand key. (4) A recurring
label class worth knowing: many kept spans are **truncated mid-rule** by paragraph
chunking, and those were labelled 0 when the rule was unrecoverable from the span
alone — a real extraction weakness on documents that the precision figure already
absorbs.

**Not done, deliberately:** ADR-0025's clause-3 open item is now answerable, but
**amending an accepted ADR is a founder call** (the S-IN1b precedent with ADR-0017).

**FOLLOW-UP SHIPPED `c178572` — the truncation defect was fixed before the ranker, on a
founder call, and it was the right order.** Limit (4) above turned out to be a **medium**
bug rather than a document one, and **my first diagnosis ("paragraph chunking") was
wrong** — the chunk held the whole sentence; `_extract_spans` iterated
`text.splitlines()` and emitted the subject-less half. Markdown wraps at ~80 columns,
GitHub comments do not, which is why no thread corpus ever surfaced it. **ADR-0001 shaped
the fix:** wrapped lines may not be *joined* (the joined text is not in the chunk), so
`_prose_blocks` returns block offsets and the caller **slices the original text**,
newline included. **The eval caught a regression in the first attempt** — merged list
items blew past `MAX_LEN` and dropped ruff recall to 0.889 — fixed by treating a
list-item opener as a boundary. **Document precision 0.3583 → 0.5250**, thread corpora
unmoved, faithfulness 38/38. **Consequence for S-N1:** the cheapest precision lever was
structural and is now spent; the ranker must beat **0.525 documents / 0.750 ruff**.


## S-ICP1 — onboarding corpus-shape pre-check — COMPLETE (2026-08-01), Gate MET

**Shipped as `src/praxis/eval/corpus_shape.py` + `praxis precheck <cache>`** (`f026454`). The
Gate was restated verbatim before any code and all four clauses are met.

**The signal, pre-registered before it was ever computed: normative-rationale density** — the
fraction of a corpus's authored turns holding at least one sentence that carries *both* a
deontic marker *and* a rationale connective. Justified from the definition of the register
rather than from the corpora: the ADR shape is a standing rule joined to the reason for it; a
rule with no reason is a bare assertion, a reason with no rule is narration. Casual discussion
carries both ingredients separately and abundantly, which is exactly why span-level lexical
rules cannot separate the registers (S-R11 / A2) — so the *conjunction* is a new axis, not the
failed filter re-run at corpus scale. `providers/conversation.py` scores markers, process verbs
and team subjects and imposes no rationale requirement anywhere. The marker vocabulary and the
markdown/sentence handling are **imported** from the extractor rather than copied, so there is
one definition of "marker" and no drift; the connective list was authored from general English
causal / purposive / contrastive constructions and frozen before measurement.

**Measured — the first and only computation of the frozen signal, no tuning, every thread of
each cache, nothing sampled and nothing dropped:**

| Corpus | turns | coupled | density | measured extraction precision |
|---|---|---|---|---|
| `astral-sh/ruff` | 992 | 80 | **0.0806** | 0.750 |
| `expressjs/express` | 1762 | 94 | **0.0533** | 0.0 |
| `pallets/flask` | 261 | 9 | **0.0345** | 0.058 |

Gate clause 2 met: ruff ranks above both. The boundary shipped in the code is **ruff's own
measured density**, not a midpoint — a midpoint would be a threshold fitted to three points,
whereas "at or above the one corpus we measured to work" is a reference point. Knife-edge by
construction, in the safe direction, since the cost of a warning is a sentence a partner reads.

**Three limits travel with it, each recorded rather than discovered later.**

1. **The signal does not order the two out-of-ICP corpora by precision.** express scores
   *above* flask (0.0533 vs 0.0345) while its measured precision is *lower* (0.0 vs 0.058).
   The Gate asks for in-ICP above out-of-ICP, which holds; it does not ask for — and this does
   not deliver — a ranking that tracks precision. **Density is not a proxy for precision and no
   material may present it as one.** Pinned by
   `test_signal_does_not_order_the_out_of_region_corpora_by_precision`, whose docstring says so,
   on the S-IN3c precedent: if it ever flips, someone reads the docstring before claiming the
   signal improved.
2. **Three labelled corpora are the whole evidence base**, and the flask cache is a fifth the
   size of the other two (8 threads against 40). This is a **hypothesis about corpus shape, not
   a proven predictor**, and no separation figure may be quoted as an accuracy — enforced by
   `test_material_states_hypothesis_and_quotes_no_accuracy`, which fails if the rendered output
   ever contains an accuracy claim.
3. ~~**The pre-check is a command run at onboarding, not a warning emitted by `build`.**~~
   **CLOSED same day on founder ask (`a71de96`) — `build` now warns.** `compile_source` gained
   an optional `on_chunks` callback (a callback, not a third return value, because eight call
   sites unpack it as a 2-tuple; inside `compile_source` rather than a second `source.ingest`
   in the caller, because ingest parses the whole corpus and doing it twice for one ratio is
   not a trade worth making). Warns, never refuses: the brain still builds, exit stays 0, the
   warning carries the hypothesis caveat and points at `praxis precheck`. Verified by hand —
   ruff builds silently, flask builds *and* warns, both exit 0.
4. **THE SIGNAL IS THREAD-SPECIFIC — it inverts off the connector it was baselined on.**
   *(This replaces an earlier guess that said coarser chunking would inflate density and cause
   missed warnings, fixable by re-baselining per connector. Both halves were wrong; the
   correction is recorded rather than the guess quietly deleted.)* Asked to re-baseline per
   connector (`00adad9`), two findings: **(a) there is nothing to anchor a reference to** — no
   connector but `cache` has a corpus with *measured* extraction precision, and a reference
   without a measured anchor is an invention; **(b) probing the one corpus that is in-ICP a
   priori rather than by measurement, the signal INVERTS.** praxis's own `docs/adr` — 26 ADRs,
   the literal shape ADR-0025 names — scores **0.0119**, below flask (0.0345) and express
   (0.0533), **lowest of everything measured**. Not a granularity artifact: the ADR corpus is
   *finer*-chunked than ruff (217 vs 361 median chars). **Why:** the signal measures
   rule-and-reason coupling *within one sentence*, and an ADR separates them across sections
   (`## Decision` / `## Context`) that `--docs` chunks apart — the format that best embodies
   rule-plus-reason is the one that destroys the coupling, while a GitHub comment writes "we
   should X because Y" in one breath. **So the property is conversational normative prose, not
   normative prose as such.** Consequence is a **narrowing, not a fix**: the check runs only on
   `--cache`, and on any other source `build` states that it did not run and why (silence would
   read as a pass). Verified live *before* the fix: `build --docs` on an ADR-shaped
   `CONTRIBUTING.md` warned that it reads as casual discussion — **a false alarm on the best
   possible input, worse than none, because it teaches a partner the warning means nothing.**
   The signal stays frozen; re-normalising it to make ADRs score higher would be fitting to the
   corpus that just surprised us. **A real per-connector baseline needs a labelled holdout per
   connector — a labelling effort, not a computation.** That is the upgrade path.

**Warns, never refuses (ADR-0025 §4)** — exit 0 on the in-region *and* out-of-region paths,
verified by hand on the real CLI, not only through `CliRunner`. **That hand-run earned its
keep:** `✓`/`⚠`/`→`/`…` do not exist in cp1252, so on a legacy Windows console the command
raised `UnicodeEncodeError` and exited 1 — a command that did its work and then reported
failure, which would have turned this very warning into a refusal. `CliRunner` captures as
UTF-8 and never saw it. Root-caused rather than patched locally: the guard is one block in
`src/praxis/app.py`, where every command's output already routes, which **also lifts the same
pre-existing latent crash off `build`, `update` and `verify`**.

Evals: `tests/test_corpus_shape.py` baselined **RED at collection**
(`ModuleNotFoundError: praxis.eval.corpus_shape`) before a line of implementation existed →
**10/10**. Suite **572 pass / 5 skip** (was 562/5); faithcheck **38/38, zero skips,
`test_invariant_holds_on_real_ruff_data` RUN**.

**The kill criterion did not fire** — it was stated before the run and is recorded here as
*not* invoked: a candidate signal did separate the three measured corpora, so the pre-check
ships as a computed score rather than as founder-reviewed guidance.

### Original sprint definition (kept for the record)

**Why it exists.** The founder resolved `docs/GAPS.md` §10 P1 by narrowing the ICP rather
than building the span-selection ranker. A narrowing that lives only in positioning is a
slogan: a partner whose conventions exist as casual discussion still gets **0.058** precision
and nothing tells them. That is the failure mode this repo treats as worst — something
reporting success for work it did not do (S-R6's whole thesis). This sprint is the mechanism
that makes ADR-0025 true.

**Read the correction in ADR-0025 before designing anything.** The narrowing was requested as
"structured-**docs** repos" and the evidence does not support that framing. **All three
measured corpora are GitHub issue/PR threads** — `data/cache/{ruff,flask,express}` each hold
`threads/` and nothing else, and both labeled holdouts cite only `/issues/` and `/pull/`
URLs. ruff scored 0.750 *on threads*. The variable is the **register** of the prose
(ADR/RFC-shaped normative rationale vs casual discussion), not the document format or the
connector. **The obvious pre-check is therefore already falsified**: "does this repo have a
`docs/` directory" passes all three and predicts nothing. Any sprint that ships that signal
has not read its own evidence.

**Eval-first, and the eval already exists.** Three corpora with directly measured precision —
ruff 0.750, flask 0.058, express 0.0 — are the whole validation set, cached locally. A
candidate signal must be computable from what is observable *before* extraction runs and must
rank ruff above both others. Baseline that ordering as a regression test before implementing
any scorer.

**Gate:**
1. A candidate corpus-shape signal is specified, justified without reference to the three
   specific corpora (the standing anti-eval-gaming rule), and baselined as a RED test.
2. It ranks `ruff` above `flask` and `express`. A signal that cannot is reported as a failed
   probe, not tuned until it passes.
3. Onboarding surfaces the result as a **warning, not a refusal** — ADR-0025 §4. A partner may
   knowingly proceed; what is unacceptable is proceeding uninformed.
4. Any material describing the pre-check states that **three points is a hypothesis, not a
   proven predictor**, and quotes no separation figure as an accuracy.

**Kill criterion, stated before it runs.** If no candidate signal separates the three measured
corpora, the pre-check ships as founder-reviewed onboarding *guidance* — a documented question
the founder asks a prospect — rather than a computed score. That is a legitimate outcome and
gets recorded as a negative result under S-R11's precedent, not quietly dropped.

**Explicitly out of scope:** the span-selection ranker (that is the research programme
ADR-0025 defers, not this sprint), and any re-tuning of the lexical filter (A2 established
the ceiling; ADR-0025 accepts it).

---

## S-R11 — cross-repo extraction precision: the escalation rung (OPTIONAL, founder-gated) — CLOSED 2026-07-27

**Closed via the Gate's honest-failure escape clause — see `SHARED_TASK_NOTES.md`.** The "one escalation rung left" this sprint names below (a correlation-aware LabelModel) turned out to already exist: `src/praxis/eval/label_model.py` (committed `7cb19b6`, 2026-07-24 — one day before this sprint definition was written) implements exactly that triplet/correlation-aware estimator and already answered the question with a validated, regression-guarded negative result (LORO-covers on ruff, confidently wrong on flask/express) — and its own reasoning rules out Snorkel too (base-rate collapse, not conditional-independence, is the failure mode). Re-verified this session: `tests/test_label_model.py` + `tests/test_label_model_repos.py` 8/8 pass on all three repo caches. No new code was written; nothing was reopened.

- **Status of the prior work — read this first.** Track A is **fully closed**: A1 (measured the gap), A2 (4 general reject classes, validated zero-recall-cost on both holdouts), A3 (built a third labeled holdout on `expressjs/express`) all landed 2026-07-24. This sprint is **not** neglected work being picked up late; it is a **deliberately deferred escalation** whose deferral notes say: *"remains open but out of scope for any track currently defined; pick it up only if a future session explicitly wants to chase cross-repo precision higher."* Opening this sprint **is** that explicit decision, and it should be made knowingly.
- **The measured residual (not a bug — a ceiling).** After A2's general reject classes, cross-repo precision on **casual-discussion** repos sits at ~**0.06** (flask) and ~**0.0** (express), against ruff's ~0.60–0.75. A2/A3 established that **lexical reject rules cannot close this** — the remaining false positives are inseparable by surface form. The extractor works on **structured governance prose** (ADR / CONTRIBUTING / handbook shapes) and does not work on casual issue-thread chatter. That is a corpus-shape limit, not a tuning shortfall.
- **Consequence to carry into onboarding (still live).** A1's verdict — do not onboard a partner on this filter alone — remains the safe reading **for casual-discussion corpora**. The founder-as-first-client instance of S-C succeeded precisely because it ran on `eldrion-architecture`'s real ADRs, the shape the extractor handles. Partner corpus shape is therefore an onboarding *pre-check*, not an afterthought.
- **The one escalation rung left:** a **correlation-aware LabelModel** (sklearn — already installed, no new dep). A1 proved the cheap unlabeled estimator cannot substitute: `agreement.py` estimated ~0.45 against a true ~0.09, over-estimating **5–9×**, because its conditional-independence assumption is violated (the three detectors' errors are correlated — the exact failure its own docstring flagged). Snorkel (Apache-2.0) is the next rung above that if LF correlation modelling proves insufficient.
- **Scope honesty (why this is optional at all).** `CLAUDE.md` states extraction quality is explicitly **not** the moat and commoditizes. Spending a sprint here is justified only if a real partner's corpus is casual-discussion-shaped; if partners arrive with docs/ADRs, this work buys nothing the product needs. **Check the partner's corpus shape before opening this sprint.**
- **Gate (if opened):** cross-repo precision materially above the ~0.06 ceiling on the flask/express holdouts with **recall 1.0 preserved** on all labeled positives and **no ruff regression**; improvements must come from mechanisms justifiable without reference to the specific labeled spans (the standing anti-eval-gaming rule); the agent-proposed flask labels either founder-certified or still wired to no gate; and an honest "the deterministic path cannot clear this, here is the model-backed rung" is an acceptable outcome.

---

## S-K track — connectors: more of a company's real knowledge, certifiable (opened 2026-07-27)

**Why now.** S-R closed the demo-readiness/audit track end to end (S-R1–S-R11). Connector breadth is the next real gap: a competitive scan (`okaditya84/Company-Brain`, 2026-07-27) showed a comparable project shipping four OAuth connectors; more importantly, customer discovery (2026-07-25, Person 2) named a **specific, real** gap none of Praxis's five existing connectors touch. Sequence below is deliberately ICP-driven (50–500 person engineering org, tech leads/architects, per `positioning.md`) rather than matching a competitor's list feature-for-feature — extraction breadth is not the moat (`CLAUDE.md`), certifiable coverage of what the ICP actually has is.

### S-K1 — Code-archaeology connector (no ADR — same trust boundary as `local_docs.py`)

- **Goal:** mine a repo's *own source* for tribal knowledge no existing connector reaches — the rationale trapped in comments, dead code, and naming, not prose docs.
- **Why:** customer-discovery finding (2026-07-25, Person 2): "tribal knowledge lives partly IN CODE (variable names, commented-out code, unused endpoints, why a resource was provisioned)." Already named as a "next connector" in `application_answers.md`, explicitly not claimed as built.
- **Work:** `src/praxis/connectors/code_archaeology.py`, mirroring `local_docs.py`'s pure-ingest shape — `ingest(repo_path, workspace, repo) -> (documents, chunks)`, no network, no third-party LLM. Reuse tree-sitter (already a dep, `code` extra) for accurate comment/dead-code boundary detection rather than regex line-scanning. Mine: (a) explanatory comment text adjacent to `TODO`/`FIXME`/`HACK`/`XXX`/`WARNING`/`NOTE` markers — the rationale sentence, not the marker itself; (b) commented-out code blocks **paired with an adjacent explanatory comment** (bare commented code with no rationale is noise — skip it, no silent lowering of the bar); (c) explicitly exclude module/function docstrings — already covered by existing doc extraction, would double-count. Faithfulness rides the same rail as every other connector: a claim is a verbatim substring of the mined comment text, ADR-0001 applies unchanged, no new exception.
- **Eval-first gate:** a hand-labeled holdout of real "why this exists" comments across a few repos, baselined RED before implementation; recall on that labeled set; precision held to the existing extractor's bar (no lowering the honesty threshold to hit a number); zero fabricated claims (faithcheck green, same as always).

### S-K2 — Generalize ADR-0011 into a provider-agnostic OAuth core — COMPLETE 2026-07-27

**Gate met.** `src/praxis/connectors/oauth_core.py` + `tests/test_oauth_core.py` (29 pass / 2 documented Windows-platform skips); every ADR-0011 eval runs twice, once per provider profile (Google and Atlassian). Security-reviewer pass done: 1 HIGH + 2 MEDIUM + 2 LOW, all fixed with regression tests before merge. ADR-0011 amended with a *Generalization* section recording what shipped, the Atlassian no-revocation-endpoint fact, and the Windows file-mode ceiling. **Not done, honestly:** no live consent-screen flow against Google or Atlassian — that needs a registered public client id and a human at a browser, so the token endpoint under test is a local stdlib fake that verifies the S256 challenge server-side. It proves our client speaks the protocol; it does not prove a real provider accepts our registration. Human-gated, carried to S-K3.



- **Goal:** one audited OAuth implementation reused by every OAuth-requiring connector below, not four copies.
- **Work:** promote ADR-0011's Google-specific design (PKCE, local loopback, stdlib-only, `~/.praxis/<provider>.json` mode 600) into `connectors/oauth_core.py`, parameterized by provider (`authorize_url`, `token_url`, `scopes`, `client_id`). Amend ADR-0011 to record the generalization.
- **Gate:** ADR-0011's existing eval-first list (PKCE round-trip, state-CSRF check, loopback bind/replay guards, file-mode 600, revocation, zero-Google-data-to-cloud) re-run against the generalized core with a second provider's endpoints substituted — proves it's actually provider-agnostic, not Google-shaped with extra parameters. Security-reviewer pass required before merge (per ADR-0007's own precedent for anything auth-shaped).

### S-K3 — Confluence / Notion connector — COMPLETE 2026-07-30, Gate MET on redaction, NARROWED on "a real space"

**Shipped as `src/praxis/connectors/confluence.py`** (fetch/ingest split like `github_threads`, redact-before-chunk like `slack_export`, `language="conversation"` so ADR-0001 rides the shared extractor), plus **`praxis auth login|whoami|logout --provider <name>`** (`commands/auth.py` — ADR-0011 §6's deferred CLI, closed) and **`praxis confluence fetch <SPACE>`**. One registry row (`--confluence` on `build`/`skills draft`, ADR-0020 attestation kind, digest set), so S-P2's surface test passes over it by construction. **Permalinks come from the API's own `_links.webui` joined onto the site url the token's `accessible-resources` reported — never a user-typed flag** — and a cache with no site url yields no url rather than a fabricated one. **Gate clause 1 is narrowed and the narrowing is the honest part:** no registered Atlassian public client id exists, so no live consent screen has run; the round-trip is driven end to end against a local stdlib fake serving Atlassian's documented v2 payload shapes. Security-reviewer pass: 1 HIGH (page id → filename, no traversal guard) + 2 MEDIUM + 1 LOW, all verified against the code and fixed with a regression test each before merge. Detail: `SHARED_TASK_NOTES.md`.

- **Why first among the OAuth-requiring connectors:** highest-signal for the stated ICP — engineering wikis are where ADR-shaped prose actually lives, the shape the extractor is already tuned for (per S-R11's own finding: structured governance prose, not casual chat).
- **Work:** built on S-K2's OAuth core; ingest half follows the `slack_export.py`/`local_docs.py` pattern (redact-before-chunk, permalink per chunk, `language="conversation"`).
- **Gate:** a real Confluence-or-Notion space round-trips to certified-skill-eligible claims with working permalinks; redaction verified before persistence (same bar as `slack_export.py`'s PII gate).

### S-K4 — Live Slack app (replaces export-ZIP-only) — COMPLETE (2026-07-30), Gate MET, NARROWED on "live workspace"

**Shipped as `fetch_workspace` / `read_team_domain` in `connectors/slack_export.py` + `praxis slack fetch` + `docs/connectors/slack-app.md`** (`c0bb30a`). The parity clause forced the design rather than being checked after it: **there is one ingest path, not two** — the live fetch converts Slack Web API payloads into the documented export layout and the unchanged S7 `ingest` compiles it, so parity is structural and no second copy of the redaction rule exists to drift. Load-bearing detail: `conversations.history` returns **newest-first** while an export is oldest-first, and chunk index (hence claim id) follows message order, so history is re-sorted before it is written — pinned as its own test. Stdlib `urllib`+`zipfile`, no `slack_sdk`. Token from `SLACK_TOKEN` env only, and **deliberately no `--api-base` flag** — that is the host the bot token is sent to. Refusals rather than silence: Slack answers **200** with `{"ok": false}`, which read as success yields a silently empty brain, so it raises; a non-slug channel name is refused before any ZIP entry is written (it becomes an archive path); responses are bounded. No new `sources.py` row was needed — `--slack` already takes the ZIP, which is the point.

**Gate MET on all three clauses, with the first narrowed the same way S-K2/S-K3 narrowed theirs: no real workspace has been fetched.** The fetch half is driven end to end against a local stdlib fake serving Slack's documented Web API response shapes; that proves the client reads the documented layout, not that a registered app installed by a workspace owner returns exactly it. **No material may say live Slack ingest is *exercised* — only *implemented and tested against documented payload shapes*.** Two further limits travel with it, recorded rather than discovered later: **public channels only** (by scope choice — no `groups:*`/`im:*`/`files:read`/admin scopes requested), and **threaded replies are not fetched** (`conversations.replies` is a per-thread call, not made), so on a threaded channel the live ZIP is a *subset* of a manual export — parity holds on what is fetched, not on everything Slack holds.

Evals: `tests/test_slack_live.py` baselined **RED 9 failed / 1 passed** (the single pass was the pre-existing no-cloud-import guard — the regression floor, named as such, not counted as a win) → **10/10**. Suite **474 pass / 5 skip** (was 464/5); faithcheck **38/38, zero skips, `test_invariant_holds_on_real_ruff_data` RUN**.

- **Why:** `slack_export.py`'s own docstring already defers this — "the network fetch half (a Slack API app + consent/DPA flow) is deferred." Closing it removes a manual-export step for every future partner.
- **Gate:** live workspace ingest matches export-ZIP ingest byte-for-byte on the same channel (parity test), consent/DPA flow documented, redaction unchanged.

### S-K5 — Jira / Linear — COMPLETE (2026-07-31), Gate MET, NARROWED on "a real project" and on Linear

**Shipped as `src/praxis/connectors/jira.py` + `praxis jira fetch` + one `sources.SOURCES` row** (`862c8fe`). **This sprint shipped no Gate line of its own** — the section carried only a *Why* — so the S-K track's standing gate was adopted verbatim from S-K3 and adapted to the source: *"a real Jira-or-Linear project round-trips to certified-skill-eligible claims with working permalinks; redaction verified before persistence (same bar as `slack_export.py`'s PII gate)."* That substitution is recorded rather than silently invented.

**Jira, not Linear — a deliberate narrowing, not an oversight.** Jira reuses `oauth_core.ATLASSIAN`, the same `api.atlassian.com` host, the same accessible-resources site resolution and the same `praxis auth login --provider atlassian` (reuse ladder); Linear carries the same class of content but needs a new OAuth provider profile *and* a GraphQL client. **Linear is not implemented and no material may say it is.** Load-bearing details: a ticket's rationale lives in the thread, so **comments are fetched per issue** (`/issue/{key}/comment`, paginated) rather than read off the search's inline `comment` field, which Jira caps — reading only that would silently drop the tail of every long thread; each comment is its own chunk with its own `?focusedCommentId=` permalink. Issue order is by key *number*, not filename string (`ENG-9` before `ENG-10`), because chunk index and hence claim id follow issue order — the same ordering trap S-K4 pinned for Slack. Descriptions arrive as ADF (a JSON node tree) and are flattened by a stdlib walk, no Jira SDK. `redact()` runs before any chunk, document, or checksum.

**Gate MET, narrowed exactly the way S-K2/S-K3/S-K4 narrowed theirs: no real Jira site has been touched.** The fetch half is driven end to end against a local stdlib fake serving Jira Cloud's documented v3 shapes (accessible-resources, `project/search`, `search/jql`, issue comments). That proves the client reads the documented payload layout; it does **not** prove a registered Atlassian app accepts our OAuth registration — still no public client id, still a human-at-a-consent-screen item. **No material may say Jira ingest is *exercised* — only *implemented and tested against documented payload shapes*.**

Evals: `tests/test_jira_connector.py` baselined **RED** (collection error — no module) → **20/20**. Suite **526 pass / 5 skip**; faithcheck **38/38, zero skips, `test_invariant_holds_on_real_ruff_data` RUN**.

- **Why:** decisions embedded in tickets — a real source, lower priority than S-K3 because it's structured metadata (title/description/comments) rather than long-form prose; smaller expected yield per connector-hour.

### S-K6 — Drive / Gmail — build only if a design partner asks

- **Deliberately last.** Matches the competitor's list, but not Praxis's stated ICP (`positioning.md`'s wedge is an engineering org already on Cursor/Copilot — conventions don't live in email). **Scope honesty gate, same shape as S-R11's:** check whether an actual partner's knowledge lives here before opening this sprint; if none has asked, this buys nothing the product currently needs.

---

## S-P track — product-ready: one core, everything reachable (opened 2026-07-27)

**Why now.** Exploring the multiplayer direction against the code surfaced a structural blocker sitting in front of every remaining sprint. `praxis` and `praxis-cli` are **copy-forked, not shared**: `brain/artifact.py`, `brain/mcp_server.py`, `cloud/client.py` and `skill_distiller.py` exist twice with real divergence, both packages declare a console script named `praxis` (installing both collides), and neither imports the other. **That fork has already shipped a bug.** S-R8's `ask` honesty fix landed in praxis-cli only, and the cloud gateway serves *the kernel's* copy — `src/praxis/brain/mcp_server.py:305` joins compiler-composed `human_readable` strings into an "answer" with no corpus-DF filter, where praxis-cli's `runtime/brain/mcp_server.py` has `_discriminating_terms()`. That is the recorded 2026-07-26 demo blocker (`ask` answered instead of refusing, rendering a README marketing line under predicate `prohibits`), root-caused. S-K3–S-K5 add three more connectors: across a fork that is three features written twice, or three features that drift the same way. **Unifying is the cheapest path to feature velocity, not a detour from it** — which is why this track precedes the rest of S-K rather than following it. Order: S-P1 → S-P2 → S-K3.

### S-P1 — one core: praxis-cli depends on praxis (ADR-0012 + ADR-0013 first) — COMPLETE 2026-07-27, two gate clauses BLOCKED on the founder

**Shipped as ADR-0013 + ADR-0014** (the numbers below were taken the same day by ADR-0012, single contact email). All four duplicated modules now exist in one place; praxis-cli takes the core as a dependency; a clean-venv install resolves it with exactly one `praxis` console script. **Two clauses could not be closed by an agent and are recorded honestly rather than forced green:** the 3.10–3.14 matrix needs a `PRAXIS_CORE_TOKEN` repo secret (both repos are private, so CI must check out the sibling), and the *deployed*-gateway checks need a production deploy. Both seam bugs are verified against a real local HTTP gateway (`tests/test_gateway_seam.py`). Detail + the PyPI name collision that forced the `praxis-core` distribution rename: `SHARED_TASK_NOTES.md`.

- **Goal:** one shared core, no duplicated module, one console script — so every sprint after this is written once instead of twice.
- **ADRs first (gate rule 5).** **ADR-0012 — single shared core:** praxis is the compiler + server + shared core and becomes a library (drops its `praxis = praxis.main:run` console script; the gateway runs as `python -m praxis.cloud.gateway`), praxis-cli is the client surface and takes it as a dependency, published to the same private index so the dependency resolves for a real install. Proprietary, no LICENSE, unchanged. **ADR-0013 — session state lives outside the seal:** amends ADR-0003's boundary — a sealed artifact is immutable by definition, so mutable conversation state never belonged inside `brain_dir`.
- **Work — the reconciliation direction is the substance, and getting it backwards silently un-ships shipped work.** `brain/mcp_server.py` and `cloud/client.py` take **the CLI's behaviour into the kernel** (the CLI carries `_discriminating_terms()`, the refusal path and the honest render; and S-R9's read-back-before-delete) — merging in that direction *is* the `ask` fix, and it lands in the copy the gateway actually serves. `brain/artifact.py` keeps the kernel as canonical, with any CLI-only delta folded in explicitly rather than by overwrite. `skill_distiller.py` is reported byte-identical at 507 lines — verify parity before deleting either. **Sessions are unavoidably in scope:** `brain/sessions.py:31` writes `.sessions/` *inside* `brain_dir` while `artifact.py:79` excludes only `manifest.json` and `.git/` from the hash, so the first `session.create` makes the next `praxis mcp` start raise `BrainError`, and `artifact.py:126`'s stale-file GC deletes every session on `praxis build`; move `_sessions_dir` off `brain_dir` and make `_save_session` atomic with the lock + `os.replace` pattern already in `cloud/store.py:AuthStore` rather than writing a second one. Check the sibling caller: `sessions.session_context` has its own scoring loop and will not inherit the DF filter unless pointed at the same helper.
- **Eval-first gate:** before deleting anything, run praxis-cli's honesty suites (`test_ask_honesty.py`, `test_no_fabricated_numbers.py`, `test_faithfulness.py`, `test_evidence_integrity.py`) **against the kernel's modules**. They fail today, and that RED is the merge's acceptance criterion — green means the kernel inherited the fixes rather than the CLI losing them. Plus a RED-first `session.create` → `load_artifact(verify=True)`, which raises today.
- **Gate:** a **clean-venv install** of praxis-cli resolves praxis and `praxis --help` works with exactly one `praxis` console script on PATH (this is the real gate — a passing suite does not prove it); the four duplicated modules exist in one place only; praxis-cli's honesty suites green against the kernel's modules; a session survives `praxis build` and `praxis mcp` starts clean after session writes; the previously-fabricating query **refuses** over the deployed gateway and a session write survives a gateway restart (200, not `BrainError`) — both bugs only appear at the seam, so a local suite alone does not close this; both suites green (kernel 341/5, cli 1201/3) across praxis-cli's 3.10–3.14 matrix; faithcheck green with `test_invariant_holds_on_real_ruff_data` RUN.

### S-P2 — shipped means reachable — COMPLETE 2026-07-30, Gate MET (all three clauses)

**Shipped as `praxis.connectors.sources`** — one registry row per ingest connector, doubling as the CLI option name, the ADR-0020 attestation `source.kind`, and the digest file set. `build` / `skills draft` gained `--slack` and `--code`; `build`/`verify`/`attestation` dropped their per-kind `if/elif` chains, so a new connector is reachable *and* recomputable by adding a row. The `mcp --remote` clause resolved by **deleting** the kernel's stale copy of `services/connect_service.py` + `contracts/connect_contract.py` — a fifth client-surface fork S-P1 missed, whose only kernel caller was its own test and which was the sole emitter of the phantom flag. Slack's third ingest argument is a permalink domain, not a repo label, so it comes from `--team-domain` and is recorded as `attestation.source.link` (otherwise `--recompute` cannot reproduce a link-bearing build, and reusing the label there would have fabricated archive URLs). Gate test: `tests/test_connector_surface.py` (RED 3/4 first, the phantom flag self-named). Detail: `SHARED_TASK_NOTES.md`.

- **Goal:** nothing ships in the package that a user cannot invoke.
- **Why:** `slack_export.py` and `code_archaeology.py` (S-K1) ship with no CLI entry point, so a capability the notes record as delivered is unreachable in the product. Separately, `services/connect_service.py` writes an MCP entry invoking `praxis mcp --remote` — an option `commands/mcp.py` does not accept, i.e. wiring that would fail if reached.
- **Work:** entry points for `slack_export` and `code_archaeology` on the CLI side, routing the way `fetch` and `compile_repo_docs` already reach `dispatch`/`local_docs`. The kernel's unreachable client commands are resolved by S-P1's split, not reimplemented — client surface lives in praxis-cli. Either wire `mcp --remote` or delete the `connect_service` branch that emits it; no third option. **Explicitly not in scope:** ADR-0011 §6's `praxis <provider> login/logout/whoami`, which S-K2 deliberately deferred to S-K3, the first connector that needs it.
- **Gate:** every ingest connector in the package is invocable from the CLI; no command writes config referencing a flag that does not exist; a regression test enumerates `praxis.connectors.*` and fails if a connector is added without an entry point (same shape as praxis-cli's `test_registry_command_surface.py`) — extended to `oauth_core`'s providers in S-K3, once the auth command exists.

---

## S-M track — multiplayer: the shared act, accountable and revocable (opened 2026-07-27)

**Why now.** `positioning.md` argues *governed* multiplayer — "a rule your teammate approved, steering your agent" — and the serving layer backs it: owner writes, members read, GitHub identity, tested four ways in `tests/test_gateway_auth.py`. Two features that claim implies are missing, and both are things a partner's security review asks for before a pitch does. Runs after S-P2 so each is written once. **Deliberately not in this track:** live co-presence in the YC-RFS sense. `positioning.md` and `application_form_2026_fall.md` already state ours is asynchronous and "closer to git than to a shared cursor"; that answer stays exactly as written until S-M3 ships, per S-R2's rule against a claim outrunning the code.

### S-M1 — the audit trail's missing half: who executed — COMPLETE (2026-07-31), Gate MET

All three clauses hold. `skill_reads.jsonl` rows now carry `actor`; over the
gateway that is the authenticated session `sub`, so two members of one workspace
are distinguishable in one log (asserted end-to-end through a real two-session
gateway, not a stub). `praxis skills chain` joins the two halves that were built
a sprint apart — the ADR-0023 transparency log and the execution log — and
prints, from one command: **executed by → certified skill → the source line it
cites → approving human.** An execution of a skill with no recorded
certification is shown with an empty approver list rather than dropped: that
absence is the audit finding. On the client, `praxis mcp` serves as the logged-in
profile and `status` breaks executions down per actor. Commits `83f66d1`
(kernel) + praxis-cli `cc6779b`; evals `tests/test_execution_identity.py`
baselined RED, now 8/8; suite 540 pass / 5 skip; praxis-cli 1213 pass / 3 skip;
faithcheck 38/38, real-ruff invariant RUN. **No new ADR** — the sprint's own
Boundary line scopes this inside ADR-0008 (local-only, nothing outbound) and
ADR-0009 (the identity already stamped on an approval); nothing new was decided.

**Three limits travel with it.** (1) **Attribution is as strong as the identity
behind it, which is exactly S-X5's recorded limit** — locally the actor is
`PRAXIS_IDENTITY` or the local profile name, so one operator can execute as any
name; on the gateway it is a verified GitHub session `sub`, which is the only
place attribution is actually authenticated. No material may call the local
execution log non-repudiable. (2) **Pre-S-M1 rows have no actor and never will**
— they read as `unattributed`, and any "who used what" number spanning them
undercounts. (3) The identity deliberately does **not** reach the ADR-0008
telemetry counters, which still record no identities at all — so the per-actor
view exists only on the machine (or the customer's own workspace) that produced
it, and there is no aggregate anywhere.

- **Goal:** close the chain the moat claims — "executed action → certified skill → source line → approving human".
- **Why:** S-R4 shipped the approver end. The executor end does not exist — `skill_reads.jsonl` records `{skill, at}` and nothing more, and telemetry has no per-user field — so "every certification upgrades every teammate's agent" is currently unmeasurable.
- **Work:** stamp the identity that already exists rather than building a second one — `UserIdentity.device_id`/name from `identity_service.py` locally, the authenticated session `sub` on the gateway; per-actor breakdown in `status`'s executions summary.
- **Boundary (frozen invariant + ADR-0008):** local file and the customer's own gateway workspace only. Nothing outbound. This must not become telemetry.
- **Gate:** in a two-member workspace the log distinguishes A's execution from B's; a skill certified by A and executed by B yields a complete four-link chain readable from one command; ADR-0008's no-network assertion still green.

### S-M2 — membership you can see and revoke — COMPLETE (2026-07-31), Gate MET

All four clauses hold, tested the four ways `test_gateway_auth.py` tests `add`.
`AuthStore` gained `list_members` / `remove_member`; the gateway gained
**GET /workspace/members** (owner-only) and **DELETE /workspace/members**, both
session-mode only — shared-token mode has no identities to enumerate. A removed
member's very next `/pull` and `/mcp` are 403 **without any session flush**,
because `can_read` re-reads the store per request and nothing is baked into the
signed token. A *member* is 403 on both list and remove: read access is not
administrative access. Ownership is now checked **before** the login lookup, so
a non-owner can no longer make the gateway call GitHub on their behalf — that
reorder fixes the pre-existing `add` path too. Client: `praxis members list` /
`members remove`. Commits `14d5341` (kernel) + praxis-cli `070954d`; evals
`tests/test_gateway_membership.py` baselined RED 4/4, now 4/4; suite 554 pass /
5 skip; faithcheck 38/38, real-ruff invariant RUN. **No new ADR** — ADR-0007
already scopes workspace authz; nothing new was decided.

**Security-reviewer pass (required by this sprint's Work line): no CRITICAL or
HIGH.** Its two lower findings are applied — the client now percent-encodes
`workspace_id` in the query, and `AuthStore`'s docstring is corrected: it called
the gateway "single-threaded" when it is `ThreadingHTTPServer`. **The limit that
travels with it:** the read-modify-write of `members.json` is thread-safe but
**not cross-process atomic** — run two gateway instances against one shared
store and a concurrent `add` can resurrect a member a concurrent `remove` just
dropped. That is exactly the "removed member keeps access" outcome, reachable
only by the owner's own concurrent calls, and it is now a `ponytail:` note with
an upgrade trigger (first multi-instance deployment → file lock or a store with
real compare-and-set), not silent debt. **Second limit:** removal revokes
*authorization*, not what the member already pulled — a brain they pulled while
a member stays on their disk, and nothing here reaches back for it.

- **Goal:** access that can be granted can also be enumerated and withdrawn.
- **Why:** `praxis members add` exists; there is no `list` and no `remove`. `AuthStore` already holds `members.json` and `revoked.json` — the storage exists, the surface does not. For a governance product, granting access you cannot see or revoke is the first thing a partner security review finds.
- **Work:** `GET /workspace/members` and a remove path on the gateway, owner-only via the same authz check as `_add_member`; `praxis members list` / `members remove` on the client. Security-reviewer pass before merge, per ADR-0007's precedent for anything auth-shaped.
- **Gate:** owner lists members; a removed member's next `/pull` and `/mcp` return 403; a non-owner can neither list nor remove; tested the four ways `tests/test_gateway_auth.py` already tests `add`.

### S-M3 — live co-presence: attach to a running session (OPTIONAL, founder-gated)

- **Scope honesty gate, same shape as S-R11's and S-K6's:** probe the design partner before opening — do two people ever need to steer one agent run? The RFS asked for this; no user has. If none has asked, close it honestly the way S-R11 was closed and leave the positioning answer as written.
- **If it opens,** the delta is small because S-P1 built the primitive: identity-partitioned, atomically-appended sessions. The remaining work is a second member attaching to a session they did not create, tailing it, and appending an attributed redirect.

---

## S-G track — compiler resolution hardening, borrowed from codebase-memory-mcp (opened 2026-07-28; second donor added 2026-08-05)

**Why now.** S10 shipped the ported ast `SourceCompiler` with an honestly-recorded ceiling: "calls edges are name-based (0.9 confidence, no scope resolution)." The kernel's own [tree_sitter.py](../src/praxis/compiler/providers/tree_sitter.py) has the same gap — every `contains`/`imports` claim carries a flat `confidence=0.9`, whether the import is a resolved in-repo path or an unresolvable external package. A local clone of `codebase-memory-mcp` (MIT; architecture cataloged in `docs/reference/codebase-memory-mcp-borrowable-patterns.md`) showed three concrete, zero-new-dependency fixes for exactly this — plus the one idea in that doc that isn't about extraction precision at all: git-diff-scoped incremental compilation, which is a direct answer to gate rule 3 (probe before scale) and ADR-0006 (compilation is local/deterministic). Scope: kernel only (`src/praxis/compiler/`), reuse ladder throughout — nothing here adds a dependency.

### S-G1 — Graded-confidence resolution + resolved-vs-external imports — COMPLETE (2026-07-30)

- **Goal:** replace `tree_sitter.py`'s flat `confidence=0.9` and its raw-text `imports` claim with a graded resolution strategy that distinguishes an in-repo resolved import from an unresolvable external one.
- **Work:** a small resolution step modeled on `cbm_registry_resolve`'s strategy chain (import-map exact match → same-module → fuzzy short-name), tagging each claim with `metadata["resolution_strategy"]` and a confidence banded by strategy instead of a constant. Split relative-vs-bare specifiers the way `cbm_pipeline_resolve_relative_import` does: `./`, `../`, single-dot-prefixed imports normalize to an in-repo path claim; bare specifiers (`lodash`, `django`, `github.com/foo/bar`) stay external/unresolved, tagged as such rather than carrying the same confidence as a resolved claim.
- **Reuse:** `tree_sitter.py`'s existing node walk (no new dependency); `evidence.py`'s ID scheme unchanged.
- **Eval-first gate:** a labeled holdout of real imports/calls across already-cached repos (resolved-internal / external / ambiguous), baselined RED before the strategy chain lands.
- **Gate:** holdout precision on the "resolved" bucket matches a hand audit; every claim carries a real (non-constant) confidence tied to its strategy; faithfulness unchanged (object still verbatim substring of evidence); suite green. Commit.

### S-G2 — Package-manifest resolution for bare imports — COMPLETE (2026-07-30), Gate MET

Shipped as `src/praxis/compiler/extractors/package_map.py` + a `package_map=` argument on
`resolve_import` / `TreeSitterCompiler` / `build_default_registry(repo_root=)`. New
`package-manifest` band at 0.90, between `relative-path` (0.95) and `external` (0.50).
tree-sitter claims also gained `metadata["evidence_url"]`, read from the chunk's own
permalink — the Gate's "working evidence permalink" clause had no way to hold without it,
since the provider previously emitted none. Commit `cf4062b`; detail in `SHARED_TASK_NOTES.md`.

**The probe is the story.** A first pass trusted any nested manifest and produced 44 names on
the donor tree — including clones of `express`, `axios`, `supabase-js`, `fastapi` under a
benchmark fixture dir, each declaring its upstream name. A file importing the *dependency*
`express` would have resolved at 0.90 to a benchmark fixture: precisely the wrong-at-high-
confidence failure S-G1 exists to prevent. A nested manifest is now trusted only when a root
workspace file of its own ecosystem declares it (npm `workspaces`, Cargo `[workspace] members`,
`[tool.uv.workspace] members`, `go.work use`), and nested git checkouts are skipped outright.
Donor tree: 44 → 3 names, 24.8s → 0.06s. **The honest consequence: eldrion-os is not a
workspace monorepo, so S-G1's 34/150 external bucket shrinks by zero rows there** — the
capability is real and tested on a workspace monorepo fixture, and no material may claim a
measured shrink on the donor corpus.

- **Goal:** a bare import like `@myorg/pkg` or an unqualified internal package resolves to an in-repo module when a manifest says so, instead of defaulting into S-G1's external bucket.
- **Why second:** directly shrinks S-G1's "external" bucket — in a monorepo most bare specifiers ARE internal, just not relatively-pathed.
- **Work:** a manifest scan (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml` — whichever the target repo actually uses) building a specifier → resolved-module map, consulted before a bare import falls to "external." Modeled on `pass_pkgmap.c`'s approach; stdlib `json`/`tomllib` only.
- **Gate:** on a repo with an internal package split across manifest-declared modules, a previously-external claim resolves internally with a working evidence permalink; `/faithcheck` green. Commit.

### S-G3 — Git-diff-scoped incremental compilation — COMPLETE (2026-07-30), Gate MET

Both clauses hold against real `git init` checkouts, never a stubbed diff.
`praxis.compiler.incremental` asks git which paths a prior compilation still
covers — `cached ∩ tracked − changed_since(cached_commit)` — and `compile_source`
replays those paths' cached rows instead of re-running `compile_chunk`. A no-op
recompile makes **zero** `compile_chunk` calls; a single-file diff re-extracts
only that file's chunks and yields claims identical to a full rebuild, row for
row **and in order** (order matters: `skills draft` clusters on claim sequence,
not only on the sorted rows `write_artifact` emits). Stdlib `subprocess` over
git's own plumbing output — no libgit2/GitPython. Commit `2671274`; evals
`tests/test_incremental_compile.py` baselined RED 9/15, now 15/15; suite
464 pass / 5 skip; faithcheck 38/38, real-ruff invariant RUN.

**The probe found the ceiling, and it is corpus-shaped.** On a clean fully-tracked
checkout (a `git clone` of praxis, `--docs`): 62/62 paths reusable, 2429/2429
chunks skipped, **0.83s → 0.19s, 78% saved**, identical ids. On the live praxis
worktree the same run reuses only **60 of 170** paths — 110 are untracked (a
nested `.claude/worktrees/…` checkout the docs connector walks into, plus dirty
files), and untracked paths are never reusable because `git diff` is silent
about them. **And the default `praxis build` corpus is `data/cache/ruff`, which
is gitignored — diff-scoping cannot apply to the default path at all.** It
applies to `--docs` / `--code`, i.e. sources whose path is a git worktree. No
material may claim a measured speedup on the default build.

**Stated ceiling, not implied away:** this skips *extraction*, not *ingest* —
`source.ingest` still walks and chunks the whole corpus, because the connector
protocol has no per-file entry point. Adding one is the upgrade path when
walking dominates; it was not taken here (YAGNI).

- **Goal:** `praxis build` recompiles only the chunks a git diff actually touched, instead of reprocessing every chunk on every run.
- **Why highest leverage:** the one idea in the borrowable-patterns doc that isn't extraction-precision — a real cost/perf fix that's exactly what gate rule 3 and ADR-0006 already ask for. Their `pass_gitdiff.c` does this with zero new dependency: pure parsing of `git diff --name-status` / `--unified=0` output, no libgit2/GitPython.
- **Work:** a diff-parsing helper (`subprocess` + regex, stdlib-only — reuse-ladder rung 5) mapping changed files + line ranges to affected chunks; `compiler.py` skips recompiling chunks outside that set when a prior compilation exists for the same commit range.
- **Probe before scale:** prove it on one real repo cache first — log exactly which chunks were skipped vs. recompiled, no silent caps.
- **Gate:** a no-op recompile (no git changes) does zero extraction work; a single-file diff recompiles only that file's chunks and produces byte-identical claims to a full rebuild; `/faithcheck` green. Commit.

**Deferred, not sprint-worthy yet (YAGNI).** Structured skip/error reporting (skipped vs. partially-parsed vs. failed), per-file memoization during resolution, and a pipeline index lock are all real ideas in the borrowable-patterns doc, but none earn a sprint until the compiler is slow enough or concurrent enough to need them — revisit if S-G3's diff-scoping still isn't fast enough, or if a background watcher gets built alongside on-demand `build`.

### Second donor: NanoNets/Graft (added 2026-08-05)

`@nanonets/graft` 0.8.2 was already installed in this environment as a coding-agent context tool
(it is what wrote `graft/` and the five hook entries in `.claude/settings.json`). Reading its source
(`git clone --depth 1 https://github.com/NanoNets/Graft`, ~11k lines TypeScript) turned up two
algorithms worth porting and one worth shelving. **License: MIT, verified in the repo's own
`LICENSE` — rule 8's "verify the license file in the actual repo" clause is satisfied at survey;
the `SHARED_TASK_NOTES.md` adoption record lands when S-G4 commits, not before.**

**What is NOT borrowable, recorded so it is not re-surveyed.** Its two-pass LLM summarization
(`src/ai/*`, ~450 LOC) is barred twice over: invariant 6 forbids outbound LLM calls on partner
data, and invariant 1 forbids generated prose from ever being a claim, since a synthesized
summary has no verbatim substring in any evidence chunk. Its tree-sitter tier (`src/graph/extract.ts`)
ships 3 grammars against our 10. Its incremental re-extraction (`fingerprint.ts`, `extract-cache.ts`)
is S-G3, already shipped. Its agent wiring, MCP server, and markdown-node emission are product
surface, not compiler.

### S-G4 — Call-edge resolution: the band S-G1 never reached

**The gap, stated exactly.** S-G1 existed to replace flat unearned confidence with strategy-banded
confidence, and it did that for `imports` — but only for imports. Call edges were left where S10
found them: [source.py:147](../src/praxis/compiler/providers/source.py:147) emits `calls` claims at a
flat `confidence=0.9`, name-based, no scope resolution, exactly the constant S-G1 was written to
eliminate. And [tree_sitter.py](../src/praxis/compiler/providers/tree_sitter.py) emits **no** `calls`
claims at all, so every non-Python language in the kernel has zero call edges. `resolution.py` (87
lines) is imports-only; there is no call-resolution code in `extractors/` to grade.

- **Goal:** a `calls` claim carries a confidence earned by how its target was resolved, on the same banded model S-G1 established for imports — and a call whose target cannot be resolved unambiguously is dropped rather than wired to the wrong symbol.
- **Work:** port `src/graph/resolve.ts`'s `resolveEdges` (260 LOC TS → ~150 LOC Python, stdlib dict work, no new dependency — reuse-ladder rung 5). Four pieces, in order of how much each earns its place:
  1. **Same-file-first name resolution.** A match within the defining file is certain; a *unique* match across files is a name-shadowing risk; several matches are ambiguous and get dropped. Maps onto `STRATEGY_CONFIDENCE` as new bands (`call-same-file` / `call-unique-global`), not onto a new confidence vocabulary.
  2. **Typed member calls.** `recvType.method` resolved against an owner-qualified method index, walking the `extends` chain breadth-first, depth ≤ 3, cycle-guarded. Their three-way return (`resolved` / `ambiguous` / `null`) is the part worth copying verbatim in spirit: *found nothing* (caller may fall back) and *found several* (stop, never guess past it) are different answers.
  3. **Builtin-container blacklist.** `Map`/`Set`/`Array`/`dict`/`list`/`str`/`tuple` — a typed member call on one of these must never fall through to the bare-name path, or `deg.set(...)` wires itself to whatever repo class happens to own a `.set` method. This is the piece that is cheap to skip and expensive to omit.
  4. **Go module resolution** via `go.mod` (longest module-path prefix wins, deterministic representative file for a package dir). Lowest priority — take it only if the corpus has Go.
- **Do NOT take their import half.** `resolveImport` handles relative paths and Go only; our [package_map.py](../src/praxis/compiler/extractors/package_map.py) (S-G2, 177 LOC, manifest-declared bare specifiers with the nested-manifest trust gate the probe forced) has no counterpart there and is strictly stronger. `resolve_import` stays as-is.
- **Why the discipline transfers.** Their stated rule — "ambiguous cross-file matches are dropped rather than guessed, so we never wire an edge to the wrong symbol" — is the edge-level restatement of fail-closed faithfulness. We are borrowing a posture we already hold, which is why the port is small.
- **Eval-first gate:** a labeled holdout of real call sites across already-cached repos (same-file / unique-global / ambiguous / unresolvable), baselined RED before any resolution code lands. The ambiguous and unresolvable buckets are the ones that matter: the pass condition is that they are *dropped*, not that they are resolved.
- **Probe before scale:** run the resolver on one cached repo first and log the four-way split — how many call sites resolved same-file, how many by unique global name, how many dropped ambiguous, how many unresolvable. No silent caps. Their own graph on this repo carries 2721 `calls` edges of which **1222 (~20%) are `inferred`**, i.e. unique-name guesses; if our split lands anywhere near that ratio, the honest consequence is that a fifth of our call edges are shadowing-vulnerable and no material may cite call-edge precision without saying so.
- **Gate:** every `calls` claim carries a non-constant confidence tied to a named resolution strategy (the flat 0.9 at `source.py:147` is gone); an ambiguous call site produces no claim rather than a wrong one; non-Python calls edges exist where the grammar supports them, or their absence is recorded as a stated ceiling rather than implied away; faithfulness unchanged (object still a verbatim substring of evidence); `/faithcheck` green; suite green. Commit.

### S-G5 — Graph-rank re-ranking for `ask` — serving-side, outside this track's original charter

**Flagged explicitly:** S-G is a *compiler* track. This sprint is serving-side and belongs to the
track only because it shares the donor. Sequence it after S-G4 or split it out — but do not let it
smuggle serving work into a compile-side gate.

**The gap.** Brain search is purely lexical today: SQLite FTS5 `ORDER BY bm25(claims_fts)`
([mcp_server.py:354](../src/praxis/brain/mcp_server.py:354)) with a raw term-count fallback
([:367](../src/praxis/brain/mcp_server.py:367)). No graph signal participates in ranking, even
though the artifact already carries `relationships` as a first-class contract that
`write_artifact` seals alongside the claims.

- **Goal:** a claim that is *wired into* the cluster of the query outranks a claim that merely shares a word with it, without introducing embeddings, a vector store, or any model call.
- **Work:** port `src/ask/graphrank.ts` (113 LOC, of which ~60 is arithmetic) — personalized PageRank / random-walk-with-restart over the relationship graph, seeded by the existing bm25 scores. α = 0.25 restart, 25 power iterations, undirected walk, dangling mass pooled once per iteration rather than redistributed per node. Their framing is the right one: **lexical proposes, graph disposes.**
- **Why it fits the invariants rather than straining them:** deterministic, zero-cost, zero outbound calls, no index to keep warm — it runs inside ADR-0006's local/deterministic boundary instead of against it, and it changes ranking *order* only, never membership, so the corpus-filter honesty boundary at [mcp_server.py:340](../src/praxis/brain/mcp_server.py:340) is untouched.
- **The one real design decision, not a porting decision:** graft walks *code symbols*; our graph is *claims, entities, and relationships*. Which relationship types belong in the walk set has to be decided deliberately — a `contains` edge and a `supersedes` edge do not carry the same "these are about the same thing" signal, and getting this wrong degrades ranking quietly rather than loudly.
- **Eval-first gate:** a labeled query holdout where the right answer is known to be lexically weaker than a keyword-colliding distractor (their motivating case is a window "overlay" widget outranking a scroll-"overlay" config — ours will be governance-flavored). Baselined RED: bm25 alone must demonstrably rank the distractor higher before the walk lands, or the sprint has no measured problem to solve and should not run.
- **Gate:** on the holdout, graph-rank moves the correct claim above the collision distractor; ranking is byte-deterministic across runs (same brain → same order, since a served brain is hash-sealed and an unstable ranking would be indefensible); no claim enters or leaves the result set that bm25 did not already admit; latency on the real brain is measured and reported, not asserted; `/faithcheck` green. Commit.

**Shelved, with the reason (not YAGNI — calibration).** `src/ask/fuse.ts` (260 LOC) does
reciprocal-rank fusion across scopes, because raw scores from different corpora are not
comparable and the largest sub-project otherwise sets the score scale for everyone. That problem
is structurally ours — `write_artifact` takes `repositories: List[RepositorySource]`, so a brain
already spans repos — but it does not bite until a partner brain actually spans several repos of
materially unequal size. The blocking reason is not effort: the file is built on hand-tuned
constants (`STRONG_FLOOR = 0.1`, `HIGH_FLOOR = 0.5`, `PARTICIPATION_RATIO = 0.25`, `RRF_K = 60`)
calibrated against *their* fixtures. Importing those numbers would be importing unearned
constants, which is exactly what the honesty gate exists to catch. Open this only when a real
multi-repo brain exists to re-calibrate against.

---

## S-N track — span-selection ranker: the research programme (opened 2026-08-05)

**Why this track exists as two sprints, not one.** S-R12 was recorded as producing "the
labelled data the ranker needs, which is why it runs first." A count of what it actually
left on disk, taken 2026-08-05 when `/sprint N1` was called, says that is not true at the
size a ranker needs:

| File (`evals/`) | Rows | `label=1` | `holdout=True` | Provenance |
|---|---|---|---|---|
| `document_precision_k8s_holdout.json` | 120 | 63 | 24 | agent-assigned, one pass |
| `conversation_precision_holdout.json` (ruff) | 30 | 9 | 6 | *(none recorded)* |
| `conversation_precision_flask_holdout.json` | 44 | 2 | 8 | agent-proposed, **pending founder certification** |
| `conversation_precision_express_holdout.json` | 35 | 5 | 7 | agent-proposed, **pending founder certification** |
| **Total** | **229** | **79** | **45** | — |

**63 of the 79 positives are one corpus.** The three thread corpora contribute 16 positives
across 109 rows; flask contributes 2. Two of the four files are uncertified by the repo's
own `label_provenance` field.

**The evaluation side is the harder blocker, and it is arithmetic.** A binomial confidence
half-width is `1.96·√(p(1−p)/n)`. At the recorded document baseline `p = 0.525` on the
current `n = 45` holdout that is **±14.6 points**. A ranker cannot be said to beat 0.525
when the measurement cannot see anything smaller than a 15-point move. Resolving a 5-point
improvement needs `n ≈ 384`; 3 points needs `n ≈ 1067`. **S-N1 is therefore gated on a
holdout roughly an order of magnitude larger than the one that exists**, and running it
first would produce a number that cannot be defended — in the one place it must be, since
**DPIIT deep-tech Part B and TNDTSP Stage B are both waiting on this result.**

### S-N0 — labelled span corpus at defensible scale + certification — COMPLETE (2026-08-05), Gate MET on four clauses, **NARROWED on certification and on scale**

**Shipped as `src/praxis/eval/label_corpus.py` + `evals/span_ranker_split.json` + `tests/test_label_corpus.py`** (16 evals, baselined RED at a collection error — no module — then green). Suite 610 → **626 pass / 5 skip**; faithfulness **38/38**, real-ruff invariant RUN.

**What the Gate got.** The holdout target is *derived*: `n = ceil(z²·p(1−p)/w²)` at the recorded tolerance `w = 0.05` and a deliberately conservative `p = 0.5` (maximal variance, so the target cannot shrink because a baseline landed off 0.5) → **385 rows per medium**. Every row now carries `label_provenance`. The train/holdout split is pinned and committed. The positives skew is recorded as a number.

**The split is hashed, not shuffled, and that is the load-bearing design choice.** A row's side is `sha256(url + span) % 1000 < 200` — a pure function of the row's own identity. Appending rows later therefore never moves a row already measured on, which an index- or RNG-based split silently does the moment the file grows. Since S-N0's entire purpose is that this corpus must grow, a split that reshuffles on growth would invalidate every number S-N1 later reports. `test_split_membership_is_stable_when_the_corpus_grows` pins the property.

**NARROWED, clause 3 — certification did not happen, exactly as the Gate pre-authorized.** `flask` and `express` still read `label_provenance: "agent-proposed, pending founder certification"`. Certification is a founder act by definition; an agent session cannot perform it, and self-certifying would be the failure this corpus exists to prevent. **7 of the 79 positives in the corpus sit behind an uncertified label.**

**NARROWED, clause 1 — the target is derived but nowhere near reached, and the gap is the honest headline.** No silent caps:

| Medium | Holdout rows | Target | Short by | Half-width at p=0.5 |
|---|---|---|---|---|
| documents | 24 | 385 | **361** | ±0.200 |
| ruff | 6 | 385 | **379** | ±0.400 |
| flask | 8 | 385 | **377** | ±0.346 |
| express | 7 | 385 | **378** | ±0.370 |

**The sprint deliberately did not close that gap by labelling 1,500 more rows itself.** Doing so would have multiplied the agent-assigned label count by an order of magnitude while leaving provenance exactly as weak — trading a recorded shortfall for an unrecorded one. S-N0 ships the instrument and the shortfall; closing it needs certified labelling, which is clause 3's blocker, not a volume problem.

**THE PROBE IS THE REAL FINDING — the rubric is under-specified, and consistently in one direction.** An independent blind relabel of 24 rows (every 5th of the k8s corpus, corpus order), applying the written rubric at `tests/test_document_precision.py:36-39` **without sight of the stored label or reason**: raw agreement **0.875** (21/24), Cohen's **κ = 0.753** — "substantial", not "almost perfect". All three disagreements ran the *same way*: the independent pass said `1`, the stored label said `0`. Every stored reason invoked a criterion **the written rubric does not state** — *"unresolved referent"* (rows 0, 5) and *"an example illustrating a rule, not the rule"* (row 15). Two consequences, both load-bearing:

1. **The rubric must be amended before labelling scales**, or independent labellers drift at exactly these three shapes — and a 385-row pass at κ=0.75 bakes that drift into the number S-N1 reports.
2. **The recorded 0.5250 is conservative, not inflated.** Because the stored labels are *stricter* than the rubric as written, a labeller following the rubric literally scores the corpus higher. The document-precision figure quoted in the patent disclosure, `positioning.md`, `plan.md` and deck slides 6/10/11 is therefore not at risk of being an overclaim — the error, if any, runs the safe way. **This was not known before this probe and is not a result S-R12 could have produced.**

`PROBE_AGREEMENT`, `PROBE_KAPPA` and the three disagreement ids are pinned in the eval so a later rubric amendment has a number to move rather than a memory to argue with.

### S-N0 — original scope (kept for the record)

- **Goal:** a labelled span corpus large enough that the smallest improvement worth claiming exceeds its own confidence interval, with every label's provenance recorded and the uncertified files certified.
- **Why it runs before the ranker:** not sequencing preference — S-N1's Gate is unmeasurable without it (see the arithmetic above).
- **Work:**
  1. **Extend the holdouts** toward `n ≈ 400` per measured medium (thread and document), sized from the CI formula rather than a round number. If the founder decides a 5-point resolution is finer than needed, the target moves with the stated tolerance — but the target must be *derived*, and the derivation recorded next to it.
  2. **Certify flask and express.** Both carry `label_provenance: "agent-proposed, pending founder certification"`. Certification is a founder act by definition; the sprint prepares the review, it does not self-certify.
  3. **Record provenance on ruff.** `conversation_precision_holdout.json` has no `label_provenance` field at all — the oldest holdout is the one with the least traceable labels.
  4. **Fix the positives imbalance.** Sample to correct 63-of-79 positives coming from a single corpus, or record the skew as a stated limit that travels with every number the ranker later quotes. Do not silently leave it.
  5. **Split train/holdout before any ranker sees a row**, and pin the split — a ranker tuned against rows it later reports on is the exact failure the honesty gate exists to catch.
- **Probe before scale:** label one bounded batch first and measure agreement against the existing labels on the overlap. If an independent pass disagrees materially with the agent-assigned rows already checked in, **that disagreement is the finding** and it invalidates the baselines those rows produced — report it rather than labelling past it.
- **Gate:** holdout size per medium is derived from a recorded tolerance, not chosen; every row carries `label_provenance`; flask and express are founder-certified or the sprint closes NARROWED saying they are not; the train/holdout split is pinned and committed before S-N1 opens; the positives skew is corrected or recorded; `/faithcheck` green. Commit.

### S-N1 — span-selection ranker — BLOCKED on S-N0 (do not open first)

- **The bar, already measured and pre-registered:** the ranker must beat **0.525 documents / 0.750 ruff** ([the hard-wrap follow-up's recorded consequence](#), `c178572`). `PRE_HARDWRAP_FIX_PRECISION` keeps the pre-fix figure in the test so any gain stays auditable rather than asserted.
- **The constraint that must be written into the Gate, not discovered later.** ADR-0001 survives a ranker **only if the ranker selects among candidate spans and never generates one.** A selector keeps every claim `object` a verbatim substring of its evidence chunk by construction; a generator breaks the frozen invariant on its first output. This is a design constraint on the sprint, not a review note.
- **Founder call required before it opens — learned vs. deterministic.** ADR-0006 says compilation is local and deterministic by default. A trained ranker with frozen weights shipped as part of the artifact can satisfy that reading — inference is local, deterministic, zero outbound calls — but it is a genuine interpretation of the invariant and it is the founder's to make, the same way ADR-0025 clause 3 and the ADR-0017 amendment were.
- **The honesty hazard, stated up front.** The labels are agent-assigned. Training on agent-assigned labels and then quoting held-out precision to a government reviewer amplifies a limit S-R12 already recorded. Whatever number this sprint produces must carry that provenance in the same sentence, in every downstream document.
- **Gate:** *(to be finalized when S-N0's split is pinned)* — held-out precision beats 0.525 documents / 0.750 ruff by more than the holdout's own confidence half-width; the ranker is a selector and faithfulness is unchanged (38/38); the reported figure names its label provenance; no row in the reported holdout was seen during tuning; `/faithcheck` green. Commit.

---

## S-IN track — India deep-tech track: incorporation, provisional patent, DPIIT (opened 2026-07-30, ADR-0019)

Founder-directed reversal of the original Year-2 sequencing: this track runs now, in
parallel with and currently senior to the YC push. Document/legal-prep sprints — each
ends where founder or attorney action begins, not agent-executable past that point.
Honesty gate throughout: no deep-tech status, patent grant, or DPIIT recognition is
claimed as fact until the relevant authority (IMB, patent office) actually grants it
(`CLAUDE.md` invariant 3, ADR-0019).

### S-IN1 — Provisional patent technical disclosure (draft only) — COMPLETE (2026-07-30)

- **Goal:** a patent-attorney-ready technical disclosure describing the mechanism
  already shipped and tested — verbatim-bound claim extraction (ADR-0001), cryptographic
  artifact sealing (ADR-0003), named-human certification (ADR-0009) — framed around
  concrete technical effects (Section 3(k)/CRI Guidelines 2025: reduced verification
  overhead, tamper-evident hash sealing, deterministic fail-closed behavior), not
  algorithms or business methods in isolation.
- **Work:** draft the disclosure from the real, measured numbers already in this repo
  (extraction precision/recall, faithfulness suite results, hash-verification behavior)
  — no invented benchmarks, no citing another paper's numbers as this system's own.
  Explicitly exclude the unbuilt zk-MCP/DORA/SS-ZKR/neuro-symbolic pieces; they have no
  shipped mechanism to disclose yet.
- **Gate:** disclosure draft complete, every technical claim traceable to a file/test in
  this repo. **Ends here** — filing (Form 1/Form 2/Form 18A) is a founder+attorney action
  outside agent scope.

### S-IN2 — DPIIT Recognised Startup + deep-tech application prep — COMPLETE (2026-08-01), Gate MET, **and attribute (iv) does not hold**

- **Goal:** application materials for ordinary DPIIT recognition (low bar, met today)
  and, separately, the deep-tech sub-category application (needs IMB-legible evidence
  of R&D intensity, novel IP, and technical uncertainty).
- **Work:** compile the evidence the deep-tech application needs from what's real: the
  ADR-0015–0018 probe results (once run), the faithfulness invariant, the cross-repo
  precision ceiling finding (S-R11 — a genuine negative research result, which is exactly
  the "unresolved technical uncertainty" signal DPIIT looks for). Draft, do not submit.
- **Gate:** application draft complete with every claim sourced to this repo or a probe
  result. **Ends here** — submission is a founder action; incorporation (S-IN's
  prerequisite for any application) is a founder/legal action outside agent scope.

Shipped in `dc882af`: `docs/itnt/dpiit_application.md` (Part A ordinary recognition,
Part B the Deep Tech sub-category) and `tests/test_dpiit_traceability.py`, baselined RED
— 9 failing on the missing draft — before a word of it was written.

**Written against the primary source, not a summary.** DPIIT Gazette Notification
**G.S.R. 108(E) dated 4 February 2026** (F. No. P-38015/19/2025-STARTUP INDIA), fetched
from `dpiit.gov.in` and read directly. It **supersedes G.S.R. 127(E) of 19 February
2019** and defines a `'Deep Tech Startup'` for the first time, so a draft written to the
2019 rules would answer the wrong criteria. Two structural facts the draft turns on:
Deep Tech is a **sub-category** of Startup (para 1(n): the attributes are required *"in
addition to"* para 1(a)), so it is **one** application at `nsws.gov.in`, not two; and the
ordinary caps of ten years / ₹200 crore become **twenty years / ₹300 crore** for a
recognised Deep Tech Startup.

**The Gate's demand is enforced mechanically.** `test_every_quoted_figure_occurs_in_the_file_that_pins_it`
holds a figure→source table and fails if a number the draft quotes is absent from the
file named as its source: `0.786`/`0.733` → `tests/test_mcp_policy_filter.py`,
`0.700`/`0.875` → `tests/test_ast_rule.py`, `0.058`/`0.778` →
`tests/test_conversation_precision.py`, `190505`/`0.8664` →
`evals/mcp_policy_base_rate.json`, `565.95`/`3178496`/`1106640` →
`evals/zkvm_probe_result.json`. Alongside it: every backticked path must exist, every
named test must be collected by pytest, all four notified attributes must carry an
explicit verdict, and none of the unheld-status phrases may appear. The pre-existing
`docs/itnt` scan in `tests/test_disclosure_traceability.py` covers the new file for free.

**The honest finding — attribute (iv) does not hold, and it is not a drafting problem.**
Para 1(n) is a conjunctive list. Limb (iv) asks for *"extended development timelines,
long gestation periods, **high capital and infrastructure requirements**, and carrying
large technical or scientific uncertainty."* The uncertainty half is the strongest
evidence this project has — **three of four pre-registered probes failed their own
gates** (ADR-0016 Phase 0, ADR-0017 clause 3, ADR-0015's kill criterion), plus the
S-R11 precision ceiling and S-ICP1's inversion. The capital-and-infrastructure half is
simply false: a single-founder software project whose heaviest experiment, the zkVM
proving run, completed on a 12-core workstation. Recorded as **Does not hold**, pinned
by `test_the_weakest_attribute_is_stated_not_glossed` so no later edit can soften it,
and the founder decision it forces is stated rather than buried: **file Part A now**
(met today, and the prerequisite for the patent startup fee schedule and the iTNT
track), and file Part B once a held-out ranker result produces a real
timeline-and-uncertainty story. Attributes (i), (ii) and (iii) are recorded as
**Partially holds**, each with which half fails — (ii) because revenue and funding are
both ₹0, so the R&D *percentage* the limb asks for is undefined rather than high.

**Second limit, outside our control.** Para 1(n)'s second proviso defers the deep-tech
determination to *"such framework, parameters, and guidelines as may be issued by the
Department"*, and para 2(i)(c) defers the deep-tech document list to *"documents and
information as may be specified in the online application portal."* **Neither was
locatable on 2026-08-01.** Part B is therefore drafted to the four notified attributes
themselves and instructs a re-check for published guidelines before submitting — if they
exist by then, they govern, not this draft.

**Part 1 was already on disk** (`docs/itnt/registration_answers.md`, the iTNT portal
form, 2026-07-28); this sprint is the "part 2" the bridge has been carrying, and its
verified values (team size 1, zero customers, **zero confirmed users**) are reused rather
than restated.

#### S-IN1b — Disclosure integrity + Section 3(k) posture — COMPLETE (2026-07-31), Gate MET

Opened by founder call this session; had no Gate line of its own, so one was stated
before implementation and is recorded here as the Gate it was held to: **(1)** §9 makes
no claim of non-implementation for a mechanism that has code, and the traceability suite
enforces it; **(2)** every number traces to the file that pins it; **(3)** the Section
3(k) framing is present and rests only on Tier-1 shipped mechanisms; **(4)** the Kenesis
overclaim and the stale figures are corrected in filing-bound docs; **(5)** faithcheck
green.

Shipped in `668852c`. Four evals baselined RED first in
`tests/test_disclosure_traceability.py` (8/8 green now, was 4/4). **The defect:** S-IN1
wrote §9 on 2026-07-30 saying the four Tier-2 probes had no implementation anywhere —
true that day, false within twenty-four hours once S-IN3a–d ran. Four of five bullets now
have shipped code. §9 rewritten to name each probe's path, its measured outcome, and that
**three of the four failed their own pre-registered gates**. New §8a draws the intended
claim to the three-stage interlock (containment gate → hash binding → recompute-on-load)
as a technical effect rather than a program's output, and bars every §9 mechanism from the
claim set.

**Corrections, each traced to the code:** flask precision **0.091 → 0.058**
(`tests/test_conversation_precision.py:157`, 2 real among 34 kept spans — *no recorded
measurement supports 0.091*); 1,495 tests → 558 kernel + 1,213 client; 10 ADRs → 24; and
the design partner is no longer called onboarded anywhere — praxis was sent 2026-07-28,
usage was never confirmed, and a government form draft claimed otherwise.

**Limit that travels with it:** the new check scopes to `docs/patent`, `docs/itnt`,
`docs/yc`. **ADR-0017 still cites 0.091 in its historical text** — amending an accepted
ADR is a founder call, so it was left and recorded rather than rewritten.

### S-IN3 — Accelerate ADR-0015–0018 probes (now evidence, not just research)

- **Goal:** run the four bounded probes already scoped in ADR-0015/0016/0017/0018 — their
  results are now load-bearing for S-IN1/S-IN2, not optional. Scope is **unchanged** from
  those ADRs: Phase 0 threat-model questions, one structural rule class, one zkVM
  function, FIDO2 signing — no bundle, no cryptography commitment beyond what each ADR
  already authorizes.
- **Work:** run each probe's eval-first gate as already written in its ADR. A probe that
  fails is still a usable result (a documented negative finding is real DPIIT evidence,
  per S-R11's precedent) — do not quietly drop a failed probe from the record.
- **Gate:** each probe's own eval gate, as written in ADR-0015/0016/0017/0018 — no gate
  is loosened because the result is now wanted for a filing.

#### S-IN3b — ADR-0016 Phase 0 — COMPLETE (2026-07-30), Gate MET, **Phase 0 failed**

Shipped in `49436dc`: `evals/mcp_policy_payloads.json` (15 known-bad + 15 known-good MCP
tool-call payloads, ground truth labeled by threat rather than by detectability, each with
its rationale), `src/praxis/brain/policy_filter.py` (credential/PII patterns reused from
`connectors.redact` per the reuse ladder, plus path-allowlist, sensitive-filename,
`..`-escape and payload-size rules), and `tests/test_mcp_policy_filter.py` — baselined RED
on `ModuleNotFoundError` before the filter existed.

**Measured:** `tp=11 fp=3 tn=12 fn=4` → **precision 0.786, recall 0.733**, pinned as
regression floors. All three ADR-0016 gate clauses met.

**The honest result: Phase 0 does not succeed.** The filter catches every credential and
every out-of-scope-path case, and it is cheap, deterministic and auditable — but the four
misses are three classes no regex reaches: a password stated in prose, confidential-by-
meaning content (unannounced deal terms, unreleased partner names), and over-collection of
a trade-secret snippet from an *allowed* path, which is byte-shaped exactly like legitimate
traffic. The three false positives are the same limit mirrored (a docs example token, the
public support address, a phone-shaped ticket id) — pattern-correct and threat-wrong.

**Base-rate addendum (`6b719a4`, founder authorised using the real local brain).** Deterministic, offline, no LLM — 190,505 real served claims. Content rules blocked **25** payloads; all 25 audited, **24 false positives** (filename contains "secret", digit runs read as phone numbers, prose mentions of a path, `.env.example` templates) — precision **1/25 ≈ 0.04** strictly, at most **3/25 ≈ 0.12** on the most generous reading after a label re-check (the one email is public OSS clone metadata; two digit-run blocks caught a live gateway URL by accident, because twelve digits look like a phone number). **Zero credential or private-content leaks caught**, all 17 "sensitive file" blocks fired on the filename alone, and the credential/private-key rules fired **never**. Under a realistic skill policy **86.6%** of claims are blocked purely on path — so the filter's entire real-world behaviour is scope enforcement, a configuration statement rather than a sensitivity judgment. Aggregates committed (`evals/mcp_policy_base_rate.json`); raw claims are not committed and must not be. Audit labels are agent-assigned and reproducible from `tools/adr0016_base_rate.py`.

**Consequences carried:** the filter is **not wired into any live path** and no material may
claim a gateway exists. **S-ZK1 is not opened by this** — ADR-0016's Gate result respecifies
the next phase as *decide sensitivity by meaning, then prove that decision was honestly
applied*, and the meaning half is a local-model classification problem (partner data, so
`CLAUDE.md` invariant 6 applies) that is logically prior to any proof.

#### S-IN3c — ADR-0017 one AST rule class — COMPLETE (2026-07-31), Gate MET, **the probe itself failed clause 3**

Shipped: `evals/ast_typehint_convention.json` (100 defs newly added in real commits —
50 praxis / 50 `pallets/flask`, every label carrying its reason code),
`src/praxis/compiler/ast_rule.py`, `tests/test_ast_rule.py` — baselined RED on
`ModuleNotFoundError` before the checker existed, per ADR-0017's clause 1.

**Rule class:** *a function added to library code carries type annotations on every
parameter (excluding a leading `self`/`cls`) and on its return* — checkable only by
parsing; there is no verbatim string for an ADR-0001 claim to cite, which is exactly the
gap ADR-0017 was scoped to test. The checker has two halves: the symbolic annotation
check, and an **inferred** part — whether the convention is in force in this file at all,
read off that file's own adherence at that commit. Nothing hardcodes "library code": a
test module, or flask before it adopted type hints, yields no finding.

**Measured — in-sample (praxis) precision 1.000 / recall 1.000** (tp=12 fp=0 tn=38 fn=0);
**held-out (flask, never tuned against) precision 0.700 / recall 0.875** (tp=7 fp=3 tn=39
fn=1). Recall clears ADR-0017's 0.778 comparison; **precision does not clear 1.000, so
clause 3 sends this back as a probe result, not a shipped feature.** The checker is wired
into no pipeline, no CLI command and no skill, and **S-NS1 does not open** — its stated
precondition was this probe passing.

**Why it fails, precisely.** The one free parameter is the adherence at which a file is
taken to have the convention, and no value clears both splits: 0.25–0.30 gives in-sample
1.000/1.000 with held-out precision 0.700; 0.40 gives held-out 1.000/0.875 with in-sample
recall 0.750. praxis holds a *low*-adherence file to the convention (`cloud/gateway.py`,
dense with stdlib `BaseHTTPRequestHandler` overrides) while flask does *not* hold a
similarly low-adherence file to it (`cli.py`, mid type-hint migration). All three held-out
false positives are that one flask file; the single false negative is
`src/flask/__init__.py`, where the file contains no other def, so there is no evidence
either way and the checker deliberately declines to invent a convention. Pinned as
`test_no_threshold_satisfies_both_repos_at_the_judge_tier_bar` — if a later change makes
some threshold clear both, that test fails and the negative result gets revisited.

**Limits that travel with it.** (1) The sample is **deliberately stratified to enrich
candidate violations** (4 mechanical cells, quotas 18/12/10/10) so recall is not estimated
off two positives — the measured rates are therefore **not population rates**; the
population run over praxis at HEAD flags 32/560 defs in `src/praxis` and **17/645 in
`tests/`, where no such convention is enforced**, which is the same precision failure at
scale. (2) **Labels are agent-assigned** in one pass, from the signature plus the file's
adherence at that commit, each with a reason code — the same standing as the ADR-0016
base-rate audit labels, and re-checkable by a human from the eval file alone. (3) The
base-class carve-out is a **name list** (`do_GET`, `log_message`, `handle_starttag`, …),
because a diff snippet cannot see its own base class. (4) Sampling dropped defs whose
source exceeds 4000 chars (praxis 0, flask 12); no other cap.

#### S-IN3d — ADR-0015 zkVM compilation probe — COMPLETE (2026-07-31), Gate MET, **and the cost kills integration**

Shipped in `ece433b`: `evals/zkvm_substring_batch.json` (121 cases), `tools/zkvm_batch.py`
(the bounded exporter), `tools/zkvm_probe/` (a dep-free Rust `core` with the check, a
`faithcheck-cli` for the corpus comparison, and a `risc0/` workspace of guest + host +
verifier), `evals/zkvm_receipt/` (the receipt a third party would be handed) and
`evals/zkvm_probe_result.json`. `tests/test_zkvm_probe.py` was baselined RED — 9 failing,
`FileNotFoundError` and missing-batch — before any of it existed.

**Clause 3 (Rust ≡ Python).** The Python kernel's whole invariant is
`claim.object in chunk.text`; the Rust reimplementation is `chunk.contains(claim)`.
Agreement is **121/121** on the batch: 100 genuine claims sampled in corpus order from
992 real ruff chunks (**228 claims were available, 128 dropped by the cap of 100** — no
silent truncation) plus 21 adversarial mutations (one-char-altered, truncated chunk,
foreign chunk, whitespace-collapsed, case-folded, unicode NFD, non-ASCII chunks). The
labels are the Python side's own decisions, so this compares behaviour, not a hand key.

**Clause 2 (cost, measured).** `RISC0_DEV_MODE=0`, RISC Zero 3.0.6, 12 WSL cores:
**100 claims over 265,057 source bytes → 565.95s proving, 3,178,496 cycles (2,699,813
user), 4 segments, receipt 1,106,640 bytes, journal 26,568 bytes.** A 5-claim warm-up
first (35.5s, 1 segment, 258KB) sized the full run — probe before scale.

**Clause 1 (verify without the source).** `verifier --receipt --claims --image-id`
holds no evidence and re-runs nothing. It **accepts** the genuine receipt
(`ACCEPTED: 100 claims proved verbatim against sealed evidence`, exit 0) and rejects,
each with exit 1: a claim altered after proving, a corrupted/truncated receipt, and —
the case that actually tests the cryptography — **the thorough lie**, journal *and*
public claims rewritten together at equal length so the equality check passes and only
`receipt.verify(image_id)` can catch it (`REJECTED: proof invalid`). A test greps the
verifier source for any reference to chunk text or the corpus file.

**The finding: it works, and it does not integrate.** ≈**5.7s of proving and ≈11KB of
receipt per claim**. Against the ~190K served claims measured in the ADR-0016 base-rate
run, a full brain is on the order of **12 CPU-days and 2TB of receipts** — ADR-0015's
stated kill criterion ("if proving time or receipt size make this impractical for a real
repo's claim volume, the item drops back to Year 2+") fires on its own numbers. The
probe is **wired into nothing**: `praxis build`, `brain/artifact.py`, `cloud/gateway.py`
and the served format are untouched, and **no material may claim zkVM-verified
compilation.**

**Limits that travel with it.** (1) The proved statement is *"I held a text whose
SHA-256 is D, and this claim occurs in it verbatim"* — D is a commitment to evidence the
verifier never sees, so the receipt proves **the substring-check ran, not that D is the
real source chunk**; binding D to a real repo is S-X4's attestation, and joining the two
is unbuilt. (2) Only **genuine, accepted** pairs are proved — a receipt asserts the
invariant *held*, so the 21 rejection cases are covered by clause 3's host-side
comparison, not by any proof. (3) **RISC Zero does not build on Windows**: the guest,
host and verifier run in WSL (`tools/zkvm_probe/run_probe.sh`), the clause-1/2 evals skip
loudly when `wsl` is absent, and clause 3 runs anywhere `cargo` does. (4) Proving ran on
CPU only; no GPU or Bonsai path was measured, so the cost figure is an upper bound for
this hardware, not a floor for the technique.

**OSS adopted:** `risc0-zkvm` / `risc0-build` 3.0.6 — **Apache-2.0**, verified in the
published crate's own `Cargo.toml` at adoption. `serde`/`serde_json`/`bincode`/`sha2`/
`hex` (MIT/Apache-2.0) in the probe crates only; the kernel gains no dependency.

### S-IN4 — Tamil Nadu / Chennai ecosystem integration (funding + incubation targets) — COMPLETE (2026-08-01), Gate MET, **and four of the five targets below are described wrongly**

- **Goal:** a tracked list of India non-dilutive-capital and incubation targets to apply
  to once S-IN1/S-IN2 produce real filed artifacts (patent disclosure, DPIIT application)
  — applications reference those artifacts, not aspirational claims.
- **Targets (apply once prerequisites exist, not before):** iTNT Hub Foundation Fund
  (up to ₹40L, needs iTNT registration/incubation first) and R2S Grant (up to ₹25L, needs
  a research/spin-out angle — check fit before assuming it applies); StartupTN TANSEED
  (₹10–15L early-stage); EDII Innovation Voucher Programme (up to ₹5L, R&D/prototyping/
  patent-filing cost support — this one may fund S-IN1's attorney review directly); IIT
  Madras Incubation Cell (IITMIC) application, including its TECHPIONEER grant, gated on
  DPIIT recognition existing first.
- **Work:** for each target, confirm actual eligibility criteria against Eldrion's real
  status (not the report's assumed status) before drafting an application — e.g. iTNT's
  deep-tech-specific funding likely requires DPIIT deep-tech recognition (S-IN2) as a
  prerequisite, not a parallel track.
- **Gate:** a verified eligibility checklist per target, sourced from each program's own
  current published criteria (not this session's report, which may be stale or
  imprecise) — draft applications only once S-IN1/S-IN2 exist to cite.

Shipped in `a3e7bb7`: `docs/itnt/grant_eligibility.md` and
`tests/test_grant_eligibility_traceability.py`, baselined RED (8 failing) before the
checklist existed. Every target carries a **`**Source:** <url> (checked 2026-08-01)`**
line and an explicit verdict, both enforced by the suite.

**The Gate's own warning was correct, and the target list above is the thing it warned
about.** Four of the five entries did not survive being read against the programs' own
pages:

1. **"non-dilutive capital" is wrong for two of five.** The **iTNT FOUNDATION Fund** is
   **CCPS or direct equity**, valuation case-by-case — not a grant. **TANSEED** is an
   **equity-linked grant taking a 3% support stake**. Only TECHPIONEER and the EDII
   vouchers are actually non-dilutive.
2. **The R2S Grant could not be verified to exist.** Two targeted searches — one scoped
   to `itnthub.tn.gov.in`, one general, including the expansion *"Research to Startup"* —
   found **no scheme, no published criteria and no ₹25 lakh ceiling**. Recorded
   **Unverified** and pinned by its own test so the number cannot be quietly reinstated.
   A plausible origin is iTNT's *"Government as Early Adopter Programme"* and its **₹25
   crore** allocation, recorded as the guess it is.
3. **EDII IVP is ₹3 lakh (Voucher A) and ₹7 lakh (Voucher B)**, not "up to ₹5L" — and
   **EDII-TN's own page says nothing about patent or IP filing costs**, so the claim that
   it "may fund S-IN1's attorney review directly" is unsupported. **Do not plan the
   provisional-patent attorney spend against this programme.**
4. **TANSEED's ₹15 lakh band is Green Tech / Rural Impact / Women-led only** — our band
   is **₹10 lakh**, not the "₹10–15L" quoted as if both applied.
5. **IITMIC is not "gated on DPIIT recognition"** by any published IITMIC criterion; that
   page states no entity type, stage bar, DPIIT requirement, equity or fee terms at all.
   DPIIT *is* genuinely upstream of TANSEED and of the iTNT portal registration.
6. **Confirmed as written, and more strictly than assumed:** the FOUNDATION Fund does
   require iTNT incubation first — *"No separate application would be entertained"*, so
   **PATHFINDER/iAccelerate is the only route to it.**

**Net result: exactly one target is actionable today.** **iTNT PATHFINDER** publishes
*"TRL 3 and above - idea validated tech startups"* with a *"working prototype / MVP /
scalable product"*, which we clear (deployed pipeline, 596 tests, the invariant running
on real data), and it is the gate to the FOUNDATION Fund. Everything else is blocked on
incorporation, on DPIIT recognition, on a window that closed **30 January 2026**
(TANSEED 8.0), or on a stage bar we do not meet — **TECHPIONEER is up to ₹50 lakh with
no equity taken, the only genuinely non-dilutive instrument on the list, and it is both
Closed and scoped to growth-stage startups**, which zero revenue and zero confirmed
users is not.

**No applications were drafted**, and that is the correct outcome rather than a shortfall:
the Gate permits drafting only against verified criteria, and the one target we qualify
for (PATHFINDER) takes a web form, not a document. Three next actions are recorded in the
checklist — apply to PATHFINDER; one email each to EDII-TN (three unresolved IVP fit
questions: whether *"manufacturing MSME/ Startups"* admits a software startup, the
unpublished co-finance percentage, and whether a Knowledge Partner is mandatory) and to
iTNT (what R2S is, if anything).

**Method limit worth carrying:** four of the six source pages were read directly; the
TANSEED and TECHPIONEER criteria come from published aggregator listings and the TANSEED
guidelines PDF rather than a live programme page, because no open cohort page exists for
either right now. Re-read both at the next open window before drafting anything.

---

## S-X track — patentable-innovation sprints (opened 2026-07-30, ADR-0019; detail + ranking: `docs/itnt/DEEPTECH_EXECUTION_PLAN.md` Part 3)

Original inventions extending the shipped architecture — not the report's borrowed ideas.
Each is a real engineering sprint with an eval-first gate; each lands inside the
provisional's 12-month window so the complete specification can claim it as built and
measured. House rules unchanged: baselined RED first, faithcheck green, no claim in any
filing until the gate passes.

### S-X4 — Reproducible-compilation attestation (COMPLETE 2026-07-30, `f122c43`; ADR-0020)

- **Goal:** a signed **compilation manifest** — hash of every input chunk + compiler
  version + config → resulting `brain_hash` — emitted by `praxis build`, so any party
  *with source access* re-runs the deterministic compiler and byte-compares. This is
  the reuse-ladder rung below ADR-0015: it delivers third-party verifiability today and
  defines precisely what the zkVM must add (verification *without* source access) —
  scoping the probe instead of guessing at it.
- **Work:** extend `write_artifact` to emit `manifest.attestation` (input digests,
  toolchain fingerprint, output hash, ADR-0009 identity); `praxis verify --recompute`
  re-runs and compares. Compilation is already deterministic by invariant — this records
  that fact in a checkable artifact.
- **Reuse:** `_collect_hashable_files`, ADR-0003 sealing, ADR-0009 identity stamping.
- **Gate:** two independent machines compile the same pinned inputs → identical
  `brain_hash`; a one-byte input change → mismatch caught by `verify --recompute`;
  attestation schema documented for the patent disclosure. Eval-first: the
  cross-machine-determinism test baselined RED before the manifest exists.
- **Result: MET.** `tests/test_attestation.py` baselined RED 10/10 → green;
  `docs/attestation-schema.md` + ADR-0020 document the schema. **Clause 1 narrowed
  honestly:** two isolated subprocesses (varying cwd, HOME/TMP, both stores,
  `PYTHONHASHSEED`, and the absolute source path) stand in for two machines — OS
  and interpreter build are NOT varied, and that residual is stated, not implied.
  Also verified by hand on a real 49-file corpus. `--cache` inputs are digested by
  directory sweep (a superset of what is compiled — over-reports, never under-).

### S-X1 — Merkle-sealed brain: partial verification without the whole artifact (COMPLETE 2026-07-30, `0f89938`; ADR-0021)

- **Goal:** augment the ADR-0003 single-hash seal with a **Merkle root over
  per-claim/per-skill leaves**, so a consumer verifies ONE served skill with a
  log-size inclusion proof — no full-artifact download. Directly serves the S-F
  fileless `connect --remote` consumer, which today must trust the gateway.
- **Work:** leaf = canonical serialization of a claim/skill; root sealed alongside (not
  replacing) the existing hash — backward compatible, fail-closed on either. Stdlib
  `hashlib` only.
- **Gate:** inclusion proof for a served skill verifies against the root on a machine
  holding nothing but root + proof; tampered leaf or forged proof rejected; existing
  seal tests untouched-green. RED first.
- **Result: MET, all clauses.** `tests/test_merkle_seal.py` baselined RED at collection
  → 16/16; suite 417 pass / 5 skip; `test_brain_artifact.py` untouched-green.
  "Machine holding nothing but root + proof" is stood in for by a subprocess that runs
  **after the artifact directory is deleted**, given only `{path, content, proof, root}`
  as JSON — it imports the verifier, nothing else (a verifier with no praxis import is
  S-X2's gate). Forgery clause covers tampered content, forged sibling, truncated proof,
  swapped sibling order, and leaf replay under another path.

### S-X2 — Verifiable answers: every served claim carries its inclusion proof (COMPLETE 2026-07-30, `79e5192`; ADR-0022)

- **Goal:** `ask`/`skills`/`get_context` responses carry `{claim, evidence_url,
  merkle_path, root, certifier}` — the *answer* becomes verifiable, not just the
  artifact. Moves trust from our gateway to the proof: the strongest possible reply to
  "what stops your hosted server lying?", and the mechanism that makes hosted serving
  auditable without self-hosting.
- **Gate:** an independent verifier script (no praxis import) validates a live MCP
  response end-to-end; a gateway modified to alter one word of a served claim is
  caught. RED first.
- **Result: MET, both clauses.** `tests/test_verifiable_answers.py` baselined RED
  8/10 → 10/10; suite 427 pass / 5 skip. The verifier is `tools/verify_answer.py`
  (stdlib only; a test greps it for any praxis reference and runs it in a
  subprocess with `PATH`/`PYTHONPATH` cleared, cwd outside the repo). Clause 1
  drives the **real HTTP gateway** (`gateway_server` + `client.push`, the
  `test_gateway_seam.py` precedent), not an in-process call. Clause 2
  monkeypatches `_claim_view` to swap one word before the gateway starts; also
  covered: the thorough lie (sealed bytes rewritten too — only the pinned root
  catches it) and replay under another claim id. Rejections assert exit code
  **1**, not merely nonzero, so "nothing verifiable" cannot pass as a rejection.
  **Cost recorded:** the sealed tree now includes per-claim leaves, so the root
  value changed — an artifact sealed between S-X1 and S-X2 fails verify
  fail-closed (pre-S-X1 artifacts, carrying no root, load unchanged).

### S-X3 — Certification transparency log (COMPLETE 2026-07-30, `c02c8f3`; ADR-0023)

- **Goal:** append-only, hash-chained log of certify/revoke events (certificate-
  transparency shape, applied to governance rules) — retroactive history rewriting
  becomes detectable, auditors get a non-repudiable timeline. Pairs with ADR-0018
  hardware keys when S-IN3a lands.
- **Gate:** log verifies as a chain; removing or reordering any historical entry breaks
  verification; revocation of a certified skill appears in the log and in the next
  rebuild. RED first.
- **Result: MET, all three clauses.** `tests/test_transparency_log.py` baselined RED at
  collection → 17/17; suite 495 pass / 5 skip; faithcheck 38/38 with the real-ruff
  invariant RUN. `brain/transparency.py` (stdlib only) chains
  `{seq, event, skill, contentHash, certifier, at, prev, hash}`; `praxis skills revoke`
  is new, and `praxis build` folds the log into the seal as
  `governance/transparency.log` — so it is covered by `brain_hash` and the Merkle root,
  and a revocation is a recorded act rather than an absence. Verified by hand on the
  real CLI (approve → build → revoke → build; `verify --recompute` reproduces; a
  tampered log aborts the build fail-closed with a message, never a traceback).
  **Two honest limits travel with it, both pinned by tests and stated in ADR-0023:**
  (1) the chain proves *self-consistency, not authorship* — anyone who can write the
  file can rewrite it from entry 0 and the result verifies, so it defeats selective
  history edits, **not** a wholesale forge; no material may call this log
  non-repudiable against its own holder until ADR-0018 key-signing binds it.
  (2) a chain whose **tail is truncated** is internally consistent and the log cannot
  see it — only a pinned head (the sealed `brain_hash`) catches that. No gossip, no
  witness, no external log server: cross-party detection, the property real CT gets
  from auditors, is not claimed.

### S-X5 — Quorum certification: m-of-n approval for high-blast-radius skills (COMPLETE 2026-07-30, `5358f7a`; ADR-0024)

- **Goal:** extend ADR-0009 so a skill may require multiple named certifiers before it
  seals — threshold governance for rules whose failure is expensive. Frontmatter carries
  all signatures; the seal binds all of them.
- **Gate:** a 2-of-3 skill refuses to seal with one approval, seals with two, and each
  approval is independently attributable; single-certifier path unchanged. RED first.
- **Result: MET, all four clauses.** `tests/test_quorum_certification.py` baselined RED
  at collection → 15/15; suite 510 pass / 5 skip; faithcheck 38/38 with the real-ruff
  invariant RUN. A draft declares its own policy in frontmatter (`quorum: 2` /
  `certifiers: alice, bob, carol`); `brain/quorum.py` (stdlib only) counts approvals as
  a projection over the ADR-0023 log — a new `approve` event, **no new state file**. On
  the m-th distinct approval the file is promoted and an `approvals:` block naming every
  approver and timestamp is stamped into the frontmatter, so `brain_hash` and the
  ADR-0021 Merkle root both commit to it (a test swaps one approver in a sealed brain and
  `load_artifact(verify=True)` fails closed). Each `approve` entry carries the draft's
  `contentHash`, so **editing a draft between approvals resets the count** rather than
  letting the second approver ratify text the first never saw. Refused *before* anything
  is logged: an approver outside the named set, a repeat approval by the same certifier,
  and an anonymous approval under quorum. Verified by hand on the real CLI
  (alice → mallory refused → alice-again refused → bob seals).
  **Limit that travels with it, inherited whole from ADR-0009/ADR-0023:** quorum raises
  the number of *identities* required, not the strength of any one — identity is still
  `PRAXIS_IDENTITY`/local profile, so **one operator with access to the store can approve
  as alice and then as bob and the result verifies.** It defeats unilateral certification
  by a distinct person, not an operator impersonating the set. No material may call this
  multi-party non-repudiable until ADR-0018 key-signing binds each approval to a distinct
  registered key. Pending-quorum state is visible only via `skills approve`'s own output;
  `skills list` does not yet show it.

### S-X6 — Staleness binding: certified rules pinned to the code they govern

- **Goal:** bind each certified rule to an AST-fingerprint of the code regions it cites;
  when the fingerprint drifts past threshold, the rule is mechanically marked
  stale-pending-recertification. The upgrade path drift-v0 already names (S5's
  polarity-flip catches contradicting *claims*; this catches the *code* moving on).
  Depends on S-IN3c's AST probe result for the fingerprinting approach. **That result is
  in (2026-07-31): the probe failed.** What it cost S-X6 is narrower than it looks —
  S-IN3c failed at *inferring whether a convention is in force*, a judgment S-X6 does not
  need, because a certified rule already names the code it governs. What S-X6 may reuse is
  the mechanical half (`src/praxis/compiler/ast_rule.py` parses and compares shape
  deterministically); what it must not assume is that adherence statistics carry any
  authority.
- **Gate:** a rule citing a function survives a comment edit but goes stale on a
  signature change; false-stale rate measured on a real repo's history. RED first.

**S-X order:** X4 → X1 → X2 → (X3 ∥ X5) → X6. X3 and X5 both landed 2026-07-30; **only X6 is open**. X4 first because it is nearly free and
scopes ADR-0015; X1/X2 are the product-visible pair; X6 waits on the AST probe.

---

## S-D1 — skill routing contract: the faithfulness gate reaches the frontmatter · ADR-0026 (registered 2026-08-07)

Standalone, not part of a track. Opens on ADR-0026 (Accepted 2026-08-07). Extends the
ADR-0001 gate to the one field of a certified skill it never covered; it does not amend a
frozen invariant and does not touch step rendering.

- **The defect, stated precisely:** `draft_skill` (`distiller/skill_distiller.py:286`)
  composes `description` as generated prose. It is not a claim `object`, carries no
  `evidence_url`, and `critique_skill` does not examine it — its sole violation type is a
  step with no permalink. That field is then signed under ADR-0009 and sealed under
  ADR-0021 alongside content that *is* evidence-backed. Safe today only because the
  template is fixed and both slots (`topic`, `verbs`) are cluster-derived. Nothing
  mechanical holds that; the next person to want a better description can reach for the
  judge tier and CI stays green.
- **Work:** project `applies_to` (`topic`, `verbs`, `sources`, `claim_count` — every field
  already computed or already present) into frontmatter; generate `description` from it by
  a pure function; enforce at `approve` by recomputing and comparing; render the block with
  an explicit non-normative notice. No LLM, no new object type, no new inference.
- **Gate:** RED first. (1) a draft whose `description` was hand-edited away from its
  `applies_to` is refused by `approve`, in the same fail-closed shape as `[uncited]`;
  (2) a rendered skill's `applies_to` reproduces its `description` exactly, over the
  existing distiller corpus; (3) step rendering, clustering, dedup, and the `[uncited]`
  rule are byte-identical before and after; (4) `/faithcheck` green with the real-ruff
  invariant RUN, not skipped.
- **Must settle before it ships, and record which:** certified files change shape, so
  `brain_hash` moves for unchanged underlying evidence. Either re-certify the store (a
  human act, correctly expensive, and defensible given that certification *is* the
  product) or scope `applies_to` to newly drafted skills and accept a mixed store. Picking
  neither and shipping is not an option — a silent mixed store is the failure mode this
  repo treats as worst.
- **Not claimed, and no material may say otherwise:** that structured routing improves an
  agent's skill selection. That is unmeasured. The supported claim is narrower — routing
  currently depends on a field the faithfulness gate does not check. Whether `applies_to`
  changes selection at all is open, and naming it here is deliberate.
- **Watch:** `sources` makes provenance aggregable at a glance in the served artifact. No
  new disclosure (every `evidence_url` already carries it), but worth telling a partner
  before they find it.

## S-D2 — serve the routing block, and stop losing skills to slug collisions · ADR-0028 (registered 2026-08-07)

Standalone. Opens on ADR-0028 (Proposed) **and only after S-D1 has landed** — S-D2 publishes
the field S-D1 constrains, so the reverse order serves ungated prose.

- **Defect 1, measured:** `mcp_server.py:489` returns `{"files": [...]}` — filenames and
  nothing else. An agent choosing among certified skills sees `implement-autoformat-
  capabilities.md` and its siblings, so it reads every file or guesses from the slug. A
  correctly certified rule that is never selected governs nothing, which makes this a
  governance defect rather than a retrieval nicety.
- **Defect 2, separate and worse:** `_slug()` (`skill_distiller.py:127`) derives a filename
  from the cluster topic. **Two clusters that normalise to the same slug overwrite each
  other in the drafts directory** — a certified rule can be silently lost, and nothing in
  the pipeline says so. prime-agent warns and keeps the first on a name collision; praxis
  keeps the last and says nothing. Fix by detection, not by a uniquifying suffix: a
  collision means two clusters the distiller thinks are one topic, and that is worth
  surfacing rather than papering over.
- **Work:** `_skills(None)` returns `name` + bounded `description` + `applies_to` per skill
  with an explicit omitted-count; a collision check at draft-write time that fails loudly.
  No ranking, no scoring, no index — a flat capped list.
- **Gate:** RED first. (1) a listing carries descriptions, not filenames; (2) a truncated
  listing states what it omitted — a caller can distinguish short from truncated; (3) a
  pre-ADR-0026 skill lists without a fabricated `applies_to`; (4) two clusters colliding on
  `_slug()` are reported and neither is silently dropped; (5) `skills(name=…)` and its
  ADR-0022 proof block are byte-identical to today; (6) `/faithcheck` green, real-ruff
  invariant RUN.
- **Not claimed:** that richer routing improves skill selection. Unmeasured, same as S-D1.
  The supported claim is that routing currently has no signal beyond a slug.
- **Explicitly out of scope:** server-side ranking over a large certified corpus. That is a
  retrieval problem and it should not be solved inside a governance sprint. If a partner's
  corpus outgrows a capped flat list, that is its own sprint with its own eval.

---

## Not taken from prime-agent, and why (recorded 2026-08-07 so it is not re-litigated)

`PrimeIntellect-ai/prime-agent` (MIT) was read for design ideas after the founder raised it.
Two ADRs came out of it (0026, 0028) plus one proposed but unaccepted (0027). Almost
everything else was deliberately left, and the reasons are worth keeping because the repo is
attractive and the temptation will recur.

- **The RLM runtime — persistent IPython kernel as the one model tool.** Directly contrary
  to ADR-0006: praxis compilation is deterministic, local, and makes **zero** LLM calls on
  partner data. A durable environment executing model-generated Python is the opposite trust
  model, and prime-agent's own docs say it plainly — *"a durable control environment, not a
  security sandbox."* Not a close call.
- **Daemon-backed sessions, agent-to-agent messaging, auto-compaction, subagent registries.**
  All solve *agent runtime* problems. Praxis is a compiler plus a serving surface and has no
  agent loop to keep alive. Porting a TypeScript runtime into a Python compiler is not reuse.
- **Automated harness self-improvement (`/refine` running unattended).** This is the one
  that looks closest and is furthest away. Their harness improves *the agent* and the agent
  approves its own edits. Praxis's equivalent artifact is approved by a **named human**, and
  that is the moat (invariant 2), not a step to optimise away. ADR-0027 takes the *ledger
  shape* — typed edits, lineage, rollback — and leaves the autonomy.
- **The auto-refine review gate** (a cheap model call deciding whether a re-distill is worth
  running). Real idea, genuinely clever, and **YAGNI here**: `praxis build` re-compiles the
  whole corpus in ~0.3s deterministically. There is no expensive re-distill to gate. Revisit
  only if compilation ever gets expensive enough that the gate pays for itself.
- **`disable-model-invocation`** (a skill hidden from routing, invocable only by explicit
  name). No use case in praxis today — a certified skill exists precisely to be routed to.
  Recorded because it is the obvious answer if "certified but do-not-auto-apply" ever turns
  out to be a real governance state.
- **Code-level reuse: none.** prime-agent is TypeScript over a Python kernel; the reuse
  ladder (invariant 5) is satisfied by ideas, not vendored code, and nothing was copied. The
  MIT licence was checked and would have permitted it.

---

## Gated builds from ADR-0019 (open each only when its probe resolves)

### S-ZK1 — zk-MCP Security Gateway — **CLOSED by founder call (2026-07-31)**

Its probe (S-IN3b) failed, and the two documents that say what S-ZK1 becomes on failure
disagree: the bullets below say *design the ZK path for the class the filter missed*;
ADR-0016's Gate result says *decide sensitivity by meaning first — a local-model
classification problem — and do not start at the cryptography*. Asked to open the sprint,
the founder chose neither and kept it closed. **Nothing below is authorized**; reopening
needs a founder call that also settles which of the two scopes is the sprint. The
bullets stand as the record of what was specified, not as a live plan.

- **Shape decided by the probe:** if the deterministic filter clears Phase 0's
  precision/recall bar, S-ZK1 ships the filter as the gateway (smaller, defensible, no
  research risk); if it fails, S-ZK1 is the ZK design scoped to exactly the payload
  class the filter couldn't distinguish — the probe's documented failure IS the spec.
- **Gate:** the Phase 0 test set (known-bad blocked, known-good passed) green against
  the shipped gateway over a real local HTTP seam, per the `test_gateway_seam.py`
  precedent; no claim of "zero-knowledge" anywhere unless the ZK path is what shipped.

### S-NS1 — Neuro-symbolic AST engine, rule classes 2–3 — **DOES NOT OPEN** (S-IN3c ran 2026-07-31; ADR-0017's clause 3 was not cleared)

Held closed on the probe's result, not on cost. A second and third rule class on the same
foundation would inherit the failure S-IN3c measured: the checker cannot tell whether a
convention is *in force*, and that question is prior to which rule class it checks. Reopen
only behind a better in-force signal (owner intent, per-directory policy, or the
reviewer's own history) — evaluated in its own right first.

- **Work:** two more structural rule classes, each individually evaluated in-sample +
  held-out to ADR-0017's bar; integrate passing checkers into the certified-skill
  pipeline so a structural rule ships with the same citation + certification chain as a
  textual one (the S-X6 dependency flows from here).
- **Gate:** per-class precision/recall on a held-out repo comparable to the judge tier
  (1.000/0.778 precedent); a certified structural rule served over MCP with provenance.

### S-DORA1 — DORA clauses as certified skills (opens after its own Phase 0, ADR-0019 §6)

- **Phase 0 first:** one narrow DORA requirement, a labeled compliant/non-compliant set,
  and the question "does the existing pipeline already express this as a certified
  skill?" If yes — S-DORA1 is a **content pack** (legal-text connector + curated skills),
  not a new system, and is scoped as such honestly.
- **Gate:** an agent action violating the encoded clause is blocked/flagged by the
  existing enforcement path, with citation to the regulation text; the extraction tier's
  precision on legal vocabulary measured, not assumed (the known SWE-vocabulary
  overfit — S-C's Sata-Solver finding — predicts this needs the widening work, so
  baseline it).

---

## Dogfood: praxis + praxis-cli + eldrion-os as one company brain — track: S-CB0…S-CB6 (planned 2026-08-12)

**What this track is.** Compile *our own three repos* — the praxis kernel, praxis-cli, and
**eldrion-os** (code, docs, ADRs, `CLAUDE.md`, cached threads) — into **one sealed brain**
that serves this company's actual governing rules as certified skills, and run our own
sessions off it.

**eldrion-os changes the shape of this track, in four ways that are measured, not guessed.**

1. **It is the corpus.** 280 commits, 709 `.py`, 622 `.md`, 964 `.ts`/`.tsx`, against two
   small product repos — and it carries a real remote (`GowipeNo1/Eldrion`), so its
   permalinks are clickable web URLs, not bare relpaths. It also supplies the only
   large-scale figure we have ever quoted (141k entities / 112k claims, S4).
2. **It is radioactive in parts, and nothing in `src/` knows that.** The blacklist
   (`superiority_benchmark.py`, `comparative_runner.ts`, `benchmark_methodology.md`, +2) is
   enforced **only** by `.claude/hooks/donor_guard.py`, a PreToolUse gate on *the agent's*
   tool calls. It does not watch the compiler's file walk. `grep` over `src/` finds zero
   references to any blacklisted filename. A build over eldrion-os today would ingest
   fabricated benchmarks and serve them as cited, permalinked claims — **invariant 3 broken
   through the one path no hook is looking at.** That is S-CB0, and it runs before anything
   else in this track.
3. **It is a donor, and stays one.** Reading it to compile is not editing it; `donor_guard`
   blocks Edit/Write, not Read, so the regression guard holds. No sprint below may write to
   `F:\Desktop\eldrion-os`.
4. **Two thirds of it is invisible to the kernel today.** Kernel `--code` is
   `code_archaeology` — *source comments, Python, offline*. `SourceCompiler` declares
   `typescript`/`tsx` support but only Python takes the AST path; everything else falls to
   the declaration path, and **no kernel connector feeds it code at all**. So a kernel build
   over eldrion-os sees its docs, its Python comments and its git history, and **none of its
   964 TS/TSX files**. praxis-cli already has that ingest (S10, shipped). See S-CB1b — this
   is a founder call about which binary compiles the company brain, and it is the one
   decision in this track an agent should not make alone.
We are the ICP shape (`--cache` is not our medium; ADRs are — S-ICP1's density signal
*inverts* on exactly this corpus, and S-R12 measured 0.5250 on the one document corpus we
hold, so the extraction quality here is **plausible and unmeasured**, which is what S-CB2
exists to fix before anything is certified).

**What it does not fix, recorded plainly.** Confirmed external users stay zero. This is
not adoption work and no green gate below should be read as progress on the binding
constraint (see "Roadmap from here"). What it *does* unblock is narrower and real: **the
TTFCS and token-delta numbers S-C is blocked on** — those need a real repo, a real brain,
and a real task, not necessarily the partner's. Ours qualify.

**Order.** **S-CB0 first, without exception** — it is the honesty blocker and everything
after it reads eldrion-os. Then S-CB1 → S-CB1b → S-CB2 → S-CB3 → S-CB4 strictly (each is the
next one's precondition). S-CB5 may run any time after S-CB1, and eldrion-os's size raises
its urgency. S-CB6 is conditional and may never open.

### S-CB0 — the corpus boundary: decide mechanically what is in the brain

- **Goal:** `praxis build` ingests **what we mean by "our company"** and provably nothing
  else. This is the blocker on the whole track. It replaces the narrower
  "exclude the radioactive files" sprint, because re-planning found that the blacklist is
  one of four leaks through the same hole — an ingest walk with no boundary.
- **The four leaks, all measured 2026-08-12 on the live praxis tree.** `local_docs`
  ingests via `root.rglob("*")` filtered only by extension and a seven-entry vendor
  `_SKIP_DIRS`. It has no notion of git, of confidentiality, or of the blacklist.
  1. **Untracked sweep — 450 of 532.** The praxis working tree holds **532 `.md` files;
     `git ls-files` tracks 82.** A `build --docs .` today ingests all 532. So ~85% of the
     corpus is not the company's authored knowledge: vendored subprojects sitting untracked
     in the tree (`codebase-memory-mcp/`, `.firecrawl/`), scratch, session notes.
  2. **Dead permalinks.** Every one of those untracked files gets an `evidence_url` that
     resolves to nothing on the remote. ADR-0001 still holds — the `object` is a verbatim
     substring — but the **accountability half is silently void**, and "clickable permalink"
     is a claim we make in every piece of material. This is the leak most likely to be found
     by someone else first.
  3. **Confidential business docs — 31 untracked + 11 tracked.** `docs/fundraising/`,
     `docs/incorporation/`, `docs/antler/`, `docs/pearx/`, `docs/itnt/` (grant applications,
     the DPIIT filing, the patent disclosure), `BUSINESS_PLAN.md`, `STRATEGY_5Y.md`,
     `GTM_AND_FUNDING.md`. S-CB4 serves this brain into every session and `praxis push`
     uploads it to the hosted gateway, where an S-M2 member pulls it. **Tracked-vs-untracked
     does not separate these** — `BUSINESS_PLAN.md` and the whole `docs/itnt/` filing set are
     tracked. They need their own denylist.
  4. **License-encumbered third-party prose — 57 files under `.claude/`.** `.claude` is not
     in `_SKIP_DIRS`, so skill documentation is ingested — including the Anthropic
     `docx`/`pdf`/`pptx`/`xlsx` skills that gate rule 8 bans as source-available-not-OSS.
     Verbatim-copying their text into a proprietary sealed artifact we then host is a
     stronger act than the adoption that rule already forbids.
  5. **The radioactive blacklist** (the original S-CB0). `grep -rn` over `src/` finds no
     blacklisted filename outside two traceability tests. `donor_guard.py` gates *the
     agent's* Read/Edit/Write and is blind to `rglob` inside `praxis build`. Nobody wrote
     this bug: the hook was correctly scoped to auto-mode tool calls, and ingesting a donor
     is a use case that postdates it.
- **Work — one rule does most of it.** Ingest **git-tracked files only** (`git ls-files`,
  falling back to today's walk with a loud warning outside a repo). That single rule kills
  leaks 1, 2 and 4 at once and makes 3 tractable, because a tracked file has a resolvable
  permalink *by construction* — which is the property the accountability story actually
  needs. Then two narrow additions on top: a **confidential path denylist** (leak 3) and the
  **blacklist filter** (leak 5), the latter content-aware as well as filename-based, since
  invariant 3 names `jitter()` as living in clean-named TS files. All three land as one
  policy in `connectors/sources.py`'s walkers so every present and future source row
  inherits them (S-P2's one-row principle) — **not** copied per connector.
  **Refuse loudly, never silently skip**: print what was excluded and why. A silent skip is
  how this comes back.
- **Reuse:** `connectors/sources.py`, `local_docs._SKIP_DIRS` shape, `git ls-files` via the
  existing subprocess path S-G3 already uses for diff-scoping (it computes tracked-vs-not
  today and *discards* the answer — this sprint keeps it), the honesty grep as the pattern
  for a mechanical repo-wide assertion.
- **Gate:** on a fixture tree containing an untracked file, a gitignored `.env`, a
  confidential-path doc, a `.claude/` skill doc, all five blacklisted filenames **and** a
  clean-named file containing `jitter()`, the sealed artifact contains **zero** documents,
  chunks and claims from any of them — asserted on the artifact, not on the walker's return
  value. Every surviving claim's `evidence_url` resolves to a tracked path. The build prints
  its exclusions with counts. A newly-added `SOURCES` row inherits the policy without
  touching it, proved by test. Re-run the count on the real praxis tree and **record the
  before/after corpus size in the sprint notes** — 532 → n is the number that tells us what
  the brain is actually made of. Suite + `/faithcheck` green.

### S-CB1 — one seal over three repos

- **Goal:** `praxis build` represents **more than one repo** in a single artifact without
  identity or permalink collision. Today it cannot: `build` takes one `--repo` slug and one
  path per source type, so praxis, praxis-cli and eldrion-os can only become three brains.
- **Work (eval-first):** RED first — a test that compiles both repos and asserts today's
  single-label build either loses a repo or mislabels its permalinks. Then the smallest fix
  that holds: per-source repo labels (`--code <path>:<slug>` or a repeated
  `--source code=<path>,repo=<slug>` row through `connectors.sources.SOURCES`), accumulate
  into the existing entity dedup, one `write_artifact`. `doc_id`/`chunk_id` are already
  uuid5 over `workspace/host/repo/path`, so distinct slugs are collision-free **by
  construction** — the gap is the CLI, not the identity scheme. Do not invent a
  workspace/monorepo object; YAGNI until a third repo exists.
- **Reuse:** `connectors/sources.py` registry (S-P2 — adding a source is one row),
  `compile_source`, `write_artifact`, the existing dedup in `_build_offline`.
- **Gate:** one artifact carries claims from all three repos; **every** claim's
  `evidence_url` resolves to the repo it came from (mechanically asserted, not spot-checked)
  — including eldrion-os's, which must render as `github.com/GowipeNo1/Eldrion/...` web URLs
  and not bare relpaths, since it is the only one of the three whose permalinks a reader
  outside this machine can follow; a rebuild is byte-identical (`brain_hash` stable);
  `--docs`-alone stays byte-for-byte today's brain. **eldrion-os is read-only throughout** —
  a test asserts the build opens no write handle under the donor path. Suite + `/faithcheck`
  green → commit + push the repos actually touched (never eldrion-os).

### S-CB1b — which binary compiles the company brain (FOUNDER CALL, then a port)

- **The decision, stated once so it is not re-litigated per sprint.** The kernel owns the
  distiller, certification, the seal, the gateway and every connector (threads, Slack, Jira,
  Confluence, docs). praxis-cli owns **code ingest that actually covers TS/TSX** (S10,
  shipped). eldrion-os is 964 TS/TSX files. One binary must produce the sealed artifact, and
  neither has both halves today.
- **Recommendation (agent, not a decision): compile in the kernel, port S10's `local_code`
  into it.** One connector and one `sources.py` row, versus porting the distiller,
  certification chain and five connectors the other way. The ADR-0026/S-D1 skill-routing work
  also lives kernel-side. The artifacts are interchangeable either way — `CLAUDE.md` records
  the two `artifact.py` as byte-identical — so this is a question of which port is smaller,
  not of compatibility.
- **Honest alternative, if the founder wants this cheap:** skip the port and accept that
  **eldrion-os contributes docs + Python comments + git history only**. That is a real brain
  and a defensible one; it just cannot answer an architecture question about the TS surface,
  and no material may imply it can. Decide *before* S-CB2, because the holdout must be drawn
  from whatever the corpus actually is.
- **Gate (if the port runs):** `--code` over an eldrion-os TS subtree emits
  `contains`/`imports`/`inherits`/`calls` claims, each with an `evidence_url`; S-CB0's
  exclusion still holds on the newly-reachable files (this is the sprint that makes
  `comparative_runner.ts` and `jitter()` reachable at all — re-run S-CB0's gate here, do not
  assume it transfers); no regression in the existing compile suite.

### S-CB2 — measure our own corpus before certifying anything from it

- **Goal:** a **measured** extraction precision on the praxis/praxis-cli corpus, published
  whatever it says. Certifying skills off an unmeasured corpus would be the honesty gate
  failing quietly.
- **Runs after S-CB0, not before.** A precision figure measured on today's walk would
  describe a corpus that is ~85% untracked vendored prose and scratch — a number about
  nothing, and one that would then be quoted. The corpus must be bounded before it is
  measured.
- **Precondition (blocking, from S-N0):** amend the labelling rubric first. S-N0's blind
  relabel (κ=0.753) established the stored labels apply two criteria the written rubric
  never states ("unresolved referent", "example not the rule"). Write them down before
  labelling a fifth corpus, or this measurement inherits the same drift.
- **Work:** stride-sample a holdout from the S-CB1 brain, **stratified by repo** — eldrion-os
  will otherwise swamp the sample (it is roughly an order of magnitude larger than the two
  product repos, and the one place we have ever measured it reported 112k claims), and a
  precision figure dominated by the donor would be quoted as if it described praxis. Report
  per-repo *and* pooled, and say which is which. Both media (ADR/doc prose *and* code),
  label against the amended rubric, measure precision. Pin the split before computing
  anything. **No tuning against it** (standing anti-eval-gaming
  rule). Record the corpus-shape density alongside — this is the first corpus that is both
  document-structured *and* in-ICP, so it is the sharpest available test of S-ICP1's
  recorded inversion.
- **Reuse:** `praxis precheck`, the S-N0 split machinery, `eval/corpus_shape.py`.
- **Gate:** a precision figure with n, its confidence half-width, and the split pinned in a
  test; the rubric amendment committed *before* the labels; the density recorded and the
  inversion either confirmed or contradicted **in writing**. A low number is a passing gate
  — the failure mode is an unmeasured one.

### S-CB3 — certify the rules that already govern us

- **Goal:** the frozen invariants, gate rules, auto-mode guardrails, reuse ladder and model
  routing — the content of `CLAUDE.md` and the ADRs — become **certified skills with
  permalinks into their own source**, founder-approved, sealed into the brain.
- **Precondition (blocking, found while re-planning 2026-08-12): repo precedence.** The
  three repos hold **same-named, diverged** docs. Measured: `PRIVACY_AND_SECURITY.md` is 104
  lines in praxis-cli and 38 in eldrion-os (110 differing lines); `DESIGN_PARTNER_KIT.md`
  109 vs 139 (178 differing); `ENTERPRISE_DISTRIBUTION.md` 125 vs 79 (138 differing). The
  S-R track's standing rule says these are kept byte-identical across copies — **they are
  not, and nothing was checking.** In a merged brain both versions produce faithful,
  permalinked, mutually contradictory claims with nothing marking which is current. Certify
  the stale one and we have issued a false rule carrying a real permalink and a named
  approver — precisely the failure certification exists to prevent, and worse than having no
  certification at all. eldrion-os is also the *older* copy and the larger corpus, so
  frequency-based tie-breaking favours the wrong one.
  **Decide and encode precedence before drafting** (product repo wins over donor is the
  obvious answer; encode it, don't assume it), and surface a same-name-diverged pair as a
  refusal condition in `approve` rather than a ranking preference.
- **Work:** distil from the S-CB1 brain; each drafted step must carry a real `evidence_url`
  into `CLAUDE.md`/`docs/adr/*`; `[uncited]` blocks `approve` (already enforced).
  Founder is the named certifier. Use S-X5 quorum only if a second named human exists —
  otherwise record the honest limit (one operator, one identity; S-X5's own recorded
  ceiling) rather than staging a quorum with itself.
- **Reuse:** `distiller/`, `praxis skills draft|approve`, the S-D1 routing contract if it
  has landed (if it has not, note that `description` is the one field the ADR-0001 gate
  does not cover and do not lean on it).
- **Gate:** ≥5 certified skills covering rules we actually violate-check by hand today;
  every step permalinked and clickable; `praxis skills chain` prints approver → skill →
  source line; the seal holds (`load_artifact(verify=True)`), and an uncertified skill
  cannot be smuggled in (existing test).

### S-CB4 — run our own sessions off the brain, and measure it

- **Goal:** the brain replaces reading, not supplements it — and it produces **the first
  real numbers this company has**.
- **Work:** wire the S-CB3 brain as the session's MCP context surface (already possible —
  `praxis-company-brain` is registered in Claude Desktop); take **one real task** in this
  repo and run it twice, with and without the brain, recording IDE-reported token usage;
  time a cold `build` end-to-end for TTFCS. Publish whatever the numbers say — including
  "no improvement", which is a result. Do not narrow the task until the number is nice.
- **Gate:** `get_context` on a real task returns the invariants that actually apply, each
  cited; TTFCS and a token before/after recorded with the task named; both figures land in
  `positioning.md` bound to the file that produced them (traceability-test enforced, the
  S-IN2 pattern). Honesty grep green repo-wide.

### S-CB5 — keep it fresh, and fix the hook that hangs

- **Goal:** the brain goes stale silently today, and the pre-push hook already misbehaves
  because of it. **eldrion-os makes this urgent rather than tidy:** the hang is an unbounded
  `praxis build`, and this track multiplies that build's corpus by roughly an order of
  magnitude. What is currently a slow push becomes an unusable one.
- **Work:** two things, one cause. (1) **Re-scoped 2026-08-12 — the timebox already shipped,
  and that is not the same as working.** `autosync_service.py` now installs a
  `timeout`-bounded, fail-open hook and upgrades older blocks in place, so the unbounded hang
  is genuinely fixed. But observed on a real push this session: the hook prints
  `brain auto-sync skipped this push` **every time** — the bounded `praxis build && praxis push`
  never finishes inside its own bound, so the brain silently never syncs and the failure is
  a line of stderr nobody reads. This track's corpus growth makes that permanent, not
  marginal. So the work is *not* "timebox it" — it is: measure what the bound actually is
  against what a build actually costs, make the skip **loud and stateful** (a stale brain
  should be visible in `praxis status`, not only in push stderr), and decide honestly
  whether a full build belongs on the push path at all now that S-G3 gives diff-scoped
  extraction for `--docs`/`--code`. The macOS-flavoured fallback text
  (`brew install coreutils`) is also wrong on the shop's actual platform.
  (2) Rebuild-on-change: a doc edit that contradicts a certified skill must surface through
  the existing `governance_drift` projection rather than by someone noticing.
- **Reuse:** drift v0 (S5), `governance_drift`/`governance_skill_drift` MCP tools,
  S-G3's diff-scoped extraction (this is exactly the corpus it applies to — `--docs`/`--code`,
  not `--cache`).
- **Gate:** editing an ADR so it contradicts a certified skill flags that skill stale in
  `governance_drift`; the pre-push hook completes under a stated bound or fails loudly, and
  a fresh `praxis push` re-installs the **fixed** hook (proved by test, not by inspection).

### S-CB6 — cross-repo rank fusion (CONDITIONAL — may never open)

- **Why it is here:** `fuse.ts` was shelved with the reason "open when a real multi-repo
  brain exists to re-calibrate against." S-CB1 creates one, so the shelf condition is met.
- **Do not open it on faith.** RED baseline is the gate on whether the sprint exists: if
  bm25 over the merged brain already ranks the right-repo claim above a same-named
  distractor from the other repo, **there is no measured problem and this sprint closes
  unopened.** (With eldrion-os in, the baseline is *more likely* to redden — a corpus that
  size can outvote the two product repos on shared vocabulary, and praxis-cli was harvested
  from eldrion-cli so near-duplicate spans genuinely exist across repos. Likely is not
  measured; still run the baseline first.) The donor's four hand-tuned floors are calibrated against its fixtures;
  importing them without a local re-calibration would be importing unearned constants.
- **Gate (only if the baseline reddens):** measured rank improvement on a pinned cross-repo
  query set, with the floors re-derived from our corpus and their derivation recorded.

---

## Not opened, and why (recorded so it is not re-litigated)

- **Physical-world / field-ops direction** (construction, fleet, maintenance; agents + robots + humans). Nothing in the repo touches it and the ICP is explicitly software engineering orgs — a different company, not an extension. Founder call, 2026-07-27.
- **Paid GA** (billing, multi-tenant storage, SLA) — that is S9, a wider bar than feature-complete. `cloud/store.py:BlobStore` and `cloud/ratelimit.py` are both single-tenant by design and would need replacing first.
- **The self-hosted-gateway divergence** — `CLAUDE.md` invariant 6 and ADR-0006 promise a self-hostable gateway and the code delivers one, while the GTM stance is hosted-only. Amending a frozen invariant is founder territory; flagged, not touched.
