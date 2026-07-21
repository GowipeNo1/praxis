# ADR-0001: Faithfulness — select, don't generate

## Status

Accepted (2026-07-22)

## Context

Praxis compiles team conversation into claims an agent acts on. LLM extraction that paraphrases will eventually assert things the source never said, and a citation that doesn't provably support its claim is worse than no claim: it launders hallucination with a link. The certification moat requires every claim to be mechanically checkable against its evidence.

## Decision

Extraction **selects verbatim spans; it never authors prose.**

- A claim's `object` MUST be a verbatim substring of its evidence chunk (`claim.object in chunk.text` — mechanically checkable, model-independent).
- Every conversation claim carries a real permalink in `metadata["evidence_url"]`.
- Fail closed: any LLM error, missing key, or non-substring output yields **no claim** — never a degraded one.
- The invariant is model-independent: swapping Gemini for Ollama or any future model cannot weaken it, because it is enforced **after** the model, not inside it.

## Consequences

- The faithfulness suite (`tests/test_conversation_faithfulness.py`) is the CI gate; `/faithcheck` must be green before any commit. Never mocked, never bypassed (a PreToolUse hook enforces this on `git commit`).
- Recall is bounded by what the source text literally says — accepted trade; paraphrase-only knowledge is out of scope.
- Every downstream artifact (skill steps, certified skills) inherits the property: uncited content blocks certification.

## Enforcement points

- `src/praxis/compiler/providers/conversation.py` — deterministic tier lifts spans from the chunk itself.
- `src/praxis/compiler/providers/llm_extract.py` — LLM tier filters returned spans to genuine substrings; fails closed.
- `tests/test_conversation_faithfulness.py` — behavioral + adversarial + real-ruff-cache invariant tests.
