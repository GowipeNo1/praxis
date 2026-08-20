# Eldrion — go-to-market, revenue and funding strategy

*Written 2026-08-12, through the YC startup-fundamentals lens. **This does not restate the
business plan.** Positioning (§2), ICP (§3), use cases (§4), unit arithmetic (§5), the Phase 0/1/2
sequence (§6) and the risk register (§8) are already written and good — see
`docs/BUSINESS_PLAN.md`. The five-year spine is `docs/STRATEGY_5Y.md`. The 18-month capital need
is `docs/pearx/funding_plan.md`.*

*This file covers only what none of those contain: **how you launch, how you distribute, how you
price, how you actually run a raise, and what the YC bar says is broken.** Same honesty rule as
every other document here — measured figures are cited, assumptions are labelled, and nothing
claims a status that has not been granted.*

---

## 0. The index — what exists, so this stops being re-derived

| Question | Answered in |
|---|---|
| What are we, who buys it, why now | `BUSINESS_PLAN.md` §2, §2b, §3 |
| What does a customer do with it | `BUSINESS_PLAN.md` §4 |
| Price × seats × customers → ARR | `BUSINESS_PLAN.md` §5 |
| Phase 0 → 1 → 2 milestones | `BUSINESS_PLAN.md` §6 |
| Five-year arc, corpus → model | `STRATEGY_5Y.md` |
| How much capital, spent on what — verified rates vs. decisions vs. unknowns | `pearx/funding_plan.md` |
| **How we launch, distribute, price, and raise** | **this file** |
| Day-by-day execution schedule, Aug–Nov 2026 | `90_DAY_PLAN.md` |
| Investor deck outline (VC-framed, YC seed template) | `fundraising/deck_outline.md` |
| Data room, investor FAQ, IP caution | `fundraising/data_room.md` |
| PearX application + its gaps | `pearx/application_answers.md`, `pearx/gaps.md` |

---

## 1. The verdict the YC lens returns, before anything else

Run this company against YC's actual pre-launch checklist and one line fails catastrophically
while the rest pass:

| YC bar | Us | |
|---|---|---|
| 2–4 co-founders | 2 | pass |
| ≥50% engineers | 1 of 2 full-time technical, author of every line | pass |
| MVP shipped in ≤2 months | Full loop deployed, 610 + 1,217 tests, live gateway | **overshot — built far past MVP** |
| Launched to real users | **Zero confirmed users, three months in** | **FAIL** |
| Each founder ~1 year runway | **Never stated in any document in this repo** | **unknown — see §6** |
| All founders quit their jobs | One full-time; one part-time finishing a degree | partial |

**YC's single most-repeated piece of advice is *launch*. This company has never launched.** Not
"launched and it went badly" — never launched. No Show HN, no Product Hunt, no public post, no
landing page with a conversion path, no signup anyone outside the founders has completed. The
product was sent to exactly one prospective design partner on 2026-07-28 and installation was
never confirmed.

`BUSINESS_PLAN.md` §9 already reaches this conclusion in its own words — *"every hour spent on
product right now is worth less than an hour spent getting one person to use it"* — and it was
written on 2026-08-04. **Eight days later the user count is still zero and this session produced
three more strategy documents.** That pattern is the actual risk, and no amount of further
planning is the cure for it. Everything below is written to be executed, not read.

**The one-line strategy: launch publicly this month, using the open-source corpus play as the
launch vehicle, and let that produce both the first users and the fundraising story.**

---

## 2. Launch strategy — the thing that has never happened

### Why this is not the same as "get a design partner"

Phase 0 in `BUSINESS_PLAN.md` §6 is a *sales* motion: message Kenesis, land two more design
partners. Correct, and still the priority. But it is one-to-one, it has been open since
2026-07-28, and it has produced zero confirmed users. **A public launch is the parallel
one-to-many motion, and it costs nothing but a weekend.** They are not alternatives; the launch
generates the inbound that makes the design-partner conversations warm instead of cold.

### The launch asset you already own and have not used

You have compiled **public repositories** with measured results: `astral-sh/ruff` (0.750),
`kubernetes/community` (0.525). Those runs produced real certified skills, cited to real
permalinks, served over real MCP. That is a **publishable artifact**, not a screenshot.

