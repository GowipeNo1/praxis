# ADR-0004: Praxis is a hosted SaaS — brains live in our cloud; LLM path stays self-hosted

## Status

Accepted (2026-07-22)

## Context

The 7-day YC push (sprints YC1–YC5) forced an explicit product-model decision:
is praxis an OSS / customer-self-hosted tool, or a hosted SaaS? The founder's
directive settled it — **hosted SaaS**: each customer's compiled company-brain (the
knowledge base — claims + certified skills + graph) is stored and served from
Praxis's own cloud, and their agents connect to a **hosted MCP endpoint** we run. We
own the infrastructure and the accumulating hosted certified-corpus; that is the
business.

This collides with a frozen kernel invariant. **CLAUDE.md invariant 6** reads:
*"Product LLM path = local/self-hosted (Ollama). Gemini free-tier is spike-only.
Data residency is the enterprise trust story."* Hosting a customer's brain in our
cloud appears to contradict "data residency = the customer's boundary." The decision
below reconciles the two without weakening the moat.

The clarifying point: "customer data" here means the **compiled company-brain**, not
the raw model-inference traffic. The brain is a derived, certified, evidence-cited
artifact. Hosting *that* in our cloud is a normal SaaS posture; it does not require
sending a customer's raw source material to a third-party model.

## Decision

**Praxis is a hosted SaaS. Compiled brains are stored and served from Praxis's cloud
over a hosted MCP endpoint. Invariant 6's LLM path is preserved unchanged: compilation
(extract / judge / distill) runs on self-hosted Ollama within Praxis's cloud, so a
customer's raw data is never sent to a third-party model provider
(OpenAI / Anthropic / Google).**

- **What moves:** brain *storage + serving* → Praxis cloud (was: local / customer-hosted).
- **What does NOT move:** the product LLM path stays self-hosted Ollama. No raw
  customer data crosses to an outside model. (Gemini remains spike-only, never a
  product path — unchanged.)
- **Residency framing updates,** it is not abandoned: from *"your data never leaves
  your building"* to **"your brain lives in our secure cloud, and your raw data never
  touches an outside model."** Both trust halves — controlled hosting + no
  third-party-model exposure — still hold.

Scope note: the YC-window implementation (YC4) is a **lean, single-tenant** hosted
service (our own brains) sufficient to prove the model — brain storage + an HTTP/SSE
MCP gateway + deploy config, modeled on the *shape* of eldrion `cloud/{mcp,storage,
artifact,deploy}` but built lean (not a port of its 6,729 LOC). Full multi-tenant
auth / workspaces / billing is post-YC (S8–S9).

## Consequences

- **Positive:** a fundable SaaS shape — recurring revenue, we own the infra and the
  hosted certified-corpus (the compounding moat, invariant 2). The trust pitch keeps
  a hard technical guarantee ("your raw data never reaches an outside model") that
  most "AI memory" hosted products cannot make.
- **Positive:** margin stays structural (hosting + serving), never inference-arbitrage;
  Ollama-in-our-cloud carries no per-token third-party cost.
- **Cost / obligation:** we now hold customer knowledge in our cloud — this makes the
  hosted deployment a real security boundary (secrets in a managed secret-store, never
  in files; per-tenant isolation when multi-tenancy lands). Recorded here so YC4's
  scope (single-tenant, our brains) is not mistaken for the finished trust surface.
- **Supersedes** the "self-hosted / local-first / customer-boundary" framing in the
  earlier plan and in `docs/yc/` copy; YC5 updates `positioning.md` /
  `application_answers.md` / `metrics.md` to this hosted-SaaS framing.
- **Does not touch** ADR-0001 (faithfulness), ADR-0002 (verbatim-cited skills), or
  ADR-0003 (served ⇔ certified ⇔ hashed) — the brain served from our cloud is the same
  sealed, verify-on-load artifact; hosting is a transport/location change, not a change
  to what is served or how it is certified.
