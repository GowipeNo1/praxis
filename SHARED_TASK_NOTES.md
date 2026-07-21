# Shared Task Notes — cross-session bridge

Read at session start, update at session end. Durable index memory: `praxis-new-product-repo`. Kernel: `CLAUDE.md`. Sprint criteria: `docs/SPRINTS.md`.

## Active sprint

**S1 — Precision-judge repoint** (starts next session via `/sprint S1`). S0 complete.

## Done

- **S0 — agentic-OS stood up** (2026-07-22): `CLAUDE.md` kernel, `SHARED_TASK_NOTES.md`, `docs/SPRINTS.md` (S1–S9), `.claude/commands/{faithcheck,sprint,probe}.md`, `.claude/hooks/faithcheck_gate.py` + `.claude/settings.json` (PreToolUse commit gate), `docs/adr/ADR-0001` + README, vendored Agent Skills spec/template + mcp-builder/skill-creator.
- **Prior spike (before S0):** Part 1 engine port; D2 `connectors/github_threads.py` (ruff: 40 threads / 992 turns, cached at `data/cache/ruff/`); D3 two-tier extractor (`3a82c58`) — deterministic precision scorer (573→342 claims, 100% faithful) + Gemini backup. 128 pass / 2 skip.

## Blocked / Env

- **S1 needs a fresh `GEMINI_API_KEY`** in env (`$env:GEMINI_API_KEY='...'`) — previous key was pasted in a transcript and burned; rotate via Google AI Studio, set in env only, never in a file.

## Next

**S1 gate:** holdout precision ≥ 0.8 (~20 labeled ruff spans, real convention vs rule-shaped noise), recall not collapsing, faithfulness 100%, suite green. Repoint the Gemini backup to *judge* the 342 deterministic candidates (keep/drop + confirm verbatim) behind `PRAXIS_LLM_JUDGE=1`.

## Decisions log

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

- **2026-07-22 — recall probe.** Sample: 40 empty-but-promising ruff turns (deterministic tier emitted nothing). Ran Gemini backup over them. Result: 1 recoverable convention. Decision: deterministic recall is fine; repoint the LLM to precision-judging (→ S1). No full recall pass justified.

## Pattern references (mined, not vendored — kernel stays small)

- **X0x888/oh-my-claude** Stop-event quality gate → our `faithcheck_gate.py` (block-until-green).
- **garrytan/gstack** 7-stage sprint + `/freeze`/`/guard` → S0–S9 loop + regression guard; also free YC-application signal (S4).
- **ComposioHQ/agent-orchestrator** flat-file state + fail-closed-safety → architecture echo for the flat-JSONL brain + faithfulness invariant (S4 positioning).
- **ECC AgentShield** → S7 ingested-content guardrails (prompt-injection surface).
- **modelcontextprotocol/inspector** (MIT, pin ≥ 0.14.1 — CVE-2025-49596) → S3 MCP testing.
- **DeepEval** (Apache-2.0) + **Inspect AI** (MIT) → S5 evals; promptfoo optional-only (OpenAI-acquired Mar 2026).