**The launch is: publish the compiled brains for well-known open-source projects, free and
public, and let people query them.**

Why this works where a generic "we built a company brain" post does not:

1. **It is proof, not a claim.** Anyone can click a permalink and check a rule against ruff's
   actual issue thread. The whole product thesis is *"prove it"* — the launch should be the
   product doing exactly that in public.
2. **It reaches the buyer where they are.** Engineers who care about ruff's conventions are the
   champion persona from `BUSINESS_PLAN.md` §3 — staff engineers who wrote standards and watch
   agents ignore them.
3. **It is pre-qualified lead generation.** `praxis precheck` scores a repo's corpus shape. Every
   project that scores well is both a good demo *and* a signal that the team behind it writes
   conventions down — the exact qualifying question from §2.
4. **It costs nothing.** No ad spend, no PR firm. YC's guidance on PR firms as an early-stage
   money-waster applies directly.

### Concrete launch sequence (executable in ~2 weeks)

| Step | What | Notes |
|---|---|---|
| 1 | Run `praxis precheck` on 10–15 well-known OSS projects with strong ADR/RFC/contributing culture | §9 item 3 already says to do this with 5. Do more; it is cheap. Candidates beyond the two measured: projects with formal RFC processes and written contributor guides |
| 2 | Compile and certify the top 3–5 scorers | Certification is the human step — this is founder time, and it is the honest bottleneck |
| 3 | Host them publicly, queryable over MCP, free | The gateway already serves this. No new product work |
| 4 | Write the launch post | Angle below |
| 5 | Show HN + relevant subreddits + Hacker News timing | DIY, per YC. No firm |
| 6 | Landing page with one conversion action | **[GAP]** — see §2.1 |

### 2.1 The landing-page gap

`eldrion.in` is confirmed live (HTTP 200, verified 2026-08-03) but the iTNT answers file flags an
open question nobody has closed: *"confirm it actually describes the product, not a placeholder
landing page."* **A launch that drives traffic to a page with no conversion action wastes the
launch.** Before step 5 the page needs, minimally: what it is in one sentence, the public
compiled brains to try, and one action — install the CLI, or request access. **[TODO — founder:
check what eldrion.in currently shows and fix before launching, not after.]**

### The launch post angle — lead with the failure, not the feature

The strongest material you have is the material most companies hide. `BUSINESS_PLAN.md` and the
deck already publish: extraction precision **0.058 on flask** and **0.0 on express**, three of
four research probes **failed their pre-registered gates**, and a 69-agent self-audit that found
**46 defects, all closed**. Engineers on Hacker News reward exactly this and punish its opposite.

A post titled around *"we measured where our own extractor fails, and published it"* — carrying
the working public brains as the demo — is far more likely to land than a launch post claiming a
company brain works. **It is also the only launch consistent with a product whose entire value
proposition is verifiable honesty.** Positioning per `BUSINESS_PLAN.md` §2's two altitudes: this
audience gets **provable enforcement** (why install it Tuesday), not the company-brain category
framing meant for panels and investors.

---

## 3. Distribution — the three channels, ranked

YC's frame: paid ads (avoid early), reference customers (B2B), usage-equals-sharing (consumer).
Applied honestly:

**Usage ≠ sharing here, and pretending otherwise would be a mistake.** Certified skills are
private to a company by design — that is the product. There is no viral loop inside a customer's
workspace, and bolting a "share" button onto a governance tool would be the exact anti-pattern YC
warns about. **Do not plan for consumer-style virality; it does not exist for this product.**

What does exist, in priority order:

### 3.1 The open-source corpus flywheel (primary — and it is genuinely yours)

Beyond the launch, this is a **repeatable** channel, not a one-off event:

- Every well-run OSS project is a free, public, pre-qualified compile.
- Each published brain is durable content that keeps working (search, links, references).
- Contributors to those projects are employed at exactly the 50–500-person orgs in the ICP.
- **It doubles as the corpus play in `STRATEGY_5Y.md`** — the five-year spine depends on
  accumulating certified knowledge, and public compiles start that accumulation before a single
  customer exists.

