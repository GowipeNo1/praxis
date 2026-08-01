# Eldrion Research Strategy — the execution plan

*Prepared 2026-07-28, revised same day after adversarial review (external
"Council" critique — four independent advisor perspectives converged on the
same structural gap). The first version of this document was reshaped by grant
vocabulary (TRL labels, Stage A/B evidence) rather than by the product question
that actually matters. This version leads with that question. `plan.md` still
holds the TNDTSP/PATHFINDER sequencing; `research_and_product_roadmap.md` and
`research_statement.md` still hold the full candidate list and thread detail —
this file is the allocation decision, revised.*

---

## What changed, and why

The original version (R1–R8, phased by TRL) had a structural hole four
reviewers found independently: **every item benchmarked Praxis against an
earlier version of Praxis.** Nothing measured Praxis against the actual
incumbent — a competent engineer hand-writing `SKILL.md`. That's the real
competitive question, it's cheaper to answer than anything else in the
portfolio, and it should have come first.

Also corrected: R2 (the weak-supervision negative result) was filed as a cheap
evidence-packet line. It's actually the empirical spine of the whole
faithfulness thesis — an unsupervised precision estimator that ranks flask at
0.92 against a true 0.058, while *under*-calling ruff at 0.45 against a true
0.75, is anti-correlated with ground truth, not just noisy. That's the citable
reason learned judgment can't be trusted here, which is the reason
by-construction selection is worth building at all.

---

## Track A — ship the evidence that already exists (this week, next week)

- [ ] **R2, written up as a public technical note**, not a grant appendix. State
      the anti-correlation finding plainly: naive-moment and triplet estimators
      disagree with each other and with ground truth, in opposite directions,
      on the same low-base-rate repo. This is close to done — it needs writing,
      not researching.
- [ ] **R4, run and published** — `token_delta.py` across a real question set,
      reported honestly regardless of outcome. This is a kill-signal for a core
      value prop, not a nice-to-have: if bytes-served against the brain comes
      out neutral versus raw-file scanning, that's a result to know now, in
      week one, not discover later.

Both are credibility artifacts that work simultaneously on grant reviewers, YC,
and design partners — no audience-specific rewrite needed.

---

## Track B — the incumbent benchmark (R0, new, the actual priority)

**The experiment nobody has run:** pick three repos. Hand-write `SKILL.md` for
each, timeboxed to one hour per repo — the realistic budget a team actually has,
not an idealized one. Compile the same three repos with Praxis. Compare.

**Two things to measure, and they have different readiness:**
- *Token/byte cost* — `token_delta.py` already does this; this half is genuinely
  days.
- *Task success* — an agent attempts a real task using each skill source,
  scored pass/fail. **This needs an eval loop that doesn't clearly exist yet.**
  Flagging this now rather than discovering it mid-week: if that harness has to
  be built, not just run, budget more than "before Friday" for the full
  experiment. Start it anyway — even the token-cost half alone, shipped first,
  is informative — but don't let an optimistic timeline become a reason to skip
  the harder, more decisive half.

**Why this gates everything downstream:** if Praxis loses to a timeboxed human
on task success, every research item below is premature — better to learn that
in week two than week ten.

---

## Track C — the ranker (R1), conditional on Track B

Only start if Track B shows selection quality is where Praxis actually loses
(not token cost, not general polish — specifically selection/extraction
quality). If it starts: attach a real number to "label additional spans" before
beginning — span count, hours, done-condition — the same discipline the rest of
this folder already asks of every other claim. **If that number exceeds roughly
20 hours of founder time, don't start it now** — it's not free just because it's
research.

---

## Everything else — one paragraph each, zero hours committed now

- **R5 (provenance/sealing formalized).** Write the narrowed guarantee down —
  what property the hash-chain actually gives, under what threat model — in a
  few hours, in parallel with anything else, because doing this honestly will
  produce something close to "provenance of spans is guaranteed; correctness of
  claims is not," which is a sharper, more defensible positioning claim than a
  broad one a reviewer can break in one sentence. Hold the counsel fees and
  the Section 3(k) fight until *after* Track B — don't spend money confirming
  IP around a mechanism whose product value isn't yet confirmed.
- **R3 (semantic drift v1), R6 (judge calibration), R7 (faithful generation),
  R8 (cross-tenant privacy)** — planned work, TRL 1, not started. That's a
  legitimate statement for a Stage A self-declaration, not a gap to disguise.
  Detail for each stays in `research_statement.md`; nothing here commits hours
  to them yet.

---

## Portfolio-level kill criterion

If Track A (public) and Track B (run) produce no new design-partner
conversation within four weeks, the bottleneck isn't research quality and this
allocation is wrong — stop and re-diagnose rather than push further into Track
C on schedule regardless.

---

## The one thing to do first

Pick three repos tonight. Timebox one hour of hand-written `SKILL.md` per repo
tomorrow. Compile the Praxis versions against the same three. Get the token-cost
comparison this week regardless of whether the task-success harness is ready —
partial evidence now beats complete evidence in three weeks.
