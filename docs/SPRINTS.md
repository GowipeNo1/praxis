# Praxis Sprints — criteria loaded by /sprint <id>

One sprint per session. Every sprint: restate the Gate first, eval-first, /faithcheck green + commit at the gate. Frozen invariants + gate rules: `CLAUDE.md`. Session bridge: `SHARED_TASK_NOTES.md`.

---

## YC push (7-day) — ACTIVE track: YC1→YC5

7-day sprints to make praxis YC-ready + strictly better than eldrion-os (submission ~2026-07-29). **Product model = hosted SaaS:** each customer's compiled company-brain lives + is served from **our cloud**; LLM path stays self-hosted Ollama (ADR-0004). Full plan — donor triage, agentic build harness, model+effort routing — in `~/.claude/plans/lets-update-the-eldrion-streamed-sunset.md`. These **re-scope the YC-relevant halves of S5 (second-repo), S7 (chat connector), S8 (hosting) forward**; the longer-horizon halves (100-eval hardening + drift v0, onboarding wedge, multi-tenant team layer, commercial) become the **post-YC backlog** (S5/S6/S8/S9 below stay as reference; renumber S10+ later). Two tracks run in parallel: **corpus (YC1→YC2)** ∥ **surface (YC3→YC4)**, converging at YC5. Guardrails: faithfulness first (ADR-0001), honesty blacklist never harvested, eldrion-os/eldrion-cli read-only (copy/read, modify neither), proprietary throughout.

### YC1 — Multi-repo corpus depth

- **Goal:** grow the certified corpus to ≥3 total real public repos — prove the pipeline generalizes beyond ruff with zero new connector code.
- **Work:** point `connectors/github_threads.py` + `history/git_history.py` at 2 more real public repos; probe a bounded sample each → baseline precision-judge + faithfulness → full extract → distill → certify.
- **Reuse:** existing connectors + `ConversationCompiler` + distiller + `praxis build`, unchanged (different repo args).
- **Gate:** faithfulness 100% per repo (`test_conversation_faithfulness` RUNS, not skips); precision-judge ≥ S1 baseline on a small labeled sample per repo **without ruff-specific prompt changes**; ≥1 certified skill per new repo; suite green. Commit.
- **Env:** `GEMINI_API_KEY` for judged skills (spike backend only; product path = Ollama), `PRAXIS_LLM_MIN_INTERVAL=4`.

### YC2 — New source type (chat), independent of Slack

- **Goal:** add a chat connector (new source *type*) without depending on Slack's proprietary API or any private workspace.
- **Work:** clone `github_threads.py` shape → ingest an **OSS chat (Zulip)**: fetch → cache → per-message `ChunkContract` w/ permalink → `language="conversation"`. Demo on a real *public* archive (`rust-lang`/`leanprover`/`python`.zulipchat.com); in production the customer's chat is ingested into our cloud pipeline.
- **Reuse:** `github_threads.py` structure verbatim; `ConversationCompiler` + `test_conversation_faithfulness` unchanged.
- **Tooling:** `zulip` PyPI client (Apache-2.0 — verify LICENSE at adoption, rule 8) or plain REST `GET /api/v1/messages`. Do NOT build a chat app (YAGNI). Do NOT harvest eldrion's connectors (fake stubs, no permalinks).
- **Gate:** chat claims carry resolvable permalinks; faithfulness RUNS green on the chat corpus; ≥1 certified skill of the new type; zero Slack-API/third-party-model dependency; honesty note records archive + sample. Commit.

### YC3 — praxis-cli (reuse the eldrion client)

- **Goal:** a rebranded `praxis-cli` serving a praxis brain over MCP to an IDE (compat is free — the two `artifact.py` are byte-identical, so `load_artifact(verify=True)` accepts a praxis brain unchanged).
- **Work:** copy `eldrion-cli/surfaces/cli/` → `F:\Desktop\praxis-cli` (NEW repo); rebrand **user-facing strings only** (`eldrion`→`praxis`, `~/.eldrion`→`~/.praxis`, `ELDRION_*`→`PRAXIS_*`, MCP entry); repoint `get_brain_dir()` → `~/.praxis/brain`; `connect` targets local stdio now (hosted URL in YC4).
- **Reuse:** the entire eldrion-cli CLI; praxis `history/git.py` (already byte-identical to the client's `core/git.py`).
- **Tooling / guardrail:** **never touch** `PROTOCOL_VERSION="2024-11-05"` / `BRAIN_FORMAT_VERSION` / `BRAIN_SCHEMA_VERSION` (compatibility contracts). eldrion-cli + eldrion-os stay UNMODIFIED (copy/read only).
- **Gate:** `praxis-cli mcp` serves ≥1 certified skill with clickable permalinks; `praxis-cli connect` writes an idempotent Claude-Code MCP entry; `search`/`graph`/`status` work; praxis-repo `/faithcheck` green. Commit (praxis-cli repo).

### YC4 — Hosted praxis cloud (write ADR-0004 first)

- **Goal:** each compiled brain stored + served from **our cloud** over a public hosted MCP URL — the hosted-SaaS proof.
- **Work:** write ADR-0004; deploy a **lean, real** service to a light host (Fly.io/Railway/Cloud Run): brain storage (bucket/volume) + HTTP/SSE MCP gateway + deploy config. `praxis push` uploads the sealed brain; the gateway serves it. Single-tenant (our own brains) is fine for the demo.
- **Reuse:** harvest the *shape* of eldrion `cloud/mcp` (HTTP-MCP gateway — praxis's `mcp_server.py` is stdio; the gateway is the remote layer), `cloud/storage`/`artifact` (brain storage), `cloud/deploy`. Build lean — do NOT port the 6,729 LOC.
- **Tooling:** host's managed secret-store for tokens (never in files). FastAPI (MIT)/Uvicorn (BSD) if a web layer is needed.
- **Gate:** a locally-compiled brain is pushed to our cloud + served from a public MCP endpoint (not localhost); an agent connects to that URL + executes the certified skill w/ clickable permalinks; `brain_hash`/`verify` preserved through the round-trip; secrets in secret-store. Commit.

### YC5 — Ship

- **Goal:** record the demo off the hosted brain, finalize `docs/yc/` to the hosted-SaaS framing, submit.
- **Work:** record ~75s video (`demo_script.md`) through praxis-cli off the hosted cloud; update `positioning.md`/`application_answers.md`/`metrics.md` to hosted-SaaS (brain hosted+served by us; Ollama-in-cloud = no third-party model; margin = hosting+serving, never token-arbitrage); confirm every number real.
- **Reuse:** S4 docs + gate `tests/test_yc_gate.py`; the multi-source hosted brain from YC1–YC4.
- **Model routing (this build):** Haiku=mechanical, Sonnet=impl/eval/number-verification, Opus=design/root-cause, **Fable=persuasive pitch prose** (framing *around* Sonnet-verified numbers; Fable never originates a number).
- **Gate:** 4 `docs/yc/` docs + `demo.mp4` exist; `grep docs/yc/` zero superiority/jitter; ≥3 real attributed eng-leader quotes; demo shows a certified skill executed in a real IDE off the hosted, multi-source brain. Submit.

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