This is the one channel that is simultaneously marketing, proof, lead-gen and strategic asset.
It should get disproportionate effort.

### 3.2 Reference customers (primary for revenue)

YC's B2B answer, and `BUSINESS_PLAN.md` §6 Phase 0/1 already specifies it: design partners free,
in exchange for a reference and a case study; convert one to a paid pilot. Nothing to add
strategically — the gap is execution, not plan. Two notes:

- **Kenesis has been open since 2026-07-28 with no update.** One message. It is still the highest
  value-per-minute action available and has been for two weeks.
- **The case study is the asset, not the revenue.** A $500 pilot that produces a quotable
  reference is worth more than $5,000 of silent usage.

### 3.3 Content / PR (supporting, DIY)

Per YC: no PR firm, build a reporter list, warm intros, pitch real news. You have two genuinely
newsworthy things — the published-failures research posture, and (if it lands) a named design
partner. Neither is worth a paid firm. **Do not spend money here.**

### 3.4 Paid ads — no

Zero validated conversion path, untested price, no proven ICP conversion. Ads now would buy noise.
Revisit only after Phase 1's exit criterion (one paying customer, repeatable demo).

---

## 4. Pricing and revenue design — where the current model fights the moat

`BUSINESS_PLAN.md` §5 sets **$25/seat/month × ~80 seats ≈ $24k ACV**, explicitly labelled
**untested — no customer has ever been quoted a price.** The arithmetic is fine. The *structure*
has a problem nobody has named:

### 4.1 Per-seat pricing taxes the exact behaviour that is your moat

Both `positioning.md` and the deck state the network effect plainly: *"value compounds with team
size, not usage — every certification by anyone upgrades everyone's agent."* The moat is that
**more people using it makes it more valuable.**

Per-seat pricing charges the customer more for every additional person added. **You are billing
against your own network effect.** The champion who wants to roll it from 20 engineers to 200 has
to justify a 10× line item to do the thing that makes your product stick. That is a structural
friction, not a rate problem — lowering the per-seat price does not fix it.

### 4.2 The alternative worth testing: charge for certification, not for reading

The natural shape given how the product actually works:

- **Reads are free or near-free.** Every engineer's agent pulls certified skills at no marginal
  cost to the customer. This maximises adoption, which maximises stickiness, and costs you almost
  nothing — the cloud runs **zero inference** (`positioning.md`, "Margins"); serving is hosting
  cost only.
- **Certification and governance are the paid surface.** Approving skills, the review desk, drift
  detection, the audit trail, membership management — the things a *named accountable human*
  does. Priced per workspace, in bands by org size.

Why this is better aligned:
1. It prices the **governance value** (the thing regulated buyers must evidence, §3 secondary
   segment), not the seat count.
2. It removes all friction from expanding reads — the network effect runs free.
3. It matches cost structure: reads are cheap for you, certification is where the product's
   defensible work happens.
4. It survives model improvement for the same reason §3 says the company does — audit obligation
   is independent of how good the agent is.

**This is a hypothesis, not a decision.** It is exactly as untested as the $25 figure. The point
is that the *first pricing conversation with a real customer should test structure, not just
level* — ask what they would pay for, not just how much.

### 4.3 How to actually discover price with zero customers

You cannot A/B test a price with no customers, and guessing harder does not help. The sequence:

1. **Do not put a price on the design-partner deal.** Free, in exchange for a reference — already
   the plan in §6.
2. **In every design-partner conversation, ask the pricing-discovery questions directly:** what
   budget line would this come from? What do you currently pay for AI coding tools, per engineer?
   If this proved your agents followed your standards, who signs off, and what would need to be
   true? *This costs nothing and is the only real data source available.*
3. **Quote the first paid pilot deliberately low and short** — the first invoice's value is that
   it converts "would you pay?" from hypothesis to evidence (§6 already says this). Do not
   optimise revenue on deal one.
4. **Only then set list price**, from three or more real conversations, and record it with the
   same traceability discipline as everything else here.

### 4.4 Free tier — deliberate, not accidental

`BUSINESS_PLAN.md` §3 says solo developers are explicitly **not** the audience (no second party →
no multiplayer → no product). That argues against a generous free tier as a revenue path.

