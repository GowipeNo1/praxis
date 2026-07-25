# ADR-0010 — `ask` answers from the compiled brain, no model required (S-R8)

**Status:** Accepted (2026-07-25) — implemented as S-R8, eval-first (RED→GREEN).
**Relates to:** ADR-0001 (faithfulness: select, never generate), ADR-0002 (verbatim-cited skills), ADR-0006 (compilation is local/client-side; our cloud runs no inference). Amends nothing; it *strengthens* ADR-0006 on the default path.

## Context

`praxis ask` dispatched every question to the connector runtime. Without `--live` it returned a dry-run stub that called no model; with `--live` it required a local model (Ollama) or an API key. Nothing told the user a model was required.

This is not a corner: the bare-`praxis` REPL routes **every** line that is not a known subcommand into `ask`. A partner's *first* question therefore hit a non-answer on a machine that had just successfully compiled a brain full of cited claims. The product's own evidence was sitting on disk, unread.

Answering from the compiled brain also fits the frozen invariants better than the connector-first design:

- **Cite-or-refuse stops being a prompt instruction and becomes the mechanism.** A model can be asked to cite and may not; a retrieval path over claims *cannot* return anything that is not already a verbatim, permalinked span (ADR-0001).
- **No inference runs at all.** ADR-0006 guarantees inference is client-side and never in our cloud. The default `ask` path runs no inference anywhere — strictly stronger, and it holds on a machine with nothing installed but praxis.

## Decision

**1. `ask` defaults to deterministic retrieval over the sealed brain.** No model, no network, no API key. It loads the local brain artifact, ranks claims by keyword match, and prints the matching claims.

**2. What it returns is claims, not prose.** Each result is the stored claim — subject, predicate, the verbatim `object`, and the `metadata["evidence_url"]` permalink. Nothing is summarized, paraphrased, or joined into synthesized narrative. The answer *is* the evidence.

**3. Refusal is a first-class answer.** When the brain holds no matching claim, `ask` says so plainly, cites nothing, and names the command that would widen the brain. It never falls through to a model, and never emits generated prose to fill the gap.

**4. The LLM path is explicit opt-in — `--live`.** The existing connector runtime (local Ollama / claude / openai / gemini / mcp) is unchanged and reached only with `--live`. The dry-run stub, which existed only as the default's placeholder, stops being anything's default.

**5. One retrieval mechanism, two surfaces.** CLI `ask` and the MCP `search`/`ask` tools share `BrainMCPServer` — an agent over MCP and a human at the terminal get the same ranked claims from the same code. Query terms are tokenized on non-word characters and function words are dropped before scoring (the same rule the kernel's FTS path already applies), so a question's `what`/`is`/`the` cannot out-vote the terms that actually distinguish one claim from another — which is also what makes an absent topic return *nothing* rather than a page of incidental matches.

**6. Permalinks travel with the claim on both surfaces.** `evidence_url` is part of every served claim view. A cited claim without its permalink is not a citation.

## Consequences

- `praxis ask` works offline, on a fresh machine, with zero configuration — the first question a partner asks now returns real cited content.
- Zero network calls on the default path, asserted by test rather than by intent (the same guardrail shape as ADR-0008).
- Agents consuming the brain over MCP gain permalinks they previously did not receive.
- **Honest ceiling:** ranking is keyword-based, not semantic. A question that shares no content word with the evidence gets a refusal even when the brain does hold the answer. That is the honest failure mode — a refusal is recoverable, invented prose is not — and `--live` remains available for synthesis over the same context. Embedding-based retrieval is the upgrade path if partner questions prove to miss on vocabulary; it is not required for the guarantee this ADR makes.
- **Honest ceiling:** `ask` reads the artifact without re-verifying the ADR-0003 seal (`verify=False`), matching its sibling `explain`. The seal is verified where an artifact crosses a trust boundary — `pull` — not on every local read.
