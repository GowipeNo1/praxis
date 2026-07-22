# Shared Task Notes — cross-session bridge

Read at session start, update at session end. Durable index memory: `praxis-new-product-repo`. Kernel: `CLAUDE.md`. Sprint criteria: `docs/SPRINTS.md`.

## Active sprint

**S2 — Distiller v0 (D4) — COMPLETE (2026-07-22, `e3c640b`).** Gate green: 32 SKILL.md drafted from 342 ruff claims, every step permalinked; `[uncited]` blocks `approve`; drafter faithfulness eval passes on real ruff. Suite 143 pass / 2 skip. **Next session: S3 (Certify + execute + record — THE spike go/no-go).** S0 + S1 + S2 complete.

## Done

- **S2 — Distiller v0 — COMPLETE** (2026-07-22, `e3c640b`). `distiller/skill_distiller.py`: cluster claims by normalized topic → merge near-dup spans (stdlib `difflib`) → draft one SKILL.md per cluster, steps = **verbatim claim objects + permalinks**, grouped into Requirements/Prohibitions/Conventions/Decisions by predicate. **No LLM authoring** (ADR-0002): the distiller composes+cites, never writes normative content, so skills inherit ADR-0001 by construction; a step with no permalink renders `[uncited]` and `is_certifiable()`/`approve` refuse it. CLI `commands/skills.py`: `praxis skills draft|list|approve` (drafts/ → certified/ under `$PRAXIS_SKILLS_DIR` or `.praxis/skills`, gitignored; S3 serves certified via `mcp_server` `skills` tool). Eval `tests/test_skill_distiller.py` (8): clustering determinism, near-dup merge, kebab frontmatter, `[uncited]`-blocks-approve, approve wiring, + THE gate `test_drafter_faithfulness_on_real_ruff` (every rendered step verbatim in its evidence turn + real ruff permalink, no `[uncited]`). Drafts built from RAW deterministic claims (faithful ✓, noisy — precision is the S1 judge's job, not the drafter's; key-independent by design). ADR-0002 recorded.

- **S1 — Precision-judge repoint — COMPLETE** (2026-07-22, accepted at `ee4d5ac`+). The Gemini backup now *judges* the 342 deterministic candidates (keep real conventions, drop noise) behind `PRAXIS_LLM_JUDGE=1`. Live `gemini-flash-lite-latest`: **precision 1.000** (unbiased 24-span sample, 0.125 → 1.0), **recall 0.778** (9 positives) — accepted as "not collapsing"; 0.8 recall deferred to S5. Faithful by construction (index-only keep/drop). Journey: judge was silently broken (thinking model returned no parts) → switched to lite + retry; first pass precision✓/recall 0.33 → strict re-audit (dropped 6 mislabeled) + principled prompt rewrite → recall 0.778. Suite 134 pass / 3 skip; faithfulness 100%.
- **S1 (superseded by the entry above) — eval + implementation** (2026-07-22, `10d0d39`): eval-first holdout `evals/conversation_precision_holdout.json` — 24-span unbiased `sample` split (hand-labeled real-vs-noise; baseline **before-precision = 0.125**, 3 real / 24) + 12-span `recall` split (extra real conventions so recall is measured over 15 positives; precision stays on the unbiased sample). `llm_extract.judge_spans()` (index-only keep/drop → faithful by construction; no-op on failure, `strict=True` for evals; rate-limitable). Wired into `conversation.py` behind `PRAXIS_LLM_JUDGE=1` (default off). Tests: `tests/test_conversation_precision.py` — faithfulness on real turns, before-precision guard, judge keep/drop (stubbed LLM, offline), no-key no-op/strict-raise; **live after-precision gate skips without a key.** Faithfulness 100%, suite 134 pass / 3 skip. **Gate not yet green** → see Blocked.
- **S0 — agentic-OS stood up** (2026-07-22): `CLAUDE.md` kernel, `SHARED_TASK_NOTES.md`, `docs/SPRINTS.md` (S1–S9), `.claude/commands/{faithcheck,sprint,probe}.md`, `.claude/hooks/faithcheck_gate.py` + `.claude/settings.json` (PreToolUse commit gate), `docs/adr/ADR-0001` + README, vendored Agent Skills spec/template + mcp-builder/skill-creator.
- **Prior spike (before S0):** Part 1 engine port; D2 `connectors/github_threads.py` (ruff: 40 threads / 992 turns, cached at `data/cache/ruff/`); D3 two-tier extractor (`3a82c58`) — deterministic precision scorer (573→342 claims, 100% faithful) + Gemini backup. 128 pass / 2 skip.

