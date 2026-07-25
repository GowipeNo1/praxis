# Praxis — YC Application Answers

*Draft answers to the standard YC questions. Every number here is either verified
in this repo or attributed to the founder's prior product (eldrion-os). No
fabricated benchmarks (kernel invariant 3). Real numbers only.*

---

### What does your company do? (one sentence)

Praxis compiles a team's fragmented knowledge — code, threads, docs — into
evidence-cited claims and then into certified skills that AI agents execute, where
every skill is approved by a named human and every step links to the exact source
line it came from.

### What is your company going to make?

A **company-brain compiler** with a certification gate. Connectors ingest a team's
real artifacts — GitHub/GitLab/Bitbucket threads, local docs, and Slack today;
code-embedded tribal knowledge (stale comments, dead code, unused endpoints —
surfaced directly in user interviews as knowledge that lives in code, not
threads) is next. The compiler extracts
claims where each assertion is a *verbatim substring* of its source, with a
permalink. A precision judge drops discussion-noise. A distiller composes one
`SKILL.md` per topic — verbatim cited steps, no authored prose. A human certifies
it. Certified skills are folded into a hash-sealed brain and served over MCP, so
any agent (Claude Code, Cursor, Copilot, Codex, Gemini CLI) executes governed,
provable, team-specific rules — with an audit trail from action → skill → source →
approver.

### Why did you pick this idea? What's your domain expertise?

The founder built and shipped **eldrion-os**, a compiled-knowledge system now
running as a live brain with **111,678 claims** (grade A governance, 0 active
violations, verified 2026-07-22), a CLI shipped through **v1.9.x**, and **5
connectors**. Building it surfaced the real lesson: extraction quality
commoditizes with every model release, but *certification and accountability* —
proving which rule a team stands behind and who approved it — does not. Praxis
extracts that thesis into a focused product and proves it on public data.

### What's new about what you're making? Why now?

New: knowledge that is **deterministically provable** (verbatim-cited or it fails
closed), **accountable** (a named human certified it), and **executable by agents**
(served over MCP) — three properties no existing "AI memory" product combines.

Why now: agents are getting write-access to production codebases this year. They
act on a *guess* of a team's conventions. Enterprises will not let a probabilistic
memory drive production changes — they require exactly what we make cheap: prove
where this rule came from and who approved it. Every model release lowers the cost
of the commoditizing part (extraction) and raises the value of the
non-commoditizing part (governance).

### How far along are you? (traction / progress — verified)

Working end-to-end on **real public data** (`astral-sh/ruff`, 40 threads / 992
turns):

- **342 evidence-cited claims** extracted across 38 topics; every claim verbatim
  from its source with a permalink (ADR-0001, enforced as the CI gate).
- Precision judge: **1.000 precision, 0.778 recall** on a 24-span hand-labeled
  holdout.
- **1 certified skill served over live MCP** — an agent fetched it over real
  JSON-RPC and applied ruff's formatter conventions citing clickable ruff
  permalinks (the go/no-go spike: **GO**).
- Serving is cryptographically sealed: served ⇔ certified ⇔ hashed (ADR-0003) — a
  skill dropped in post-build or edited in place fails closed and is never served.
- Test suite: **148 pass / 2 skip**; faithfulness invariant runs against real ruff
  data.

Prior product (eldrion-os) as proof of execution: 111,678-claim live brain, CLI
through v1.9.x, 5 connectors.

### Who are your competitors? What do you understand that they don't?

Agent-memory systems (Graphiti, Zep, Mem0) and code-search/RAG tools. What they
miss: **memory is not governance.** They store and retrieve probabilistically —
uncertified, unattributed. We are deterministic, verbatim-attributed, and
human-approved. Their answer is "here's what I recall"; ours is "here is a rule a
human on your team certified, and here is the source line." A regulated buyer can
put ours in front of an auditor.

### How do you make money? What are the margins?

Free for solo devs; per-seat floor + skill-execution consumption for teams. Margins
are **structural, not inference-arbitrage** (we never anchor on token savings — that
races to zero). Compilation (extract/judge/distill) runs client-side and is
deterministic by default — zero LLM calls on partner data, so raw data never
leaves the customer's machine at all, which is the enterprise trust story.
Serving runs on our hosted cloud by default (a self-hosted gateway is
available as an opt-in for privacy-max partners) — that hosting + serving layer,
not inference, is the margin. Certification is a thin human step; the certified
corpus is built once, served indefinitely. Expected gross margin **80–90%**.

### Why won't a bigger model / incumbent kill you?

A better extractor makes our *inputs* cheaper and our skills *more* trustworthy —
it commoditizes step 1 of our pipeline and does nothing for certification, the
sealed corpus, or the audit trail. We are the governance layer on top of whatever
the best extractor of the day is. The moat is the accumulating per-company
certified corpus, which cannot be scraped or bought.

### Founder / team (solo-founder framing)

Solo technical founder. Risk pre-empted by shipped systems, not slides: eldrion-os
(111,678-claim live brain, CLI v1.9.x, 5 connectors) and the praxis spike (full
certify-and-execute loop green on public data, 148-test suite, 3 ADRs governing the
frozen invariants). The hard part — a fail-closed faithfulness gate that survives
model changes — is built and enforced mechanically, not promised.

### Demo video

60–90s, 5 beats — see `demo_script.md`. Recording is a manual screen capture on
top of the reproducible `praxis mcp` exchange archived in `docs/spike/S3-execution.md`.

---

## Number provenance (so nothing here is unverifiable)

| Claim | Source | Verified |
|---|---|---|
| 40 threads / 992 turns (ruff) | `data/cache/ruff/` (40 issues + 952 comments) | this repo, 2026-07-22 |
| 342 claims / 38 topics | S3 build + `SHARED_TASK_NOTES` | this repo |
| precision 1.000 / recall 0.778 | S1, 24-span holdout `evals/conversation_precision_holdout.json` | this repo |
| 1 certified skill served over MCP | `docs/spike/S3-execution.md` | this repo |
| 148 pass / 2 skip | S3 suite run | this repo |
| eldrion-os 111,678 claims, grade A | eldrion-company-brain `governance_status` | 2026-07-22 |
| eldrion-os CLI v1.9.x, 5 connectors | founder-recorded (eldrion-os) | **confirm exact figures at submit** |
