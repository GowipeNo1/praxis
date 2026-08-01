# Praxis — Gap Ledger

*Compiled 2026-07-31. Source of truth for what is missing, what failed, and what may not
be claimed. Every entry cites where it is recorded. Numbers here are the ones **the code
pins**, not the ones a document asserted — where those disagreed, the document was wrong
(see §7).*

**How to use this.** §1–§6 are the inventory, grouped by *why* the gap exists, because the
remedy differs by category: a failed probe needs a new idea, a narrowed gate needs one
external action, a shipped limit needs only that nobody overstates it. §7 tracks document
contradictions. §8 is the dependency topology — which gaps unblock which. §9 is the
standing claim-ban list. §10 is the recommended order.

**Standing rule this ledger enforces:** a negative result is a result. Nothing here is
softened to read as pending, and nothing that failed is described as working
(`CLAUDE.md` invariant 3).

---

## 1. Failed probes and negative research results

These ran, produced measured numbers, and did not clear their own pre-registered gates.
They are the strongest deep-tech evidence the project has, and each is reproducible from
a checked-in test set.

### 1.1 The deterministic policy filter cannot decide sensitivity — S-IN3b (ADR-0016)

| Measure | Value | Where |
|---|---|---|
| Labeled set (15 bad / 15 good) | precision **0.786**, recall **0.733** | `tests/test_mcp_policy_filter.py:71` |
| Confusion matrix | tp=11 fp=3 tn=12 fn=4 | `docs/SPRINTS.md` §S-IN3b |
| Real traffic (190,505 served claims) | precision **0.04** strict, **0.12** most generous | `evals/mcp_policy_base_rate.json` |
| Credential/private-content leaks caught | **zero** | ibid. |
| Blocked purely on path, under a realistic policy | **86.6%** | ibid. |

**Three payload classes no regex reaches:** a credential stated in prose; content that is
confidential *by meaning* (unannounced deal terms, unreleased partner names); and
over-collection of a trade-secret snippet from an **allowed** path, which is byte-shaped
exactly like legitimate traffic. The three false positives mirror the same limit — a docs
example token, a public support address, a phone-shaped ticket id: pattern-correct and
threat-wrong.

All 17 "sensitive file" blocks fired on the **filename alone** (`matched: []`). The
credential and private-key rules fired **never**. The filter's entire real-world behaviour
is scope enforcement — a statement about how an allowlist was written, not a judgment
about whether anything sensitive was leaving.

**Caveats that travel with it:** the 25 audit labels are agent-assigned, not human-reviewed
(reproducible from `tools/adr0016_base_rate.py`). No captured MCP payloads exist anywhere
locally, so payloads were *constructed from* real served content — a stated limitation.
A placeholder exemption was deliberately **not** added: it would fix the example-token
false positive at the price of a one-word bypass.

**Consequence:** the filter is wired into no live path. **No material may say a gateway of
this kind exists.** ADR-0016's gate result respecifies the next phase as *decide
sensitivity by meaning, then prove the decision was honestly applied* — and the meaning
half is a classification problem that is logically prior to any proof.

### 1.2 File adherence cannot tell whether a convention is in force — S-IN3c (ADR-0017)

| Split | Precision | Recall |
|---|---|---|
| In-sample (praxis) | 1.000 | 1.000 |
| Held-out (`pallets/flask`, never tuned against) | **0.700** | 0.875 |

Bar was the judge tier's 1.000. **No threshold clears both splits** — 0.25–0.30 gives
in-sample 1.000/1.000 and held-out precision 0.700; 0.40 gives held-out 1.000/0.875 and
in-sample recall 0.750. The cause is structural: praxis holds a low-adherence file to the
convention and flask does not.

The blocker is *prior to* the rule class. The checker cannot answer "is this convention in
force here," and that question precedes "does this code follow it."