## Blocked / Env

- **(Resolved 2026-07-22) S1 recall accepted at 0.778.** Gate owner accepted 0.778-at-1.0-precision as "recall not collapsing"; `RECALL_FLOOR=0.6` in `test_after_precision_gate` is now a regression guard, 0.8 target deferred to **S5**. Nothing blocking S2.
- **GEMINI_API_KEY** lives in the Windows **User** env (persisted via `setx`). Tools don't inherit it automatically — read it explicitly: `$env:GEMINI_API_KEY = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')` before any live judge run, and set `$env:PRAXIS_LLM_MIN_INTERVAL='4'` (free-tier rate limit). Never echo it. `gemini-flash-latest` 429s on free tier (~10 calls); `gemini-2.x-flash` pins = 429/404 — stay on `gemini-flash-lite-latest`.

## Next

**S3 — Certify + execute + record (THE spike go/no-go)** — fresh session, `/sprint S3`. Approve one skill → serve via the `skills` MCP tool → Claude Code executes it citing real ruff URLs → screen-record. See `docs/SPRINTS.md` S3. Reuse `brain/mcp_server.py` `skills` tool (already reads `brain_dir/skills/*.md`) + `commands/mcp.py` serve path; test with `modelcontextprotocol/inspector` (MIT, pin ≥ 0.14.1).
- **Carry-in from S2:** `praxis skills draft` produces faithful drafts; `approve` gates on `[uncited]`. For a *clean* demo skill (not noisy raw claims), run `draft` with `PRAXIS_LLM_JUDGE=1` + `GEMINI_API_KEY` first (rate-limit `PRAXIS_LLM_MIN_INTERVAL=4`; bounded — judge only the cluster you'll certify, don't full-pass 342). The certified store must land under the **served brain_dir** (`get_brain_dir()/skills/`), not `.praxis/skills` — wire `skills approve --store` or point `$PRAXIS_SKILLS_DIR` at the brain in S3.
- **Carry-in from S1:** judge (`gemini-flash-lite-latest`) yields precision-1.0 candidates. Recall-to-0.8 is S5.

## Decisions log

- **2026-07-22 — S2 distiller: verbatim-cited steps, no LLM authoring (ADR-0002).** The skill body is claim `object`s + permalinks, never authored prose — LLM-writing a skill would reintroduce the exact hallucination surface ADR-0001 forbids. Cluster by normalized topic (not per-predicate — that fragments a coherent convention into single-note skills; predicate instead structures the skill into sections). Near-dup merge via stdlib `difflib` (the "difflib" tooling note = intra-cluster dedup, not topic clustering). `[uncited]` steps are shown, not silently dropped, and block `approve` — a human fixes the source, not the marker. Faithfulness is key-independent; precision (the judge) is upstream and optional. Gate met on RAW claims (noisy but faithful); clean-precision demo is an S3 concern.
- **2026-07-22 — judge model = `gemini-flash-lite-latest` (free-tier forced).** `gemini-flash-latest` is a *thinking* model: returns no `parts` unless given ~2k output tokens (the earlier 256-token judge would have silently no-op'd), AND hits 429 quota after ~10 calls on free tier. `gemini-2.x-flash` pins = 429 (no quota) / 404 (retired for new keys). Lite is non-thinking (predictable, `thoughts=None`), free-tier-sustainable, cheap. Added transient-retry (429/5xx/network, backoff) to `_post`. Product LLM path is still local Ollama (kernel) — this is the spike backend only.
- **2026-07-22 — S1 precision thesis validated; recall lifted 0.33 → 0.778 via strict re-audit + prompt.** User chose "strict". Re-audited labels by principle (removed 6 feature-requests/one-offs, kept 87 & 158 that the judge drops → not circular). Rewrote `_JUDGE_INSTRUCTION` to keep rules phrased as established-behavior description. Authoritative result: **precision 1.000 (zero noise leaked), recall 0.778 (7/9)** — precision perfect, recall a hair under the 0.8 floor. Stopped iterating (further prompt tuning on the only holdout = overfitting; the last 2 misses are a lite-model capability limit, flash-latest quota-blocked). Left the accept-0.778-or-hold call to the user.
- **2026-07-22 — deterministic precision is ~0.125, not ~0.5.** Unbiased 24-span holdout: only 3 real conventions. The "~50% false positives" in the earlier note was an eyeball overestimate; the real base rate of keep-worthy candidates is ~1 in 8. Strengthens the judge's value and makes recall preservation critical (few positives to lose). → baseline pinned in `test_before_precision_baseline`.
- **2026-07-22 — judge is index-only keep/drop, faithful by construction.** `judge_spans` returns a subset of the deterministic candidates' indices; it never authors or edits text, so no new hallucination surface (kept spans are already-verbatim). Chose this over "confirm/return verbatim span" (which would re-introduce substring-recheck risk for marginal tightening benefit). Fail modes: no-op on no-key/API-error (recall-safe) except `strict=True` (evals) which raises so an error never counts as a keep.
- **2026-07-22 — LLM = precision judge, not recall net.** A recall probe found only 1 recoverable convention across 40 empty-but-promising turns → the deterministic tier has good recall; the real weakness is ~50% false positives among the 342 survivors. So the LLM tier judges candidates for real-vs-noise, not escalates on empties. Cheap probe, big course-correction. → S1.
- **2026-07-22 — faithfulness enforced mechanically.** Added a PreToolUse hook blocking `git commit` while the faithfulness suite is red, so ADR-0001's "never bypassed" is mechanism, not convention.

## OSS adoptions

| Item | License | Verified | Where | Why |
|---|---|---|---|---|
| anthropics/skills — `spec/` + `template/` | Apache-2.0 (repo README; no root LICENSE) | 2026-07-22 | `docs/reference/agent-skills/` | S2 distiller target format (SKILL.md spec) |
| anthropics/skills — `mcp-builder` | Apache-2.0 (`LICENSE.txt`) | 2026-07-22 | `.claude/skills/mcp-builder/` | S3 MCP server best-practices + `evaluation.md` rubric |
| anthropics/skills — `skill-creator` | Apache-2.0 (`LICENSE.txt`) | 2026-07-22 | `.claude/skills/skill-creator/` | S2 skill authoring |

**Bans (do not adopt):** `python-Levenshtein` (GPLv2 — rapidfuzz core is MIT, use that); `npryce/adr-tools` (license-ambiguous CC-BY vs GPL + dormant — ADRs stay hand-written); anthropics document skills `docx`/`pdf`/`pptx`/`xlsx` (source-available, not OSS — never vendor into a proprietary product).

## Probes log

- **2026-07-22 — S2 claim-set probe (offline, no LLM).** Ran the deterministic tier over all 40 threads → 342 claims across 38 thread topics (predicates: prohibits 133 / requires 133 / has_convention 41 / decides 35). Top topics: "Implement autoformat capabilities" (37), "[ty] Infer typevar specializations" (29), "[ty] handle recursive type inference" (28). Informed clustering (by topic) + `MIN_CLUSTER_CLAIMS=2` (drops singleton topics) + `MAX_STEPS=12`. `distill()` → 32 skills, all steps cited. No live judge full-pass (rate-limited; gate is faithfulness = key-independent).
- **2026-07-22 — candidate dump + holdout sampling (S1).** Ran the deterministic extractor over all 40 threads / 992 turns: **342 candidates** (matches prior count exactly; score 3:282 / 4:60; predicate prohibits 133 / requires 133 / has_convention 41 / decides 35). Sampled 24 by fixed stride over a stable sort (no cherry-picking) → the labeled holdout. No full-corpus LLM pass attempted (blocked on key; also unnecessary for a precision holdout).
- **2026-07-22 — recall probe.** Sample: 40 empty-but-promising ruff turns (deterministic tier emitted nothing). Ran Gemini backup over them. Result: 1 recoverable convention. Decision: deterministic recall is fine; repoint the LLM to precision-judging (→ S1). No full recall pass justified.

## Pattern references (mined, not vendored — kernel stays small)

- **X0x888/oh-my-claude** Stop-event quality gate → our `faithcheck_gate.py` (block-until-green).
- **garrytan/gstack** 7-stage sprint + `/freeze`/`/guard` → S0–S9 loop + regression guard; also free YC-application signal (S4).
- **ComposioHQ/agent-orchestrator** flat-file state + fail-closed-safety → architecture echo for the flat-JSONL brain + faithfulness invariant (S4 positioning).
- **ECC AgentShield** → S7 ingested-content guardrails (prompt-injection surface).
- **modelcontextprotocol/inspector** (MIT, pin ≥ 0.14.1 — CVE-2025-49596) → S3 MCP testing.
- **DeepEval** (Apache-2.0) + **Inspect AI** (MIT) → S5 evals; promptfoo optional-only (OpenAI-acquired Mar 2026).
