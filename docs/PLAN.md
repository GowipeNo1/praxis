# The plan

*Written 2026-08-20. Supersedes `GTM_AND_FUNDING.md`, `90_DAY_PLAN.md`, `STRATEGY_5Y.md` and
`PLATFORM_PLAN.md` — all moved to `docs/archive/` and no longer operative.*

`BUSINESS_PLAN.md` stays as the strategy reference. **This file is the only operating plan.**
`SCOREBOARD.md` is the only place progress is recorded. Everything else in `docs/` is either an
ADR, a schema, or archive.

This document exists because five earlier documents each diagnosed the same failure correctly and
none of them changed behaviour. So the load-bearing part of this plan is not the prose — it is
§0, the mechanism.

---

## §0 — The mechanism (the only new thing here)

Prose has failed four times. The gate is now code, in the same idiom as `faithcheck_gate.py`.

**`.claude/hooks/outreach_gate.py`** — a PreToolUse hook on `git commit`. It reads
`docs/SCOREBOARD.md`, and:

1. **Blocks any `docs:`, `docs(...)`, `style(deck)`, or `fix(deck)` commit** when this week's
   row 1 (messages sent) is under 5. Writing is allowed *after* the week's outreach floor is met,
   never instead of it.
2. **Blocks the creation of any new file under `docs/`** that is not `docs/adr/*` or a `*-schema.md`.
   No sixth strategy document is possible.
3. Never blocks `feat:`, `fix:`, `test:`, or `chore:`. Building is not the problem.

Bypassing it is `--no-verify`-shaped: possible, and a decision you have to make consciously.
The point is not enforcement against a saboteur. It is that the cheapest action — writing a
document — stops being free.

**Weekly ritual, Monday, 15 minutes:** update `SCOREBOARD.md`, log the previous week's row,
nothing else. That is the entire process overhead.

---

## §1 — Three decisions, this week, written down

These are inputs to everything below. Until they exist the plan cannot be scheduled, only hoped for.

**D1 — Runway, in months.** Sum GCP + tooling + the CA quote + personal burn. One number in
`SCOREBOARD.md`. It has been "the most important unknown in the entire plan" since 12 Aug and
has never been computed. **Deadline: today.**

**D2 — Founder status.** Pick one, in writing, in this file:

- **(a) Company.** Job search stops. If D1 < 6 months, compress everything below toward the first
  invoice and drop weeks 5–8 of §4.
- **(b) Job, Praxis on nights and weekends.** Legitimate. Then: stop incorporation, pause the
  intern program, drop the accelerator track, run Praxis as an OSS-corpus project. §3 and §4 shrink
  to a weekend cadence and that is fine.
- **(c) Job that funds an outbound hire.** Take the best offer, pay one person to do §4 full-time.

**(d) — continue both implicitly — is what is happening today and is the one option that fails.**
The mechanism is not time; it is that a founder with a live job process rationally prefers the
deck (a portfolio piece that survives either outcome) to the email (worth sending only if you are
still here in six months). No scheduling system fixes that. Only D2 does.

**D3 — The interns.** Contingent on D2. Under (a): repoint all three at §3 — one on the audit
report's accuracy pass, one on the prospect list, one on the three public brains. Under (b) or (c):
end the program honourably this week, before more IP-assignment paperwork accrues against an
entity that does not exist.

---

## §2 — What is actually being tested

One sentence, and the whole company rests on it:

> **A team that has already written its engineering standards down will pay to have their AI
> agents provably follow those standards — rather than pasting those same standards into a
> `CLAUDE.md` / `AGENTS.md` / `.cursorrules` file for free.**

**The competitor to beat is a markdown file the team wrote themselves, that works about 80% of the
time, that nobody measures, and that costs nothing.** Not Plane, not Glean, not Cortex. Every
strategy document in this repo analysed competitors the buyer has never used and never named this
one. It is now named. Every future positioning claim must answer it explicitly or it does not ship.

Two structural consequences, both previously unstated:

- **Lintable standards are out of scope.** If CI can check it, CI already does — free, deterministic,
  with *stronger* proof than a citation. The addressable wedge is the standards that cannot be
  linted and do not fit in a rules file: architecture decisions, cross-cutting prose conventions,
  the "why". That slice is narrower than any document here has assumed. It has never been sized.
