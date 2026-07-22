# Shared Task Notes — cross-session bridge

Read at session start, update at session end. Durable index memory: `praxis-new-product-repo`. Kernel: `CLAUDE.md`. Sprint criteria: `docs/SPRINTS.md`.

## Active sprint

**S1 — Precision-judge repoint — MEASURED; precision ✓, recall ✗ (decision needed).** Key now works. Live gate: **precision ≥ 0.8 PASSED** (0.125 → ≥0.8, the core S1 thesis validated), but **recall = 0.33 (5/15) FAILED**. Diagnosis shows the recall miss is half judge-over-strictness + half loose labels (see Blocked). **Do NOT start S2.** S0 complete.

## Done

- **S1 (partial) — precision-judge eval + implementation** (2026-07-22, `10d0d39`): eval-first holdout `evals/conversation_precision_holdout.json` — 24-span unbiased `sample` split (hand-labeled real-vs-noise; baseline **before-precision = 0.125**, 3 real / 24) + 12-span `recall` split (extra real conventions so recall is measured over 15 positives; precision stays on the unbiased sample). `llm_extract.judge_spans()` (index-only keep/drop → faithful by construction; no-op on failure, `strict=True` for evals; rate-limitable). Wired into `conversation.py` behind `PRAXIS_LLM_JUDGE=1` (default off). Tests: `tests/test_conversation_precision.py` — faithfulness on real turns, before-precision guard, judge keep/drop (stubbed LLM, offline), no-key no-op/strict-raise; **live after-precision gate skips without a key.** Faithfulness 100%, suite 134 pass / 3 skip. **Gate not yet green** → see Blocked.
- **S0 — agentic-OS stood up** (2026-07-22): `CLAUDE.md` kernel, `SHARED_TASK_NOTES.md`, `docs/SPRINTS.md` (S1–S9), `.claude/commands/{faithcheck,sprint,probe}.md`, `.claude/hooks/faithcheck_gate.py` + `.claude/settings.json` (PreToolUse commit gate), `docs/adr/ADR-0001` + README, vendored Agent Skills spec/template + mcp-builder/skill-creator.
- **Prior spike (before S0):** Part 1 engine port; D2 `connectors/github_threads.py` (ruff: 40 threads / 992 turns, cached at `data/cache/ruff/`); D3 two-tier extractor (`3a82c58`) — deterministic precision scorer (573→342 claims, 100% faithful) + Gemini backup. 128 pass / 2 skip.

## Blocked / Env

- **S1 RECALL GATE UNMET — needs a definition decision, NOT a code fix.** Key works (`setx` User scope; read via `[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')`, inject into the pytest child, never echo). Run: `$env:PRAXIS_LLM_MIN_INTERVAL='4'` then `pytest tests/test_conversation_precision.py::test_after_precision_gate`. Measured with `gemini-flash-lite-latest`:
  - **Precision ≥ 0.8 PASSED** on the unbiased sample (judge lifts 0.125 → ≥0.8). Core thesis validated: the LLM judge kills discussion-noise.
  - **Recall = 0.33 (5/15) FAILED.** Per-span diagnosis (`scratchpad/diag_recall.py`): both flash-lite and flash-latest drop most positives, and they *disagree* — so it's not simple model weakness. Two mixed causes:
    1. **Judge over-strict** on real codebase rules phrased as description — e.g. drops "It is now necessary to always include the source code when passing `Message`s" and "A `pyproject.toml` now always overrides the `target-version`". A principled prompt fix could recover these, but tuning against this same holdout = overfitting (S5 wants a train/holdout split).
    2. **Loose labels** — several `recall`-split picks are really feature-requests / one-offs, not standing conventions the judge should keep: "We want to add a rule that requires calls to `pd.merge(...)`...", "We need to be able to implement bespoke rules...". The judge is arguably *right* to drop these.
  - **Model constraint:** `gemini-flash-latest` (thinking, more capable) hits **429 quota** after ~10 calls on free tier → not viable for a 36-call run. `gemini-flash-lite-latest` (non-thinking, predictable) is the only free-tier model that sustains the run. `gemini-2.x-flash` pins = 429/404. → default model is now lite (`llm_extract.py`).
  - **Decision needed (product-core, hence paused):** what counts as a certifiable convention? Strict (drop feature-requests/one-offs, re-audit labels) vs inclusive (broaden judge to keep description-phrased rules). This sets both the labels and the prompt. Do NOT re-label to match the judge (circular) or lower the recall floor (forcing green).