**Caveats:** the sample was deliberately stratified to enrich violations, so **the measured
rates are not population rates** — a population run flags 32/560 in `src/praxis` and 17/645
in `tests/`, where no such convention is enforced. Labels are agent-assigned in one pass.
The base-class carve-out is a **name list**, because a diff snippet cannot see its own base
class. Sampling dropped defs over 4000 chars (praxis 0, flask 12).

**Consequence:** wired into no pipeline, command or skill. **S-NS1 does not open.** S-X6
must pick a fingerprinting approach that does not rest on this result.

### 1.3 zkVM verifiable compilation does not integrate at real volume — S-IN3d (ADR-0015)

All three gate clauses **met** on a real, non-dev-mode RISC Zero 3.0.6 receipt: a verifier
holding only `{receipt, public claim text, image id}` accepts 100 proved claims and rejects
an altered claim, a corrupted receipt, and the *thorough lie* (journal and public claims
rewritten together — caught only by the proof).

**Then the ADR's own kill criterion fired on cost:**

| Measure | Value |
|---|---|
| 100 claims / 265KB source | 566s proving, 3.18M cycles, 4 segments, 1.11MB receipt |
| Per claim | **≈5.7s proving, ≈11KB receipt** (12 cores) |
| Extrapolated to a ~190K-claim brain | **≈12 CPU-days, ≈2TB of receipts** |

**Second limit, structural:** what is proved is *"I held a text whose SHA-256 is D and this
claim occurs in it verbatim."* The digest binds evidence the verifier never sees — so the
receipt proves the substring-check ran, **not that D is the real source chunk**. Joining it
to S-X4's attestation is unbuilt.

**Third:** RISC Zero does not build on Windows; the whole zkVM half runs in WSL and its
evals skip loudly without it. CPU-only — no GPU or Bonsai path measured, so this is an
upper bound for this hardware, not a floor for the technique. 228 claims were available;
128 were dropped by the cap of 100 (logged, not silently truncated).

**Consequence:** wired into nothing. `praxis build`, the artifact format and the gateway are
untouched. **No material may claim zkVM-verified compilation.**

### 1.4 Extraction precision does not survive a corpus change — S-R11 — RESOLVED BY SCOPING 2026-08-01

> **Founder call, ADR-0025: narrow the ICP rather than build the ranker.** The ceiling below
> is unchanged and stays published; what changed is that we now sell only to the corpus shape
> it holds on, and say so up front. **The requested framing was corrected in the ADR:** all
> three corpora below are GitHub issue/PR threads, so the predictor is the *register* of the
> prose (ADR/RFC-shaped normative rationale vs casual discussion), **not** the document
> format — a "does it have `docs/`" pre-check would have passed all three and predicted
> nothing. The span-selection ranker is now the stated research programme, not a dependency.
> Residual obligation: the onboarding pre-check is **not built** — see S-ICP1.

| Corpus | Precision | Note |
|---|---|---|
| `astral-sh/ruff` (tuned on) | **0.750** | 24-span holdout, recall 1.0 |
| `pallets/flask` | **0.058** | 2 real among 34 kept spans |
| `expressjs/express` | **0.0** | recall 0.2 |

**This is a ceiling, not a bug.** Lexical reject rules cannot close it — the residual false
positives are linguistically identical to real conventions (same markers:
should/always/we/you/need-to). A2's four clean reject rules killed 10 false positives and
moved precision only 0.045 → 0.058.

**The correlation-aware LabelModel already existed and returned a validated negative:** it
covers ruff, and is **confidently wrong** off-corpus — estimating ~0.92 on flask against a
direct 0.058, and ~0.88 on express against 0.0. This also pre-empties Snorkel: the failure
mode is base-rate collapse (≤5% positives), not conditional independence.

**Consequence, live:** do not onboard a partner on this filter alone for a
casual-discussion corpus. **Partner corpus shape is an onboarding pre-check.** The only
paths left are real human labels per partner corpus, or a model-backed judge — neither
justified until a casual-discussion partner corpus exists. Agent-proposed flask/express
labels remain founder-uncertified and wired to no gate.

### 1.5 Smaller negative results

