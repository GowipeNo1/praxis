# Session notes — 2026-07-29: pivots considered and rejected

*This is a decision log, not a strategy doc — `docs/STRATEGY_5Y.md` is the authoritative roadmap and already covers the "what should we do" question in more depth than this file. Kept separate so the same pivot pitches don't get re-argued from scratch next session; each entry states the idea, why it was rejected, and what (if anything) survives.*

## Context

Across this session, a series of AI-generated "strategic blueprint" documents proposed escalating pivots — each bundling a deep-tech/patent angle with a product-scope expansion. All were evaluated against `CLAUDE.md`'s frozen invariant 2 ("moat = certification + accountability, not extraction quality") and `docs/STRATEGY_5Y.md`'s explicit exclusions.

## Pivots rejected, and why

**1. Build Praxis as a Claude-only wrapper** (drop MCP, integrate directly via Claude Agent SDK / Skills / hooks).
Rejected: MCP is already how Claude Code, Cursor, and Codex CLI connect — going Claude-only narrows the addressable market for no protocol gain, since Claude already gets everything MCP provides.

**2. Build our own coding agent/IDE** ("become Claude Code for the company").
Rejected: technically buildable on the Claude Agent SDK, but competes directly with Anthropic's own product built on the same SDK, contradicts the "we don't compete on agent quality" thesis, and asks companies for a tool-replacement decision instead of a five-minute `praxis connect`.

**3. Multi-model router / unified subscription** (Hermes-agent-style: one subscription, route to Claude/GPT/Gemini).
Rejected: Cursor and GitHub Copilot already ship exactly this. Reselling model access turns the margin story into inference arbitrage, which `docs/yc/positioning.md` explicitly argues against ("do not anchor the pitch on token savings"). Doesn't touch the moat — routing is a distribution feature, not a trust feature.

**4. "Verifiable Multi-Agent Workspace"** (Hermes' agnostic execution + Praxis governance, per the pasted blueprint).
Rejected: same reasoning as #3, with more vocabulary. The governance layer doesn't need to own execution to be valuable — it needs to be served to whatever executes.

**5. zkVM-backed compilation / zk-MCP security gateway / neuro-symbolic AST engine / hardware-key (YubiKey/Secure Enclave) signing.**
Rejected as roadmap items: each is a multi-year cryptography or formal-methods research program, solving a threat model ("prove the compiler ran honestly") no design partner has named as a blocker. `docs/STRATEGY_5Y.md` already rules this out structurally: "any model in the claim path that generates rather than selects... trades the only mechanical guarantee Eldrion has for a capability everyone already has." If pursued at all, as a bounded, timeboxed research probe post-Year-2 gate — not a pivot.

## Update (later same session): the four crypto/formal-methods items, re-scoped as probes

The founder overrode the rejection of items #5 above (zkVM, zk-MCP gateway, neuro-symbolic
AST engine, hardware-key signing) — explicit decision to bring them into Year 1 as
research, not to abandon them. `docs/STRATEGY_5Y.md`'s Year 2 gate was amended accordingly.

The rejection reasoning above still holds for the *bundle as originally pitched*
(unscoped, unmeasured, presented as a single "deep tech pivot"). What changed is that each
item now has its own ADR (0015–0018) scoping it to a bounded, falsifiable probe with an
eval-first gate and an explicit kill criterion — per `CLAUDE.md`'s standing gate rules,
which this override does not suspend. None may be claimed in product, pitch, or grant
materials until their own eval gate is green. See the ADRs for what's actually in scope
vs. what's still explicitly deferred (e.g. ADR-0016's Phase 0 may make the ZK part of the
zk-MCP gateway unnecessary entirely).

## What survived, and where it's captured

- **Deep-tech classification** — deferred to Year 2 per `docs/STRATEGY_5Y.md`'s existing gate (DPIIT ordinary Recognised Startup status in Year 1; deep-tech attributes become defensible only once a provisional patent + genuine R&D track exist). Not claimed prematurely — "overclaiming is a filing-integrity risk and contradicts `CLAUDE.md` invariant 2."
- **Patent framing** — file as a **Computer Related Invention (CRI)** under Section 3(k) of the Indian Patents Act, not a bare software patent. Scope the claims to the mechanism that already exists (ADR-0001 substring-check + ADR-0003 hash-seal + ADR-0009 approval-binding — "verbatim-bound claims, cryptographic sealing, named-human certification, drift detection" per `docs/STRATEGY_5Y.md` Year 2), not to unbuilt cryptography. Needs an actual patent attorney's read before drafting.
- **DPIIT/iTNT funding tracks** — real, worth pursuing as a parallel legal/paperwork motion, decoupled from the engineering roadmap. Verify specific grant amounts/eligibility independently before relying on them.
- **The missing product surface** — see `docs/PRODUCT.md`. The actual gap this session surfaced isn't "the product is too small," it's "the product is invisible" — no certification-review or governance dashboard exists yet, only CLI output.
- **Unverified claims in the source documents** — flagged, not adopted: an "MCP 2026-07-28 specification" cited with unusually specific detail for something claimed to have shipped the day before this session; uncited "44%/30%" enterprise-AI-adoption statistics; an unverified NSA advisory. None of these should appear in external materials without independent verification.
