# Praxis — Product Definition

*Compiled 2026-07-29 from session discussion. Companion to `docs/ARCHITECTURE.md` (how it works) and `docs/yc/positioning.md` (full pitch/moat argument) — this file answers "what is the actual product" concretely, including the parts not yet built.*

## One line

A compiler that turns a company's scattered engineering knowledge into a certified, machine-executable rulebook — and a server that hands that rulebook to whatever AI coding tool the company's engineers already use.

Not a chatbot. Not search. Not a coding agent. A governance pipeline with one output: a rule an agent can act on, that anyone can trace back to a real source and a real person.

## The three surfaces (what a company actually gets)

Same certified brain, three different front ends for three different people:

1. **For the engineer — invisible.** CLI (`praxis-cli`) + MCP. The engineer's existing agent (Claude Code, Cursor, Codex) just knows the team's conventions mid-task, with citations. No new tool to learn.
2. **For the approver — a review dashboard.** *(Not yet built — currently `praxis skills approve <name>` in a terminal.)* Drafted rules shown with their exact source quote and permalink inline; one click to approve or reject. This is the screen that makes "a named human approved this" a real, demoable action instead of a CLI flag — and the one to build first, since it's what a sales call would actually show.
3. **For the buyer (eng lead, CISO, compliance) — a governance dashboard.** *(Not yet built.)* The certified corpus, browsable: how many rules, which are drift-flagged/stale, who approved what and when, certified-skill executions per week (the real retention metric per `docs/yc/positioning.md`). Answers "prove it" without a terminal.

## Why a company pays instead of wiring up MCP themselves

MCP is free — it's the transport, not the product. What a company would be rebuilding in-house to get equivalent value:

- Extraction that's *provably* faithful (verbatim substring, fail-closed) instead of plausible — this took a full rewrite and dedicated sprints to get right, not a weekend script.
- A distiller that composes skills without ever letting an LLM author normative content.
- A certification workflow with real teeth — refuses anonymous approval, stamps identity, refuses anything marked uncited.
- A seal that makes `served ⇔ certified ⇔ hashed` true by construction, not by policy.
- Answers that prove themselves: every served claim ships its sealed bytes and an inclusion proof, so a customer checks what our hosted server told them against a root they pinned — with a single ~165-line stdlib script, holding none of our code (ADR-0022, `docs/verifiable-answer-schema.md`). The honest bound: the root must be pinned out-of-band, so this is not yet "trustless hosted serving" — that needs the transparency log (S-X3).
- Ongoing maintenance of all of the above as the codebase and conventions evolve — a product to staff, not a script to write once.

A DIY version that "looks like it works" (retrieves something plausible most of the time) is worse than none — it launders confidence. That gap is what's being sold.

## Customer segments

Per `docs/yc/positioning.md`: highly regulated enterprises (fintech, healthcare, defense — where the cost of a hallucinated agent action is catastrophic and self-hosting-refusal is the correct trade), large orgs with legacy codebases and high turnover (DevSecOps teams doing migrations), and AI agent platforms themselves (a canonical grounding layer they'd rather integrate than rebuild). Not: fast-moving startups that tolerate high error rates for speed.

## Pitch message

> Your engineers' AI coding agents are already guessing at your team's conventions — and when they guess wrong, it's a bad migration, a reverted PR, or a 3am page. Praxis compiles your team's actual rules — from your code, your PR threads, your docs — into a governed rulebook your agents can act on, where every rule is a verbatim quote from a real source and every rule has a name attached: the engineer who said "yes, this is how we do it here."
>
> The one-minute test that separates this from every "AI memory" product: ask it a question, then ask "where did that come from, and who approved it?" A RAG tool's honest answer is "I retrieved something similar." Ours is a permalink to the exact line and the name of the person who certified it — and if either is missing, the rule never shipped, because that's a hard gate, not a feature.

## Explicit non-goals

Ruled out this session, with reasoning in `SESSION_NOTES_2026-07-29.md`: a Claude-only wrapper, a competing coding agent/IDE, a multi-model routing/billing layer. None of these touch the actual moat (certification/accountability); all of them trade it for competing head-on with better-funded incumbents on commoditizing ground.
