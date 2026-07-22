# Shared Task Notes — cross-session bridge

Read at session start, update at session end. Durable index memory: `praxis-new-product-repo`. Kernel: `CLAUDE.md`. Sprint criteria: `docs/SPRINTS.md`.

## Active sprint

**S1 — Precision-judge repoint — precision 1.0 ✓, recall 0.778 ✗ (just under the 0.8 floor).** Strict re-audit + improved prompt done (user chose "strict"). Live (`gemini-flash-lite-latest`): **precision = 1.000 (3/3, zero noise leaked)**; **recall = 0.778 (7/9)**, flickering 6–7/9 on lite nondeterminism. The 2 misses are standing conventions phrased as changelog/help text that lite drops; the more capable model that might catch them (`gemini-flash-latest`) is quota-blocked on free tier. **Do NOT start S2.** Decision left for user: accept 0.778-at-1.0-precision as "recall not collapsing", or hold for a more capable judge. S0 complete.

## Done

- **S1 (partial) — precision-judge eval + implementation** (2026-07-22, `10d0d39`): eval-first holdout `evals/conversation_precision_holdout.json` — 24-span unbiased `sample` split (hand-labeled real-vs-noise; baseline **before-precision = 0.125**, 3 real / 24) + 12-span `recall` split (extra real conventions so recall is measured over 15 positives; precision stays on the unbiased sample). `llm_extract.judge_spans()` (index-only keep/drop → faithful by construction; no-op on failure, `strict=True` for evals; rate-limitable). Wired into `conversation.py` behind `PRAXIS_LLM_JUDGE=1` (default off). Tests: `tests/test_conversation_precision.py` — faithfulness on real turns, before-precision guard, judge keep/drop (stubbed LLM, offline), no-key no-op/strict-raise; **live after-precision gate skips without a key.** Faithfulness 100%, suite 134 pass / 3 skip. **Gate not yet green** → see Blocked.
- **S0 — agentic-OS stood up** (2026-07-22): `CLAUDE.md` kernel, `SHARED_TASK_NOTES.md`, `docs/SPRINTS.md` (S1–S9), `.claude/commands/{faithcheck,sprint,probe}.md`, `.claude/hooks/faithcheck_gate.py` + `.claude/settings.json` (PreToolUse commit gate), `docs/adr/ADR-0001` + README, vendored Agent Skills spec/template + mcp-builder/skill-creator.
- **Prior spike (before S0):** Part 1 engine port; D2 `connectors/github_threads.py` (ruff: 40 threads / 992 turns, cached at `data/cache/ruff/`); D3 two-tier extractor (`3a82c58`) — deterministic precision scorer (573→342 claims, 100% faithful) + Gemini backup. 128 pass / 2 skip.

## Blocked / Env

- **S1 RECALL just under the 0.8 floor after strict re-audit — needs a threshold call or a better judge.** Key works (`setx` User scope; read via `[Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')`, inject into the pytest child, never echo). Run: `$env:PRAXIS_LLM_MIN_INTERVAL='4'` then `pytest ...::test_after_precision_gate`. Authoritative measurement (new prompt, `gemini-flash-lite-latest`, `scratchpad/measure_gate.py`):
  - **Precision = 1.000 (3/3)** on the unbiased sample — the broadened prompt leaked ZERO of the 21 noise spans. Core thesis fully validated (deterministic 0.125 → judged 1.0).
  - **Recall = 0.778 (7/9)** over all positives (flickers 6–7/9 across runs on lite's temp-0 nondeterminism). Was 0.33 before this session's two fixes.
  - **What moved it:** (1) strict re-audit removed 6 mislabeled `recall` picks (feature-requests/one-offs) — done *by principle*, keeping 87 & 158 which the judge drops, so it's not relabel-to-match-judge; (2) principled prompt rewrite (`_JUDGE_INSTRUCTION`) to keep rules phrased as established-behavior description.
  - **Why still <0.8:** lite drops 2 of {158 "pyproject now always overrides target-version", 161 "that's what we generally do", 84 "pre-commit auto-tagged each release"} — standing rules phrased as changelog/help. The prompt already names this pattern; lite ignores it (capability limit). `gemini-flash-latest` might catch them but 429s on free tier after ~10 calls.
  - **Decision left to user (do NOT self-resolve by moving the goalpost):** the SPRINTS gate says "recall not collapsing"; I operationalized that as ≥0.8. Is 0.778-at-1.0-precision "not collapsing"? Either (a) accept → S1 gate met, proceed to S2; or (b) hold for a more capable judge (paid Gemini tier / the product's local Ollama) to recover the last 2; or (c) independently re-review label 161 (genuinely borderline — narrow type-checker-internal description, cousin of the demoted 108). Do NOT demote 161 mid-measurement just to cross 0.8.

## Next

**Finish S1 (blocked on key, above), then STOP** — S2 is a separate session. S1 gate restated: precision ≥ 0.8 (unbiased sample), recall ≥ 0.8 (all 15 positives), faithfulness 100%, suite green.
- **Thin-positive caveat — addressed.** Added a `recall` split: 12 extra hand-picked real conventions (verbatim from `cand.json`) so recall is measured over 15 positives, not 3. Precision stays on the unbiased 24-span `sample` split (mixing the picks in would inflate the base rate 0.125→0.42 and let the judge keep 3 false positives instead of 0). Two `recall` picks are borderline (idx 14 "forbid unguarded top-level statements", idx 161 "CallOutcome carries binding errors + return type") — likeliest recall misses if the judge is strict; fine to drop to label-review if the live run flags them. S5 still grows evals 12→100.

## Decisions log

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

- **2026-07-22 — candidate dump + holdout sampling (S1).** Ran the deterministic extractor over all 40 threads / 992 turns: **342 candidates** (matches prior count exactly; score 3:282 / 4:60; predicate prohibits 133 / requires 133 / has_convention 41 / decides 35). Sampled 24 by fixed stride over a stable sort (no cherry-picking) → the labeled holdout. No full-corpus LLM pass attempted (blocked on key; also unnecessary for a precision holdout).
- **2026-07-22 — recall probe.** Sample: 40 empty-but-promising ruff turns (deterministic tier emitted nothing). Ran Gemini backup over them. Result: 1 recoverable convention. Decision: deterministic recall is fine; repoint the LLM to precision-judging (→ S1). No full recall pass justified.

## Pattern references (mined, not vendored — kernel stays small)

- **X0x888/oh-my-claude** Stop-event quality gate → our `faithcheck_gate.py` (block-until-green).
- **garrytan/gstack** 7-stage sprint + `/freeze`/`/guard` → S0–S9 loop + regression guard; also free YC-application signal (S4).
- **ComposioHQ/agent-orchestrator** flat-file state + fail-closed-safety → architecture echo for the flat-JSONL brain + faithfulness invariant (S4 positioning).
- **ECC AgentShield** → S7 ingested-content guardrails (prompt-injection surface).
- **modelcontextprotocol/inspector** (MIT, pin ≥ 0.14.1 — CVE-2025-49596) → S3 MCP testing.
- **DeepEval** (Apache-2.0) + **Inspect AI** (MIT) → S5 evals; promptfoo optional-only (OpenAI-acquired Mar 2026).