- **S-G2 — the stated motive did not hold.** eldrion-os declares no npm/cargo/uv/go
  workspace, so S-G1's 34/150 `external` bucket shrinks by **zero rows**. No material may
  claim a measured reduction on the donor tree.
- **Sata-Solver / SWE-vocabulary overfit.** `_PROCESS_VERB` is a hardcoded software-
  engineering vocabulary; on a domain corpus only **2 of many** real rules survived. The
  corpora were switched rather than the extractor widened. *(Distinct from §1.1 — that is
  a semantic limit in `brain/policy_filter.py`; this is a lexical limit in
  `compiler/providers/conversation.py`. Do not conflate them: widening a verb list does not
  address §1.1.)*
- **S-R1 — `python -m compileall` does not detect missing imports** (it compiles without
  executing). The sprint's stated Work was wrong; `scripts/check_imports.py` replaced it.
- **S-R8 live run** — the sandbox's 5 written rules compiled to only **4 claims**; the auth
  rule was silently dropped by the extractor.

---

## 2. Unbuilt mechanisms — the innovation surface

### 2.1 The keystone: a local-model path

**Zero implementation in `src/`.** This single absence gates four separate things:

1. The sensitivity-by-meaning classifier that ADR-0016's gate result names as S-ZK1's
   actual prerequisite (§1.1).
2. The S5 judge recall upgrade (0.778 → 0.8), blocked for want of a more capable judge.
3. Semantic-drift detection beyond polarity-flip (§2.3).
4. ADR-0010's named embedding-retrieval upgrade.

**And it is load-bearing beyond features.** `CLAUDE.md` invariant 6 forbids sending partner
data to a third-party model. The privacy guarantee currently rests entirely on
"deterministic-only." Earlier ADRs reference local Ollama as a future option; **it is not
implemented**, so the second half of the promise has no code behind it.

### 2.2 Research anchors (correctly unbuilt, TRL 1–3, grant-fundable)

- **Span-selection ranker** — to replace hardcoded lexical markers with boundary
  prediction, addressing §1.4 and §1.5. Nothing exists.
- **Semantic-drift entailment** — drift v0 is polarity-flip only; value-swap was closed for
  *curated closed sets* only. Open-paraphrase antonyms ("gradual" vs "immediate") need
  WordNet or an NLI cross-encoder. Not built.
- **Conformal judge calibration** — would convert judge point-scores into intervals with
  coverage guarantees. Prerequisite nobody has named: the judge must first emit an ordinal
  or a logprob; it currently emits neither.
- **A better in-force signal** (§1.2). Candidates recorded: owner intent, per-directory
  policy, the reviewer's own history. Per-directory policy is a declaration rather than an
  inference and is the cheapest to try.

### 2.3 Cryptographic and structural gaps

- **zkVM ↔ attestation join** (§1.3) — each half exists, the binding does not.
- **Out-of-band root distribution** — the Merkle root is a commitment, not an authenticity
  claim; a consumer taking the root from the same gateway has gained nothing.
- **Cross-party log witness / gossip** — no external log server. The transparency log gets
  none of the properties real CT gets from auditors.
- **ADR-0018 key-signing binding** — referenced as the upgrade path by S-X3, S-X5 and S-M1
  simultaneously. See §8 Chain A.
- **AES-256-GCM at rest — nothing.** Tokens are `0600` files, gateway sessions are HMAC.
  Recorded as a real gap needing its own ADR.
- **Bi-temporal journal** — no valid-time vs transaction-time split.

### 2.4a Brain size ceiling — the hosted gateway cannot serve a real corpus

Found 2026-08-01 by attempting it. `praxis push` of the actual local brain
(**193,140 claims / 215,159 entities**) is rejected **413 Request Entity Too Large**.

| | |
|---|---|
| Cloud Run request body cap | ~32 MB (the real limit) |
| `PRAXIS_MAX_BRAIN_BYTES` | 2 GiB (the configured limit — unreachable) |
| Brain that does push | 220 KB / 228 claims |
| Real corpus vs what fits | **~850× too large** |