- **The audit mandate does not exist yet.** The anti-fragility argument (`BUSINESS_PLAN.md:161`)
  is logically sound and commercially dated: no auditor is currently asking "prove your agent
  followed your approved standard." The seal is a bet on 2027+, not a 2026 revenue line. Bank it;
  stop leading with it.

**Therefore the wedge inverts: sell the diagnosis, not the cure.** Nobody buys enforcement for a
failure rate they cannot see. Make it visible first, for free, from their own repo.

**And lead with token cost in first meetings.** It needs no mandate, no incident, and no belief in
governance; a CFO grants it in one sentence. `BUSINESS_PLAN.md:211` already said to lead with it —
and every deck since led with governance instead. That override stops here.

**Kill criterion, fixed in advance:** if 10 conversations produce fewer than 3 dated incidents and
fewer than 2 unprompted installs, this assumption is false. The wedge then moves to token-cost
reduction, the buyer moves from VP Eng to platform lead / CFO, and the seal becomes a moat we hold
rather than a thing we sell. Write that outcome into this file, do not argue with it.

---

## §3 — The instrument: send the extraction, not the violations

**Build nothing.** An earlier draft of this file specified a `praxis audit` command that reports
*violations* — "14 places merged code contradicts a rule you wrote." That was wrong on the facts,
and the repo already knew it:

- `distiller/skill_distiller.py:480 detect_drift` does **not** compare code to rules. It compares
  prose to prose — polarity flips and value swaps between claims and skill steps.
  `brain/governance.py:156` states the boundary: *"Drift v0 (S5) catches polarity flips only."*
- The checker that *does* read code shape is `compiler/ast_rule.py`, and it **failed its gate**.
  S-IN3c, 2026-07-31, ADR-0017: in-sample 1.000/1.000, held-out (flask) precision **0.700** against
  a 1.000 bar. The failure is structural, not a tuning miss — **no threshold clears both splits**
  (0.25–0.30 → held-out precision 0.700; 0.40 → in-sample recall 0.750). It ships wired into
  nothing and S-NS1 stays closed on that result.

A violation report built on this lands in a stranger's inbox **wrong about 3 findings in 10**. This
file already says a wrong report burns the lead permanently. We measured that it would be wrong
three weeks before anyone proposed sending it.

**So the instrument inverts. Send the extraction and ask what it got wrong:**

> *"I compiled your contributing guide and ADRs and pulled out 40 conventions your project states.
> Here they are, with permalinks. Three I'm not confident about. Which ones did I get wrong?"*

Why this is both the honest instrument and the lazy one:

- **It runs on the number we actually clear** — 0.750 on ruff, 0.525 on a held-out document
  corpus — not 0.700 on an unshipped probe.
- **Being wrong is the feature.** "Which did I get wrong?" turns a false positive into engagement.
  The violation framing turns the same error into a credibility loss.
- **The reply is the discovery call.** A maintainer correcting the extraction is a maintainer
  reading their own conventions and telling you which ones matter — question 4 in §4, answered free.
- **It builds nothing.** `praxis precheck`, `praxis build` and `praxis skills draft` already do it.

**Ship a violation report only after ADR-0017 clause 3 is cleared**, which is exactly what S-NS1 is
gated on. Not before, under any deadline pressure.

**Everything else is cut** for the duration: the review desk, the decay watchdog, the decision
ledger, the contradiction gate, the cited brief, S-CB0…S-CB6, the eldrion-os merge, the iTNT deck.

**One thing that is not cut, because it is free:** carry the sprint log's findings into the
business documents. `SPRINTS.md` is measurably more honest than `BUSINESS_PLAN.md`, the deck and
the applications, and none of its limits have reached them. That gap is what a diligence call finds
first. Three specifically, all already written down and all absent from every outbound document:

1. **Local certification degrades to self-attestation.** S-X3: the chain proves self-consistency,
   *not* authorship. S-X5: quorum raises the number of identities required, not the strength of any
   one — one operator holding the store can approve as each name in turn. S-M1: only the gateway's
   session `sub` is authenticated. **This is the strongest hosted-only argument we have** and it is
   better than the four product reasons in `yc/positioning.md`. Say it first, before a security
   reviewer asks.
