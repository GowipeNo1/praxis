# ADR-0005: Local-first delivery for the first design partner; hosted cloud is post-YC

## Status

Accepted (2026-07-23) — amends the *timing* of ADR-0004, not its model.

## Context

ADR-0004 committed praxis to the hosted-SaaS model and scoped a lean hosted cloud into
the YC week. One day later the constraint changed: praxis has a **committed first design
partner** (a startup founder, verbal yes) whose team's AI pains — token burn from
whole-repo scanning, hallucinated conventions, wrong architecture/libs, re-litigated
decisions — are exactly what praxis compiles away. The bottleneck is therefore the
product he can run, not user acquisition, and not hosting.

Two facts force the local-first cut:

1. **A partner cannot use a raw hosted MCP endpoint without a client.** The client
   (praxis-cli) is the prerequisite either way; hosting adds deadline risk without
   adding partner value this week.
2. **His data is private.** The spike's LLM tier (`PRAXIS_LLM_JUDGE`, Gemini free-tier)
   sends text to a third-party API — acceptable for public ruff data, **never for his
   repo**. Running praxis locally, deterministic-only (or local Ollama), means his code
   never leaves his machine — which converts invariant 6 from a constraint into the
   selling point: *"your code never left your laptop, not even to us."*

## Decision

**The first design partner runs praxis entirely locally: praxis-cli on his machine, his
brain built from his repo (deterministic-only or local Ollama — zero third-party LLM
calls on partner data), served over local MCP into his IDE. The hosted cloud of
ADR-0004 remains the business/scaling model, described in the YC application as the
roadmap, and is built post-YC (S8+).**

- ADR-0004's product model (brains hosted + served from our cloud; margin from hosting
  + serving) stands as the articulated scaling story.
- ADR-0004's YC-week build scope (lean hosted service, YC4) is **withdrawn**; replaced
  by the ship-to-first-partner sprints S-A…S-E (`docs/SPRINTS.md`).
- **Partner-data privacy rule** (now in the kernel's auto-mode guardrails): no private
  partner data to any third-party LLM API. Partner pipelines: deterministic-only or
  local Ollama.

## Consequences

- **Positive:** the week's riskiest item (a deployed cloud service) is cut; the
  deliverable becomes something the partner installs and runs — a wheel, not a URL.
  "Do things that don't scale" is the YC-native posture for a first partner.
- **Positive:** the privacy guarantee is demonstrable, not aspirational — his build
  makes zero outbound LLM calls, which is auditable.
- **Cost:** the YC application shows hosted-SaaS as model + roadmap rather than a live
  hosted demo. Accepted: a real partner *using* the product outweighs a hosted URL
  nobody uses.
- ADR-0004 is **amended, not superseded**: its model is the company; only its build
  timing moved.