The two limits disagree by ~64×, so the documented ceiling is meaningless and the
operative one is undocumented. **No material may claim the hosted gateway serves a
company-scale brain** — what is demonstrated is a 228-claim one. Unbuilt fix:
chunked/resumable upload, or push to GCS directly and have the gateway read the blob
rather than receive it in a request body.

### 2.4b The kernel/client fork is user-visible, not just internal

Run in the *same directory*, `praxis build` (client) and `python -m praxis.main build`
(kernel) produce **different artifacts**: 193,140 claims and 1 certified skill vs 228
claims and 2. Same command name, same cwd, different pipeline — and nothing in either
surface says so. Workaround: build with the kernel, then `PRAXIS_BRAIN_DIR=<dir> praxis
push`, which `container.get_brain_dir()` honours. Related traps on the same path: the
manifest workspace id is `spike`, so `--workspace` is mandatory or the push orphans
itself; and without `--keep`, push deletes the local brain.

### 2.4 Product and platform gaps

- **`DELETE /workspace`** — no route; test-workspace cleanup required manual bucket surgery.
- **Multi-tenant store** — `cloud/store.py:BlobStore` and `cloud/ratelimit.py` are both
  single-tenant by design and **would need replacing** before paid GA.
- **Linear connector** — not implemented. Needs a new OAuth provider profile *and* a
  GraphQL client; only Jira reuses `oauth_core.ATLASSIAN`.
- **`build_default_registry` has no caller in `src/`** — the whole tree-sitter provider
  (S-G1 + S-G2) is reachable by API but by no `praxis` command.
- **DORA Phase 0** — never run. ADR-0019 §6 specifies it fully, with a kill criterion: if
  the existing certified-skill pipeline already expresses DORA clauses with no new code,
  the "Orchestrator" collapses to a content pack. That collapse is a legitimate outcome.
- **SS-ZKR** — Phase 0 asks whether more than one agent routing node exists in production.
  As of ADR-0019: **no**. Premature until a multi-agent surface exists.

### 2.5 Carried bugs (real, unfixed, recorded)

- Kernel `src/praxis/cloud/client.py` has the same `tarfile.extractall(filter="data")`
  defect that was fixed in the client repo. Recorded verbatim as **"Carry it."**
- `core/git.py commit()` runs `git commit` with `check=False`, swallows the error and
  **returns `True` regardless** — a live silent failure on any machine without a git
  identity.
- Kernel `_search_substring` fallback carries the same ubiquitous-term flaw fixed in the
  client; scoped out as praxis-cli-only.
- `commands/init.py:32` forbidden-roots list is hardcoded `/etc /usr /sys /proc` — no
  `/bin`, `/boot`, `/sbin`, `/var`, `/lib`.
- `config set` on an unknown key prints `✗ Error:` and **exits 0**.
- Findings 3/25 and 18 were fixed with **no regression test** and can silently regress.
- The no-`--remote` `praxis login` still calls the dead `api.praxis.in` endpoint.

---

## 3. Narrowed gates — built and green, never touched a real external system

The standing generalization, recorded at S-K4: **a gate met against a documented-payload
fake buys protocol correctness, not integration correctness.**

| Sprint | What is fake | What converts it |
|---|---|---|
| S-K2 | Google/Atlassian token endpoint is a local stdlib fake; **no consent screen ever run** | register a real client |
| S-K3 | Confluence — `ATLASSIAN.client_id` ships empty, **no real space touched** | founder registers a public 3LO client |
| S-K4 | Slack — local fake; a *real* workspace run produced **0 entities / 0 claims** (all 7 messages were `channel_join`) | a workspace with real discussion |
| S-K5 | Jira — **no real site touched**; fake serves documented v3 shapes | credentials |
| S-IN3a | FIDO2 — **no physical key on the build machine**; CTAP-HID path has never executed; tests drive a *software* authenticator | plug in a key, touch it once |
| S11 / S12 | GitLab / Bitbucket live fetch smoke-untested | partner credentials |
| ~~S-R9 / S-R10 / S-F~~ | **CLEARED 2026-08-01.** The whole capstone ran against the deployed gateway: `login` (GitHub device flow, authorized in a browser as @GowipeNo1) → `push` → `pull` ("Pulled and verified", root identical to the pushed root) → `whoami` → `ask` → standalone verify (5/5, exit 0). Nothing on this row is a fake or a local stand-in any more | — |