2. **S-N0 is the best launch material we own and it is under-used.** An independent blind relabel
   measured **κ=0.753, 87.5% agreement**, and found the stored labels apply two criteria the written
   rubric never states — which establishes the recorded document precision **0.5250 is conservative,
   not inflated.** Third-party evidence that we graded ourselves harder than our own rubric
   required. First paragraph of the launch post.
3. **`precheck` does not yet qualify our own ICP.** S-ICP1's density signal is thread-specific and
   **inverts on document-structured prose** — praxis's own `docs/adr` scores lowest of everything
   measured. So it qualifies *thread* corpora, and the ICP is docs-heavy teams. Do not present a
   `precheck` score to a docs-heavy prospect as a qualification.

---

## §4 — The schedule

Week 1 is deliberately almost empty of building. Every later week is contingent on it happening.

| Week | Actions | Gate |
|---|---|---|
| **1** (18–24 Aug) | Message Kenesis. Message all 5 warm devs. Write D1. Decide D2. Act on D3. Ship the outreach hook. | 6 messages sent, runway number written, D2 in this file |
| **2** | `precheck` on 15 OSS repos, record every score including the bad ones (and note §3.3 — it does not qualify docs-heavy repos). Compile + draft the top 3. **Read every extracted convention by hand and mark the ones you doubt** — those become the "three I'm not confident about" in the email. Build a 100-name list. | 3 extractions reviewed, 100 names |
| **3** | Host the 3 brains publicly over MCP (gateway already serves this). Fix `eldrion.in`: one sentence, three brains, one CTA. Write and post the launch: *"we measured where our own extractor fails"* — 0.058 on flask, 0.0 on express, 3 of 4 probes failed. Show HN, US morning, sit at the keyboard all day, answer every comment. | Launched. First time ever. |
| **4** | 5 personalised emails per working day, each referencing something specific from that person's repo, audit report attached. Never stops after this week. | 25 sent, ≥3 conversations |
| **5–6** | 25/week sustained. Every call runs the five discovery questions below. Pricing questions in every one. | 10 conversations, ≥3 installs |
| **7–8** | Convert one to a paid pilot — priced, short, 30-day money-back, **not** a free trial. From prospect #2 onward, always quote a price. | **First invoice** |
| **9–12** | Case study. List price derived from ≥3 real conversations. Push to 10 active. | 10 active, ≥2 paying |

**Discovery questions. Ask all five before describing Praxis. If you pitch first, every answer
after it is worthless.**

1. Walk me through the last time an AI agent wrote code on your team that you had to fix in review.
   What was wrong with it?
2. How does your team currently tell agents about your conventions? Take me through exactly what
   you've set up. *(This is the whole study — everything else is context.)*
3. When that setup doesn't work, what do you do about it?
4. Who decides what counts as the right way to do something, and how does anyone else find out?
5. If your CTO asked tomorrow for evidence that agent-written code followed your standards, what
   would you do?

**Signals that count** (behaviour, not sentiment): a *dated* incident; a rules file edited in the
last month that they can name a failure of; they name a person who'd care about proof before you
raise it; they ask to try it without you offering; they install within 72 hours; **they message you
when it breaks.** Silence is the failure signal — and we have had 23 days of it from the only
prospect we ever contacted.

---

## §5 — Standing prohibitions

Carried forward from `archive/GTM_AND_FUNDING.md` §7, plus two new ones.

- No fabricated market size. No TAM until a customer answers what they'll pay.
- No paid acquisition, no PR firm.
- **No hiring before one paying customer.** Already violated; D3 resolves it.
- No vertical features for a single customer's industry.
- **No new strategy document. Ever again, under this plan.** Hook-enforced (§0). Corrections go in
  this file or in `SCOREBOARD.md`.
- **No positioning artefact ships without answering the free-markdown-file question** (§2).
- **No new connector.** Thirteen connector modules exist; Slack, Jira and Confluence are casual-
  discussion media — the shape measured at 0.058 and 0.0 — and per S-K4 and S-K5 neither was ever
  tested against a real workspace or a real Jira site. That is intake built for the corpus our own
  held-out numbers say we cannot read. Same pattern as §0's failure, one layer down.
- **No claim ships in an outbound document that contradicts `SPRINTS.md`.** The sprint log wins.

---

*The single most useful line anyone here has written, `BUSINESS_PLAN.md:356`, 4 Aug:*
*"every hour spent on product right now is worth less than an hour spent getting one person to use it."*