But it argues *for* free access as **distribution**: the deck already says "free for individual
developers," and an individual who tries it inside a 200-person company is your champion-discovery
mechanism. Keep individuals free, expect zero revenue from them, and treat the free tier as a
lead-gen channel rather than a funnel stage. **Do not build features for solo users.**

---

## 5. Funding strategy — how to actually raise, and when not to

`docs/pearx/funding_plan.md` answers *how much* (~$120–140k bottoms-up for 18 months). This
answers *how*.

### 5.1 The honest read: you are not currently in a position to run a competitive raise

YC is blunt that **growth is the primary thing investors evaluate** — team, experience and
existing investors are secondary. Growth here is zero, and has been zero since the product
existed. A general VC process opened today would be pitching architecture and founder quality
into a market that prices traction.

**That is not a reason to despair; it is a reason to pick the right instrument.**

### 5.2 Right instrument for right now: accelerators, not a seed round

Accelerators exist precisely to fund pre-traction teams on team-and-technology signal. This is
why PearX is a genuinely appropriate target rather than a long shot — you fail a seed round's bar
and meet an accelerator's. Same logic applies to any other accelerator worth applying to.

**What you show an accelerator** (and this you have, in unusual quantity): a deployed working
system rather than a deck, a falsifiable thesis, measured self-criticism including published
failures, real velocity, and a clean answer to "won't the next model kill you." Those are exactly
the four things `application_form_2026_fall.md` already identifies as working in your favour.

**Do not** run a parallel general seed process on this material. It burns the network you will
need in six months at exactly the moment your story is weakest. YC's warning about spreading
investor meetings over months applies: a slow, low-signal process is worse than no process.

### 5.3 The trigger for a real raise

Raise a proper round when `BUSINESS_PLAN.md` §6 **Phase 1's exit criterion** is met — *one paying
customer and a repeatable 30-minute demo* — and ideally when Phase 2 is in motion. At that point
the pitch changes from "this is well built" to "people pay for this and here is the curve," which
is the only pitch that reliably clears a seed bar.

**Concretely, the things that must be true before opening a general process:**

- [ ] ≥1 paying customer (any amount)
- [ ] ≥3 confirmed active users whose agents read certified skills on consecutive days
      (the retention metric already defined in `docs/yc/metrics.md`, still unmeasured)
- [ ] Time-to-first-certified-skill measured end to end on a repo the certifier did not write
      (defined in `metrics.md`; the machine half is 0.4s, the **human half has never been timed**)
- [ ] A price that came from a customer conversation, not a spreadsheet (§4.3)

Those four are the fundraising work. They are also, not coincidentally, the product work.

### 5.4 When you do raise: run it compressed

Standard YC mechanics, and they hold:

1. Build the full investor target list before contacting anyone.
2. Get warm introductions — same discipline as `pearx/gaps.md` §6 flags for PearX, where the
   current answer to "how did you hear about us" is the weakest option on their own list.
3. **Schedule every meeting inside one 1–2 week window.** Sequential meetings across months leak
   information, lose momentum, and invite passes.
4. Lead every conversation with the growth chart. Everything in this repository is supporting
   material.
5. Structure the company so you do not *need* the money — which for you means keeping burn near
   zero, which you are already doing by default.

### 5.5 The India track runs in parallel and is not a fallback

iTNT PATHFINDER, DPIIT recognition and the grant ladder in `docs/itnt/grant_eligibility.md` are a
genuinely separate capital source with a different bar — incubators select on founder credibility
× technical substance × market plausibility, and you are strong on the first two
(`BUSINESS_PLAN.md` §7). Several are non-dilutive. **Nothing in the US track requires abandoning
it**, and `pearx/gaps.md` §1/§5 already covers the only scenario where they interact (both
producing a real offer simultaneously), which is not a today problem given nothing is
incorporated.

---

## 6. The gap nobody has quantified: personal runway

`BUSINESS_PLAN.md` §8 risk 5 names founder bandwidth as *"the constraint that quietly caps
everything above."* **But no document in this repository states how many months of personal runway
either founder has.** YC's team bar assumes ~1 year of ramen-level runway each; the funding plan
in `pearx/funding_plan.md` assumes founder pay starts when funding arrives.