**Additional narrowings:** Slack is **public channels only** and **threaded replies are not
fetched** — on a threaded channel the live ZIP is a *subset* of a manual export. Jira
ingests only `summary`/`description`/`created` plus comments — no status, labels,
transitions or attachments. Bitbucket fetch is **first-page-only**. S-X4's clause 1 stands
in two isolated subprocesses for two machines — **OS and interpreter build are not varied**.

---

## 4. Honest limits shipped with a green gate

These are not defects. They are correctly-scoped systems whose boundaries must not be
overstated. Each pairs with a claim-ban in §9.

**The identity chain — one operator can be anyone.**
- **S-X3:** the hash-chained log proves **self-consistency, not authorship**. Whoever can
  write the file can rewrite it from entry 0 and it still verifies. Selective edits are
  caught; a wholesale forge is not. **A truncated tail is invisible** without a pinned head.
- **S-X5:** quorum raises the *number of identities required*, not the strength of any one.
  One operator holding the store can approve as alice and then as bob and it verifies. This
  defeats unilateral certification by a distinct person, not impersonation of the set.
- **S-M1:** attribution is only as strong as `PRAXIS_IDENTITY`/the local profile, so one
  operator can execute as any name. Only the gateway's GitHub session `sub` is
  authenticated. **Pre-S-M1 rows carry no actor and read as `unattributed` forever.** The
  identity never enters the ADR-0008 telemetry counters, so **no aggregate exists anywhere**.
- **S-R4:** `approved_by` is whoever holds the local profile — attributable local identity,
  not cryptographic non-repudiation.

**The seal proves commitment, not authenticity.**
- **S-X1/S-X2:** the Merkle root is a commitment. A consumer taking the root from the same
  gateway has gained nothing. **Never call hosted serving "trustless."**
- **S-X4:** the attestation verifies **only for a party with source access** — it is not a
  zero-knowledge proof and must never be described as one. `--cache` inputs are digested by
  directory sweep, a **superset** of what is compiled. `config.deterministic` is false
  whenever a judge/backup env var was set, so `--recompute` fails outright rather than
  comparing.

**Serving and membership.**
- **ADR-0006:** anti-retention, **not unbreakable DRM**. Served content reaches the IDE, so
  a determined live-session user can capture what they are shown. A chosen trade.
- **S-M2:** `members.json` read-modify-write is thread-safe but **not cross-process
  atomic** — two gateway instances on one store, and a concurrent add can resurrect a
  just-removed member. **Removal revokes authorization, not possession**: a brain already
  pulled stays on that member's disk. Both routes are session-mode only.

**Extraction and structure.**
- **S10:** `calls` edges are **name-based** (0.9 confidence, no scope resolution). There is
  **no natural-language summary of what code does**. SourceChunker splits at any
  `def`/`class` line, so indented method chunks fail `ast.parse` and degrade to a regex path
  where a bare `class Foo(Bar):` loses its base.
- **S-G3:** 78% saved on a clean fully-tracked checkout, but only **~10% on the live praxis
  worktree** (110 of 170 doc paths are untracked, and untracked paths are never reusable).
  **The default `praxis build` corpus `data/cache/ruff` is gitignored, so diff-scoping does
  not apply to the default path at all.** It skips **extraction, not ingest**.
- **S-R5:** bulleted rules in one blank-line block share that block's line range.
  Cross-repo/stdlib base classes remain name-only edges.
