# Shared Task Notes — cross-session bridge

Read at session start, update at session end. Durable index memory: `praxis-new-product-repo`. Kernel: `CLAUDE.md`. Sprint criteria: `docs/SPRINTS.md`.

## Active sprint

**S1 — Precision-judge repoint — IN PROGRESS, GATE BLOCKED.** Code + eval landed (`10d0d39`); the live after-precision gate is unmeasured because `GEMINI_API_KEY` is unset. **Do NOT start S2** until the gate is measured green (see Blocked). S0 complete.

## Done

- **S1 (partial) — precision-judge eval + implementation** (2026-07-22, `10d0d39`): eval-first holdout `evals/conversation_precision_holdout.json` — 24-span unbiased `sample` split (hand-labeled real-vs-noise; baseline **before-precision = 0.125**, 3 real / 24) + 12-span `recall` split (extra real conventions so recall is measured over 15 positives; precision stays on the unbiased sample). `llm_extract.judge_spans()` (index-only keep/drop → faithful by construction; no-op on failure, `strict=True` for evals; rate-limitable). Wired into `conversation.py` behind `PRAXIS_LLM_JUDGE=1` (default off). Tests: `tests/test_conversation_precision.py` — faithfulness on real turns, before-precision guard, judge keep/drop (stubbed LLM, offline), no-key no-op/strict-raise; **live after-precision gate skips without a key.** Faithfulness 100%, suite 134 pass / 3 skip. **Gate not yet green** → see Blocked.
- **S0 — agentic-OS stood up** (2026-07-22): `CLAUDE.md` kernel, `SHARED_TASK_NOTES.md`, `docs/SPRINTS.md` (S1–S9), `.claude/commands/{faithcheck,sprint,probe}.md`, `.claude/hooks/faithcheck_gate.py` + `.claude/settings.json` (PreToolUse commit gate), `docs/adr/ADR-0001` + README, vendored Agent Skills spec/template + mcp-builder/skill-creator.
- **Prior spike (before S0):** Part 1 engine port; D2 `connectors/github_threads.py` (ruff: 40 threads / 992 turns, cached at `data/cache/ruff/`); D3 two-tier extractor (`3a82c58`) — deterministic precision scorer (573→342 claims, 100% faithful) + Gemini backup. 128 pass / 2 skip.

## Blocked / Env

- **S1 GATE BLOCKED — live after-precision unmeasured (needs `GEMINI_API_KEY`).** Everything buildable without a key is done, committed, faithfulness-green. The *only* missing piece is the live measurement: precision ≥ 0.8 (unbiased sample) and recall ≥ 0.8 (all 15 positives). To unblock (fresh session, one command):
  ```powershell
  $env:GEMINI_API_KEY='...'   # rotate via Google AI Studio; env only, never a file
  .venv/Scripts/python.exe -m pytest tests/test_conversation_precision.py::test_after_precision_gate -v
  ```
  - Gate = precision ≥ 0.8 on the unbiased 24-span `sample` split **and** recall ≥ 0.8 over all 15 labeled positives (3 sample + 12 `recall` split). Judges each span once, `strict=True` so an API error can't count as a keep.
  - **Passes** → S1 gate green: `/faithcheck`, commit "S1 gate green (after-precision=X)", update this file, THEN S2.
  - **Fails** → the judge prompt/threshold needs iteration (tune `_JUDGE_INSTRUCTION` in `llm_extract.py`). Record the precise number + failing spans here before touching the prompt. Do NOT relax the gate to force green.
  - Previous key was pasted in a transcript and burned — that's why it's unset.

## Next

**Finish S1 (blocked on key, above), then STOP** — S2 is a separate session. S1 gate restated: precision ≥ 0.8 (unbiased sample), recall ≥ 0.8 (all 15 positives), faithfulness 100%, suite green.
- **Thin-positive caveat — addressed.** Added a `recall` split: 12 extra hand-picked real conventions (verbatim from `cand.json`) so recall is measured over 15 positives, not 3. Precision stays on the unbiased 24-span `sample` split (mixing the picks in would inflate the base rate 0.125→0.42 and let the judge keep 3 false positives instead of 0). Two `recall` picks are borderline (idx 14 "forbid unguarded top-level statements", idx 161 "CallOutcome carries binding errors + return type") — likeliest recall misses if the judge is strict; fine to drop to label-review if the live run flags them. S5 still grows evals 12→100.

## Decisions log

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
