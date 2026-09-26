# Praxis — Kernel

Company-brain compiler: fragmented team knowledge (code + threads + docs) → evidence-cited claims → certified skills agents execute. Proprietary. Not search, not a chatbot.

## Frozen invariants (never violated)

1. **Faithfulness (ADR-0001):** a claim's `object` is a verbatim substring of its evidence chunk; permalink in `metadata["evidence_url"]`. Fail-closed. Model-independent. This is the CI gate.
2. **Moat = certification + accountability + accumulated certified-skill corpus** — not extraction quality (that commoditizes). Skills are governance artifacts a named human approved.
3. **Honesty gate:** only real numbers cited; fabricated benchmarks (`superiority_benchmark.py`, `jitter()` — left in eldrion-os TS submodules) never referenced.
4. **Proprietary:** no LICENSE file, no OSS language, ever.
5. **Reuse ladder:** ported engine → stdlib → already-installed dep → vetted permissive OSS.
6. **Compilation is local/client-side and deterministic by default; serving is our hosted cloud by default (ADR-0006).** Compilation (extract/judge/distill) runs on the user's machine with zero outbound LLM calls on partner data; **raw repo never reaches our cloud**, and our cloud runs no inference — this is the privacy story, not a self-hosting claim about the product. Gemini free-tier is spike-only, **public data only — never partner/private data** (partner pipelines are deterministic-only, no LLM in the loop at all; besides these opt-in Gemini spike tiers (`PRAXIS_LLM_BACKUP` / `PRAXIS_LLM_JUDGE`), the LLM paths in `src/` are `praxis bot`'s: optional loopback-only Ollama phrasing, and teammate runs via `claude -p`, which send their brief and every file they read to Anthropic — founder's own data only, never a partner brain or repo, ADR-0030 amendment A1). Residency (ADR-0006, amends ADR-0004): our cloud receives only the **sealed brain artifact** on explicit push and serves it statelessly (`load_artifact(verify=True)` — the ADR-0003 seal holds across the network) — **this hosted serving is the default deployment and the revenue source** (margin = hosting + serving); a fully self-hosted gateway is an opt-in escape hatch for privacy-max partners, not the default.

## Routing

| Concern | Where |
|---|---|
| Conversation extraction | `src/praxis/compiler/providers/conversation.py` (+ `llm_extract.py` LLM tier) |
| Claims → skills distilling | `src/praxis/distiller/` (stub until S2) |
| Brain artifact + MCP serving | `src/praxis/brain/` (`artifact.py`, `merkle.py`, `attestation.py`, `mcp_server.py`, `governance.py`) |
| Consumer-side verification | `tools/verify_answer.py` (stdlib only, never imports praxis) · schemas: `docs/verifiable-answer-schema.md`, `docs/attestation-schema.md` |
| CLI | `src/praxis/commands/*.py` — auto-mounted by `src/praxis/app.py` |
| Connectors | `src/praxis/connectors/` (`github_threads.py` is the template) |
| Client surface (praxis-cli) | `F:\Desktop\praxis-cli` — separate repo harvested from eldrion-cli; its own suite + honesty grep must be green before its commits |
| Sprint criteria · session bridge · decisions | `docs/SPRINTS.md` (active: S-A…S-E) · `SHARED_TASK_NOTES.md` · `docs/adr/` |

## Gate rules (every sprint)

1. **Eval-first:** capability + regression evals exist and are baselined before implementation.
2. **/faithcheck green before any commit.** Never bypassed, never mocked (also enforced mechanically by a PreToolUse hook on `git commit`).
3. **Probe before scale:** a bounded sample validates the design before any full pass; log what was sampled/dropped — no silent caps.
4. **Session hygiene:** one sprint per session; fresh session on phase transition; API keys in env only, rotate on exposure.
5. **ADR** in `docs/adr/` before the code that depends on the decision.
6. **Model routing:** Haiku = mechanical transforms; Sonnet = implementation; Opus = design/root-cause; Fable = persuasive prose (YC copy, demo narration) — Fable never originates a number, a Sonnet honesty pass verifies every figure first.
7. **Commit at each green gate** → push `GowipeNo1/praxis` `main`. eldrion-os stays untouched (regression guard).
8. **OSS adoption:** permissive only (MIT / Apache-2.0 / BSD); verify the license file in the actual repo at adoption; record in `SHARED_TASK_NOTES.md`. Known bans: `python-Levenshtein` (GPLv2), `npryce/adr-tools` (license-ambiguous), anthropics document skills `docx`/`pdf`/`pptx`/`xlsx` (source-available, not OSS).

## Auto-mode guardrails (bypass permissions)

No human reviews individual tool calls in auto mode, so these hold by mechanism + standing rule:

- **Donors are read-only:** never Edit/Write under `F:\Desktop\eldrion-os` or `F:\Desktop\eldrion-cli` — enforced by `.claude/hooks/donor_guard.py` (PreToolUse). All changes land in praxis or praxis-cli.
- **Radioactive blacklist** (never read/import/cite; also hook-enforced): eldrion-os `benchmarks/superiority_benchmark.py` (+`_report.md`/`_results.json`), `core/intelligence/src/lib/evaluation/comparative_runner.ts`, `benchmarks/benchmark_methodology.md`.
- **Partner-data privacy:** never send private partner data to any third-party LLM API (Gemini included). Partner pipelines: deterministic-only — zero LLM calls (extraction needs none; `praxis bot` teammates are `claude -p`, i.e. Anthropic — never run them over partner data).
- Never `git commit --no-verify`; never mock/weaken/skip the faithfulness suite.
- **Checkpoint at every green gate:** commit + push + update `SHARED_TASK_NOTES.md`. One sprint per session.
- **Auto sessions execute the settled scope** (`docs/SPRINTS.md`); re-scoping requires the human.

## Session protocol

- Session start: read `SHARED_TASK_NOTES.md`. Session end: update it.
- Tests: `.venv/Scripts/python.exe -m pytest` (system python cannot import praxis).
- **Worktree footgun:** the shared `.venv` has an editable install pinned to the MAIN checkout's `src` (`__editable__.praxis-*.pth`), so running pytest from a git worktree silently imports MAIN's code, not the worktree's edits. In a worktree either set `PYTHONPATH=<worktree>/src` before pytest (it precedes the `.pth` path), or make a per-worktree venv: `python -m venv .venv && .venv/Scripts/pip install -e .[dev]`.
- Env: `PRAXIS_LLM_BACKUP=1` (Gemini backup tier), `PRAXIS_LLM_JUDGE=1` (S1+ judge tier), `GEMINI_API_KEY` (env only, never in files), `PRAXIS_BRAIN_DIR` (brain artifact dir).