- **S-K2:** Atlassian publishes **no OAuth 3LO revocation endpoint** — `revoke_url=None`.
  Windows `chmod` only toggles read-only, so `0600` is POSIX-only and real protection is the
  `%USERPROFILE%` ACL.

---

## 5. Founder-gated — waiting on a human, not on engineering

**Unblocks a chain (do these first):**
- **The FIDO2 touch.** One physical action. Unblocks Chain A — see §8.
- **Atlassian 3LO client registration** — converts S-K3 from narrowed to met.
- **`PRAXIS_CORE_TOKEN` repo secret** — the 3.10–3.14 CI matrix is red on all five
  Pythons without it (both repos private).
- **Production redeploy + `gcloud auth login`** — the deployed-gateway clause, blocked on
  an interactive auth.

**Corrections owed to third parties:**
- **eldrion.in/docs redeploy** — the site still publicly states the telemetry opt-out does
  not work. False since S-R3.
- **Kenesis status** — praxis was sent 2026-07-28; installation, usage, brain build,
  skill execution and consent are all unconfirmed.

**Filings and materials:**
- Incorporation → DPIIT ordinary → provisional filing → DPIIT deep-tech (see §10).
- **≥3 real attributed engineering-leader quotes** and a **60–90s screen recording** —
  cannot be produced by any praxis process. Customer-discovery respondents are anonymized
  ("Person 1/2") and are **not usable** for attributed quote slots.
- Whether to purge eldrion's loose wheels/exe from `public/dist` (real artifacts).

**Demand-gated — build only if a partner asks:** S-K6 (Drive/Gmail), S-M3 (live
co-presence; the scope-honesty probe asks whether two people ever need to steer one agent
run — the RFS asked, no user has).

**Scope decisions already recorded, do not re-litigate:**
- **S-ZK1 — CLOSED by founder call 2026-07-31.** Presented with the two conflicting
  re-scopes, the founder chose neither. A scope decision, not a probe result. Reopening
  needs a fresh founder call that also picks the scope.
- **Physical-world / field-ops** — a different company, not an extension.
- **Self-hosted-gateway divergence** — `CLAUDE.md` invariant 6 and ADR-0006 promise a
  self-hostable gateway and the code delivers one, while the GTM stance is hosted-only.
  Amending a frozen invariant is founder territory. Flagged, not touched.

---

## 6. Deferred YAGNI

Parked deliberately. Listed so nobody rediscovers them as bugs.

S-G track trio (structured skip/error reporting, per-file memoization, pipeline index
lock) · Slack `conversations.replies` · Bitbucket/GitLab `next` cursors · per-bullet
documentation anchors · pnpm/lerna workspace files · `Mcp-Session-Id` management ·
multi-instance AuthStore consistency and DR/backup · routing docstrings to
`ConversationCompiler` for the stated "why" · collapsing `_slug`/`_slugify` into
`flatten_repo_slug` (different semantics; risks the ADR-0003 seal) · irregular passive
participles in the process-verb inventory · a small local embedding for `_CANON` synonym
generalization (declined to keep the distiller model-free) · porting kernel thread
connectors into praxis-cli · deleting `services/desktop_extension_service.py`
(unreachable-shipped harvested client code — a founder judgement, not a gate breach).

---

## 7. Document contradictions

### 7.1 Resolved in S-IN1b (`668852c`, 2026-07-31)

| # | Was | Now |
|---|---|---|
| 1 | `PROVISIONAL_DISCLOSURE.md` §9 asserted "no implementation in either repository" for four probes; **three had shipped code**. Attorney-facing and materially false. | §9 names each probe's path, measured outcome, and that three of four failed their gates. **Enforced** by `tests/test_disclosure_traceability.py`. |
| 2 | No Section 3(k) argument, only effect language. | §8a added — technical problem → technical solution, claim drawn to the interlock. |
| 3 | flask precision published as **0.091** in four YC docs. | **0.058** everywhere, traced to `tests/test_conversation_precision.py:157`. **No recorded measurement supports 0.091** — it was wrong, not merely stale. Now blocked from filing-bound docs by test. |
| 4 | "1,495 tests", "10 ADRs" in government-form and investor drafts. | 558 kernel (verified) + 1,213 client (recorded S-M1); 24 ADRs. |
| 5 | `registration_answers.md` claimed the design partner was **onboarded 2026-07-27**. | Sent 2026-07-28; installation and usage never confirmed; the form now says zero confirmed users. |
| 6 | S-ZK1's three-way scope contradiction. | Closed by founder call; recorded in `docs/SPRINTS.md`. |