**This is the most important unknown in the entire plan**, because it silently sets the deadline
on everything else: if runway is 4 months, the Phase 2 timeline (120–365 days) is fiction and the
strategy should compress hard toward revenue. If it is 18 months, the current sequence is sound.

**[TODO — founder, and this genuinely gates planning]** Write down: months of personal runway for
each founder at current burn, and the date at which one of you must take outside income. Every
timeline in every document here should then be checked against that date. I cannot derive this —
it is not in the repo and not mine to estimate.

**And the related finding, added 2026-08-12:** *"at current burn"* is itself unmeasurable right
now, because **the company has never recorded its expenses** — no GCP bill, no tooling total, no
CA quote (requested in `docs/itnt/ca_email.md`, never answered). `pearx/funding_plan.md` §3 lists
every unknown and how to close it. YC's prescribed monthly line-by-line expense review has never
been run here, and it cannot be until those numbers are collected. **Current spend is probably
small — but "probably small" is not a number, and it is the denominator of the runway figure this
section asks for.**

---

## 7. The 90-day operating plan

Consolidating everything above and `BUSINESS_PLAN.md` §6 into what actually happens, in order.
Nothing here requires capital.

### Days 1–14 — launch and unblock

| | Action | Why |
|---|---|---|
| 1 | **Message Kenesis.** | Open 2 weeks. Highest value-per-minute action available. §9 has said so since 2026-08-04 |
| 2 | **Answer the runway question** (§6) — and run the first expense review: GCP console, card statement, chase the CA quote | Everything below is scheduled against it. Three numbers, listed in `pearx/funding_plan.md` §6 |
| 3 | Check and fix `eldrion.in` conversion path (§2.1) | A launch into a placeholder page wastes the launch |
| 4 | `praxis precheck` on 10–15 OSS projects; compile and certify the top 3–5 | The launch asset |
| 5 | **Submit PearX before Aug 16** — video upload + deck Ask slide are the only blockers (`pearx/application_answers.md`) | Deadline is external and fixed |
| 6 | Submit the iTNT EOI — ready, needs no incorporation | Parallel capital track |

### Days 15–45 — launch, then convert

| | Action | Why |
|---|---|---|
| 7 | **Publish the compiled OSS brains + launch post. Show HN.** | The launch that has never happened (§2) |
| 8 | Every inbound conversation → pricing-discovery questions (§4.3) | Only available source of real price data |
| 9 | Land 2 more design partners from launch inbound + SRM/Chennai network | §6 Phase 0 |
| 10 | Instrument TTFCS (human half) and skill-reads/week for real | `metrics.md` defines both; neither has ever been measured on a real user |

**Exit criterion (unchanged from §6): 1 confirmed active user, with a number attached.**

### Days 46–90 — first invoice

| | Action | Why |
|---|---|---|
| 11 | Convert one design partner to a paid pilot, priced low and short | Converts "would you pay" to evidence |
| 12 | Publish the case study | The reference is the asset (§3.2) |
| 13 | Set list price from ≥3 real conversations; decide per-seat vs certification-based (§4.2) | Structure, not just level |
| 14 | Re-check the §5.3 fundraising trigger list | Raise only when it is met |

**Exit criterion (unchanged from §6): 1 paying customer and a repeatable 30-minute demo.**

---

## 8. What this plan refuses to do

Stated explicitly so it is not quietly reintroduced later:

- **No fabricated market size.** `BUSINESS_PLAN.md` §5's rule stands — no TAM until a customer,
  not a spreadsheet, answers what they will pay. Repeated in `pearx/funding_plan.md`.
- **No paid acquisition** before a validated conversion path (§3.4).
- **No PR firm** (§3.3).
- **No hiring** before Phase 1's exit criterion. YC's bar — only hire if it raises the company's
  average — plus a two-person team with zero revenue means the answer is currently no for
  everyone.
- **No vertical features** for a single customer's industry. `BUSINESS_PLAN.md` §3's guardrail:
  that is consulting wearing a product's clothes.
- **No more strategy documents until there is a user.** This one included. The binding constraint
  is execution, and §1 exists to keep that visible.
