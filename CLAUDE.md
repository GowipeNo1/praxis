# Praxis — Kernel

Company-brain compiler: fragmented team knowledge (code + threads + docs) → evidence-cited claims → certified skills agents execute. Proprietary. Not search, not a chatbot.

## Frozen invariants (never violated)

1. **Faithfulness (ADR-0001):** a claim's `object` is a verbatim substring of its evidence chunk; permalink in `metadata["evidence_url"]`. Fail-closed. Model-independent. This is the CI gate.
2. **Moat = certification + accountability + accumulated certified-skill corpus** — not extraction quality (that commoditizes). Skills are governance artifacts a named human approved.
3. **Honesty gate:** only real numbers cited; fabricated benchmarks (`superiority_benchmark.py`, `jitter()` — left in eldrion-os TS submodules) never referenced.
4. **Proprietary:** no LICENSE file, no OSS language, ever.
5. **Reuse ladder:** ported engine → stdlib → already-installed dep → vetted permissive OSS.
6. **Product LLM path = local/self-hosted (Ollama).** Gemini free-tier is spike-only. Data residency is the enterprise trust story.

## Routing

| Concern | Where |
|---|---|
| Conversation extraction | `src/praxis/compiler/providers/conversation.py` (+ `llm_extract.py` LLM tier) |
| Claims → skills distilling | `src/praxis/distiller/` (stub until S2) |
| Brain artifact + MCP serving | `src/praxis/brain/` (`artifact.py`, `mcp_server.py`, `governance.py`) |
| CLI | `src/praxis/commands/*.py` — auto-mounted by `src/praxis/app.py` |
| Connectors | `src/praxis/connectors/` (`github_threads.py` is the template) |
| Sprint criteria · session bridge · decisions | `docs/SPRINTS.md` · `SHARED_TASK_NOTES.md` · `docs/adr/` |

## Gate rules (every sprint)

1. **Eval-first:** capability + regression evals exist and are baselined before implementation.
2. **/faithcheck green before any commit.** Never bypassed, never mocked (also enforced mechanically by a PreToolUse hook on `git commit`).
3. **Probe before scale:** a bounded sample validates the design before any full pass; log what was sampled/dropped — no silent caps.
4. **Session hygiene:** one sprint per session; fresh session on phase transition; API keys in env only, rotate on exposure.
5. **ADR** in `docs/adr/` before the code that depends on the decision.
6. **Model routing:** Haiku = mechanical transforms; Sonnet = implementation; Opus = design/root-cause.
7. **Commit at each green gate** → push `GowipeNo1/praxis` `main`. eldrion-os stays untouched (regression guard).
8. **OSS adoption:** permissive only (MIT / Apache-2.0 / BSD); verify the license file in the actual repo at adoption; record in `SHARED_TASK_NOTES.md`. Known bans: `python-Levenshtein` (GPLv2), `npryce/adr-tools` (license-ambiguous), anthropics document skills `docx`/`pdf`/`pptx`/`xlsx` (source-available, not OSS).

## Session protocol

- Session start: read `SHARED_TASK_NOTES.md`. Session end: update it.
- Tests: `.venv/Scripts/python.exe -m pytest` (system python cannot import praxis).
- Env: `PRAXIS_LLM_BACKUP=1` (Gemini backup tier), `PRAXIS_LLM_JUDGE=1` (S1+ judge tier), `GEMINI_API_KEY` (env only, never in files), `PRAXIS_BRAIN_DIR` (brain artifact dir).