### 7.2 Open

| # | Contradiction | Severity |
|---|---|---|
| 7 | **ADR-0017 still cites 0.091** in its historical text. Outside the filing-bound scope the new test enforces; amending an accepted ADR is a founder call. | Medium — a future session may cite it |
| 8 | **Patent-timing three-way** between `plan.md`, `DEEPTECH_EXECUTION_PLAN.md` and `research_strategy.md`. | Medium |
| 9 | `DEEPTECH_EXECUTION_PLAN.md` assumes the probes would produce **positive** evidence. Three failed. The plan's framing needs inverting — the failures *are* the evidence. | Medium |
| 10 | **YC form claims "PyJWT and cryptography for auth"** — neither is imported anywhere. Real story is stdlib HMAC. **Already submitted to the live form**, so a local edit does not retract it. | Medium |
| 11 | `PONYTAIL-DEBT.md` lists 6 markers; a grep finds 26. Untracked and stale. | Low |
| 12 | `SESSION_NOTES_2026-07-29.md` uses stale Year-2 framing for work pulled into Year 1. | Low |
| 13 | `positioning.md`'s "not a memory layer" differentiator needs rewriting; blocked by S-R2's rule that no doc edit lands without a green sprint gate. | Low |
| 14 | Source description claims **57 MCP tools**; **16** ship. | Low |
| 15 | eldrion-os figures (141k entities, v1.9.x, 5 connectors) marked "confirm at submit"; only the 111,678 claim count is live-verified. | Low |

### 7.3 Untracked loose ends (repeated verbatim at the close of nearly every sprint)

`.gitignore` · `docs/yc/` edits · `PONYTAIL-DEBT.md` · `docs/SESSION_NOTES_2026-07-29.md` ·
`docs/STRATEGY_5Y.md` · the rest of `docs/itnt/` (`research_statement.md`,
`research_strategy.md`, `research_and_product_roadmap.md` — deliberately left untracked in
S-IN1b) · `tools/startupindia-deeptech-agent/`.

---

## 8. Cross-ADR dependency chains

Where one ADR's honest limit waits on another ADR's unbuilt mechanism.

**Chain A — everything non-repudiable waits on one physical touch.**
`ADR-0018` (key signing) ← blocks → S-X3 log authorship (§4), S-X5 quorum strength (§4),
S-M1 execution attribution (§4), and attestation signing. **One key, one touch, four
limits.** Highest unblock-per-effort in the entire ledger.

**Chain B — zkVM and attestation are mutual halves.** The receipt binds a digest the
verifier never sees (§1.3); the attestation verifies only with source access (§4). Joined,
they might cover each other. Unbuilt, and gated on §1.3's cost problem regardless.

**Chain C — root distribution.** S-X1/X2's commitment-not-authenticity limit needs
out-of-band root distribution (§2.3), deferred from both sprints to S-X3, which did not
deliver it.

**Chain D — the classifier gateway.** S-ZK1 ← sensitivity-by-meaning classifier ← **local
model (§2.1)**. Currently severed at the local model, which does not exist.

**Chain E — in-force signal.** S-NS1 and S-X6 both ← a better in-force signal (§2.2) ←
S-IN3c's failure (§1.2). Both held closed on the same missing signal.

**Chain F — unrun Phase 0s.** DORA and SS-ZKR (§2.4). DORA's is runnable today; SS-ZKR's
answer is currently "no."

