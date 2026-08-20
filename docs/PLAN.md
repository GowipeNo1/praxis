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

## §3 — The one thing to build: `praxis audit`

Nothing else. The product is already past MVP; what is missing is a demand instrument.

```
praxis audit <repo>
```

Point it at a repo's merged PRs. Output a markdown file: *"You wrote 40 conventions. Here are 14
places recent merged code contradicts one — rule permalink, violation permalink, each."*

- Reuses `distiller/skill_distiller.py:480 detect_drift` (polarity flip + value swap) and the
  existing extraction path. Days, not weeks.
- It is the outreach asset — it is what goes in the cold email.
- It tests §2 directly: if someone sees 14 of their own written rules broken and still does not
  want enforcement, the assumption is false and we learned it in two weeks.

**The gating risk, stated up front:** PR descriptions and review threads are casual discussion, and
measured precision on casual discussion is **0.058 and 0.0**. A report full of false positives burns
the lead permanently and is worse than sending nothing. So:

> **Every finding is read by a human and marked true/false before the report leaves the building,
> for the first ten repos.** No exceptions, no batching, no "spot check". If the true-positive rate
> is under ~50% on the first three repos, `audit` is not shippable as outreach and §4 falls back to
> plain personal emails with no attachment — which is still infinitely more outreach than has ever
> been done.

**Everything else is cut** for the duration: the review desk, the decay watchdog, the decision
ledger, the contradiction gate, the cited brief, S-CB0…S-CB6, the eldrion-os merge, the iTNT deck,
new ADRs that are not load-bearing for `audit`.

---

## §4 — The schedule

Week 1 is deliberately almost empty of building. Every later week is contingent on it happening.

| Week | Actions | Gate |
|---|---|---|
| **1** (18–24 Aug) | Message Kenesis. Message all 5 warm devs. Write D1. Decide D2. Act on D3. Ship the outreach hook. | 6 messages sent, runway number written, D2 in this file |
| **2** | `precheck` on 15 OSS repos, record every score including the bad ones. Build `audit`. Run it on the top 3. **Mark every false positive by hand.** Build a 100-name list. | 3 audited repos, TP rate measured |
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

---

*The single most useful line anyone here has written, `BUSINESS_PLAN.md:356`, 4 Aug:*
*"every hour spent on product right now is worth less than an hour spent getting one person to use it."*
