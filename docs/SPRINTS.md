# Praxis Sprints — criteria loaded by /sprint <id>

One sprint per session. Every sprint: restate the Gate first, eval-first, /faithcheck green + commit at the gate. Frozen invariants + gate rules: `CLAUDE.md`. Session bridge: `SHARED_TASK_NOTES.md`.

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