## Next

**Finish S1 (blocked on key, above), then STOP** — S2 is a separate session. S1 gate restated: precision ≥ 0.8 (unbiased sample), recall ≥ 0.8 (all 15 positives), faithfulness 100%, suite green.
- **Thin-positive caveat — addressed.** Added a `recall` split: 12 extra hand-picked real conventions (verbatim from `cand.json`) so recall is measured over 15 positives, not 3. Precision stays on the unbiased 24-span `sample` split (mixing the picks in would inflate the base rate 0.125→0.42 and let the judge keep 3 false positives instead of 0). Two `recall` picks are borderline (idx 14 "forbid unguarded top-level statements", idx 161 "CallOutcome carries binding errors + return type") — likeliest recall misses if the judge is strict; fine to drop to label-review if the live run flags them. S5 still grows evals 12→100.

## Decisions log

- **2026-07-22 — judge model = `gemini-flash-lite-latest` (free-tier forced).** `gemini-flash-latest` is a *thinking* model: returns no `parts` unless given ~2k output tokens (the earlier 256-token judge would have silently no-op'd), AND hits 429 quota after ~10 calls on free tier. `gemini-2.x-flash` pins = 429 (no quota) / 404 (retired for new keys). Lite is non-thinking (predictable, `thoughts=None`), free-tier-sustainable, cheap. Added transient-retry (429/5xx/network, backoff) to `_post`. Product LLM path is still local Ollama (kernel) — this is the spike backend only.
- **2026-07-22 — S1 precision thesis validated, recall is a labeling problem.** Live run: judge lifts unbiased-sample precision 0.125 → ≥0.8 (PASS). Recall 0.33 is confounded — ~half my `recall`-split labels are feature-requests/one-offs the judge correctly drops. Lesson: the positive-label rubric needs sharpening (standing convention vs request/decision/impl-detail) *before* recall means anything. Deferred the sharpening + prompt work rather than overfit the only holdout. → see Blocked decision.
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

- **2026-07-22 — candidate dump + holdout sampling (S1).** Ran the deterministic extractor over all 40 threads / 992 turns: **342 candidates** (matches prior count exactly; score 3:282 / 4:60; predicate prohibits 133 / requires 133 / has_convention 41 / decides 35). Sampled 24 by fixed stride over a stable sort (no cherry-picking) → the labeled holdout. No full-corpus LLM pass attempted (blocked on key; also unnecessary for a precision holdout).
- **2026-07-22 — recall probe.** Sample: 40 empty-but-promising ruff turns (deterministic tier emitted nothing). Ran Gemini backup over them. Result: 1 recoverable convention. Decision: deterministic recall is fine; repoint the LLM to precision-judging (→ S1). No full recall pass justified.

## Pattern references (mined, not vendored — kernel stays small)

- **X0x888/oh-my-claude** Stop-event quality gate → our `faithcheck_gate.py` (block-until-green).
- **garrytan/gstack** 7-stage sprint + `/freeze`/`/guard` → S0–S9 loop + regression guard; also free YC-application signal (S4).
- **ComposioHQ/agent-orchestrator** flat-file state + fail-closed-safety → architecture echo for the flat-JSONL brain + faithfulness invariant (S4 positioning).
- **ECC AgentShield** → S7 ingested-content guardrails (prompt-injection surface).
- **modelcontextprotocol/inspector** (MIT, pin ≥ 0.14.1 — CVE-2025-49596) → S3 MCP testing.
- **DeepEval** (Apache-2.0) + **Inspect AI** (MIT) → S5 evals; promptfoo optional-only (OpenAI-acquired Mar 2026).