**Chain G — ADR-0013 residue.** Core/CLI unification cleanup outstanding.

**Chain H — three identity surfaces, no unifying ADR.** Local profile
(`PRAXIS_IDENTITY`), GitHub Device Flow (ADR-0007), and hardware key (ADR-0018,
implemented but never touched). Their authorization boundaries are not reconciled anywhere.

**Chain I — OAuth residue.** Drive/Gmail were promised an ADR that does not exist;
Atlassian has no revocation endpoint; `praxis auth login --provider` deviated from
ADR-0011 §6's settled surface (recorded, not silent).

---

## 9. Standing claim-bans

Each holds until the item beside it is closed. Breaking one is an invariant-3 violation.

| May not claim | Until |
|---|---|
| A zk-MCP gateway, or any gateway, exists | a gateway ships (§1.1) |
| zkVM-verified compilation | §1.3's cost and binding problems resolve |
| Structural/AST convention verification works | §1.2's in-force signal clears |
| Hardware-key certification is *exercised* | the physical touch happens (§3) |
| Confluence / Jira / Slack / GitLab / Bitbucket ingest is *exercised* | a real system is touched (§3) |
| Linear is supported | it is implemented (§2.4) |
| Hosted serving is "trustless" | out-of-band root distribution exists (§2.3) |
| The hosted gateway serves a company-scale brain | the 32 MB push ceiling is lifted (§2.4a) |
| The attestation is "zero-knowledge" | never — it requires source access (§4) |
| The transparency log is non-repudiable against its own holder | ADR-0018 binding (Chain A) |
| Quorum is multi-party non-repudiable | ADR-0018 binding (Chain A) |
| Any design partner is onboarded, active, or using praxis | usage is confirmed (§5) |
| A measured speedup on the default `praxis build` | the default corpus is not gitignored (§4) |
| A measured `external`-bucket reduction on the donor tree | a repo with a real manifest (§1.5) |
| A praxis DPA covering Slack ingest | one exists (it does not) |
| A live Slack workspace produced certified skills | one does (the real run yielded 0 claims) |

---

## 10. Recommended order

**P0 — falsehoods in front of external parties.** Hours each, zero engineering.
Six of these were closed by S-IN1b (§7.1). Remaining: #7, #10, #14 in §7.2, and the
eldrion.in/docs redeploy (§5).

**P1 — the product's defining unknown.** §1.4. ~~Either the span-selection ranker closes the
corpus-shape dependence, or the ICP narrows to structured-docs repositories.~~
**ANSWERED 2026-08-01 — founder narrowed the ICP (ADR-0025).** The ranker becomes the stated
research programme and the deep-tech filing's unresolved technical uncertainty; the negative
result is the evidence. What P1 leaves behind is **S-ICP1**, the onboarding pre-check that
makes the narrowing a mechanism instead of a slogan.

**P2 — one physical action.** Chain A. Plug in a FIDO2 key and touch it once; four recorded
limits in §4 lift together.

**P3 — the keystone build.** §2.1, the local-model path. Unblocks four downstream items and
makes the documented privacy guarantee true rather than half-true.

**P4 — integration reality.** §3. Each row converts with one founder action or one live run.
The deployed-gateway capstone is the single highest-value one, because it is also the demo.

**P5 — research anchors.** §2.2, each with its own ADR, probe and kill criterion.

**P6 — do not reopen without new evidence.** The zk proof path (cost-killed), S-NS1
(precondition failed), SS-ZKR (no multi-agent surface), S-ZK1 (founder-closed).

**P7 — carried bugs.** §2.5. Small, real, and embarrassing if found by someone else.

### Filing sequence (recorded so it is not rediscovered)

**Incorporate → DPIIT *ordinary* recognition → file provisional → DPIIT *deep-tech*.**
Ordinary recognition is what qualifies the startup fee schedule on Form 28; filing before
holding it is money spent for nothing. The deep-tech sub-category then cites the filed
provisional plus §1's negative results as evidence of unresolved technical uncertainty.
