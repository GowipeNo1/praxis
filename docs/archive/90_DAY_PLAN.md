# The next 90 days — 12 Aug to 11 Nov 2026

*Written 2026-08-12 (Wednesday), against Gustaf Alströmer's *How to get your first customers* and
Kat Mañalac's *The best way to launch your startup* (both YC). Strategy lives in
`docs/BUSINESS_PLAN.md` and `docs/GTM_AND_FUNDING.md`; this is the execution schedule.*

**The goal for 90 days, stated once: one paying customer and a repeatable demo.** That is
`BUSINESS_PLAN.md` §6 Phase 1's exit criterion, unchanged. Everything below serves it.

---

## The arithmetic that should reorganise your calendar

Alströmer's sales-funnel example, quoted because it is the single most useful number in this plan:

> *"I'm sending 500 outreach emails… 50% open rate… 5% will respond, that's about 20 potential
> customers, 50% of those convert to demo… that's 10 demos… only 2 end up becoming customers."*

And the failure mode, which is exactly ours:

> *"In the second example I'm sending 100 outreach emails. It feels like a lot to me. If I keep
> the conversion rates constant… I actually end up with zero customers. And the conclusion the
> founders draw after this is that sales is not working for me… **This is simply wrong. You did
> not do enough outreach.**"*

**We have contacted one prospect.** Kenesis, on 2026-07-28, never followed up. At Alströmer's
conversion rates, one outreach produces zero customers with near-certainty — which is precisely
what happened. **This is not evidence the product is unwanted. It is evidence that no sales
process has been run.**

So the plan's spine is volume: **~500 outreach contacts over 90 days ≈ 25/week ≈ 5 per working
day.** That is small daily work, and it is the thing that has never happened.

**Rule: the daily outreach block happens before any code.** Alströmer again — *"the most common
way [founders avoid this] is believing that you can recruit people by just writing more code."*

---

## Two corrections to the existing plan, from these sources

**1. Sell to startups first, even though the ICP is 50–500 person orgs.**

> *"Selling to startups is the easiest category… bigger companies have more bureaucracy, more
> processes, they even have a specific department that is in charge of negotiating with you."*
> — Alströmer

`BUSINESS_PLAN.md` §3 targets 50–500-person engineering orgs, and that is right for the *market*.
For the *first two customers* it is the hardest possible starting point. The refinement: target
**10–60 person engineering teams that write their conventions down** — small enough to have no
procurement, big enough to be genuinely multiplayer (§3's rule that solo devs are not the audience
still holds — you need a second party for a certified rule to mean anything).

**2. Do not run free pilots past the first one.**

> *"If you don't charge your customers they are not a customer… You should not offer free trials in
> B2B sales. Go for a money-back guarantee and go for the ability to opt out instead."*
> — Alströmer

`BUSINESS_PLAN.md` §6 plans free design partners in exchange for a reference. Keep that for **one**
partner — the case study genuinely is worth more than the money at n=1. From the second onward,
quote a price, and use a 30-day money-back guarantee or a monthly opt-out instead of a free trial.
A free pilot that stalls teaches you nothing; a price conversation teaches you everything, including
when the answer is no.

---

## Week 1 · Wed 12 – Sun 16 Aug — ship the application, unblock the launch

*The only week with an externally fixed deadline. PearX early deadline is Sunday 16 Aug, 11:59pm PST.*

| Day | Work |
|---|---|
| **Wed 12** | **Message Kenesis.** One message, no preamble, ask directly whether they installed it and offer 20 minutes to help. Open 15 days — the highest value-per-minute action available.<br>Upload `F:\Download\Eldrion.mp4` to YouTube, unlisted, paste the link into `docs/pearx/application_answers.md`. |
| **Thu 13** | Rebuild the deck's Ask slide per `docs/fundraising/deck_outline.md` §9; strip the "Applying to iTNT PATHFINDER" footer. Export PDF.<br>Confirm your LinkedIn URL resolves. |
| **Fri 14** | **Submit the PearX application.** Do not wait for Sunday — a form submitted Friday can be fixed Saturday if something breaks.<br>Submit the iTNT EOI, which is ready and needs no incorporation. |
| **Sat 15** | **The expense hour** (`pearx/funding_plan.md` §6): open the GCP billing console, open the card statement, write down the monthly total. Chase the CA for the fee estimate already requested in `docs/itnt/ca_email.md`. Write down each founder's personal runway in months. |
| **Sun 16** | Fix `eldrion.in`. Minimum viable, per Mañalac's silent-launch bar: *"a domain name, your company name, a short description, a way for users to contact you, and a call to action."* Nothing more. A launch that drives traffic to a placeholder wastes the launch. |

**Also this week, in the gaps:** the conversation with Athithya about the Jan–Apr 2027 cohort vs.
his final term (`docs/pearx/gaps.md` §3), and one afternoon asking your network — SRM alumni,
ICICDA co-authors — whether anyone can introduce you to a Pear portfolio founder.

---

## Week 2 · Mon 17 – Sun 23 Aug — build the launch asset

| Day | Work |
|---|---|
| **Mon 17** | Run `praxis precheck` across 15 open-source projects with strong ADR/RFC/contributing culture. Record every score, including the bad ones. |
| **Tue 18** | Compile + certify the top scorer. Time the human half of certification — this is **time-to-first-certified-skill on a repo you didn't write**, defined in `docs/yc/metrics.md` and never once measured. |
| **Wed 19** | Compile + certify #2 and #3. |
| **Thu 20** | Host all three publicly, queryable over MCP. No new product work — the gateway already serves this. |
| **Fri 21** | Write the launch post. Angle: *we measured where our own extractor fails, and published it* — 0.058 on flask, 0.0 on express, three of four research probes failed their pre-registered gates. Carry the working public brains as the demo. |
| **Sat 22** | **Build the prospect list — 200 names minimum.** Columns per Alströmer: industry, company, title, name, email, LinkedIn. Sources: contributors to the repos you just compiled, Chennai engineering orgs, SRM network, YC-adjacent startups. Set up a free CRM (he suggests apollo.io, close.com, pipedrive, hunter.io). |
| **Sun 23** | Draft the outreach email. Alströmer's spec, followed exactly: **max 6–8 sentences, plain text, no HTML, no jargon**, say you are the founder, one line of social proof, link to the site, one clear ask. Write three variants. |

---

## Week 3 · Mon 24 – Sun 30 Aug — launch, then start the funnel

| Day | Work |
|---|---|
| **Mon 24** | **Show HN.** Post in the morning US time. Stay at the keyboard all day and answer every comment personally. |
| **Tue 25** | Relevant subreddits and any communities you are genuinely part of. Mañalac: *"launch communities you're genuinely engaged with — be authentic."* |
| **Wed 26** | Triage inbound. Every person who engaged goes into the CRM. Reply to all of them individually. |
| **Thu 27** | **Outreach begins: 5 emails/day, every working day, from here to the end of the plan.** |
| **Fri 28** | 5 emails. First demos likely start landing — take every one yourself. |
| **Sat 29** | Write up what the launch actually produced: traffic, signups, comments, conversations. Numbers, not impressions. |
| **Sun 30** | Rest, or overflow. A 90-day sprint with no recovery day fails in week 6. |

**If the launch flops, that is normal and it is not a stopping condition.** Mañalac: *"Airbnb
launched three times before they really started to get users… launching and having no one care
feels terrible, but it's not a reason to give up. It's a reason to iterate and launch again."*
Relaunch in week 7 with a second batch of compiled repos.

---

## Weeks 4–7 · 31 Aug – 27 Sep — the numbers game

**This is the phase that has never been run, and it is mostly repetition. The daily rhythm is the
plan.**

**Every working day:**

| Block | Work |
|---|---|
| **First 90 minutes** | 5 outreach emails. Before anything else. No exceptions — this is the block that gets eaten by "just one more fix" |
| **Midday** | Every demo/call that got booked. **You run them, personally.** Alströmer: sales *"has to be part of the DNA of the founders"* |
| **After each call** | Update the CRM: which stage, what they said, why they did or didn't move. The conversion rates you are collecting are the point |
| **Afternoon** | Product work — but only what a real conversation asked for |
| **Friday** | Review the funnel: sent → opened → replied → demo → closed. Four weeks in you will have real percentages instead of Alströmer's illustrative ones |

**Weekly targets:** 25 outreach, 2–3 demos, 1 new design-partner conversation.

**In every call, ask the pricing-discovery questions** (`GTM_AND_FUNDING.md` §4.3): what budget
line would this come from, what do you pay per engineer for AI coding tools today, who signs off.
This is the only real price data that exists anywhere.

**Qualify hard and let people go.** Alströmer: *"don't be afraid of letting customers go… if
someone is dragging you along two or three calls, 'we should talk again in six months' is totally
fine to say."* Your qualifying question is already built: **do you have your conventions written
down?** Run `praxis precheck` on the prospect's public repo before the call if there is one.

**Gate at end of week 7 (Sun 27 Sep):** ≥100 outreach sent, ≥8 demos run, **≥1 confirmed active
user** whose agent has read a certified skill. If outreach is under 100, the problem is the block,
not the market.

---

## Weeks 8–11 · 28 Sep – 25 Oct — convert

Same daily rhythm, plus:

| | Work |
|---|---|
| **Week 8** | Quote a price for the first time. Money-back guarantee or monthly opt-out, never a free trial. Expect the first no on price — that is data, not failure |
| **Week 9** | **Second launch.** New compiled repos, and whatever the first design partner produced. Mañalac's whole thesis is that launching is continuous |
| **Week 10** | **PearX regular deadline is Sun 4 Oct** — if the early application produced nothing, resubmit with everything learned since. Convert one partner to a paid pilot, priced low and short |
| **Week 11** | Write the case study: their measured numbers, their governed agents. The reference is worth more than the invoice |

**Gate at end of week 11 (Sun 25 Oct):** ≥1 paid pilot, or a clear written reason why not.

---

## Weeks 12–13 · 26 Oct – 11 Nov — consolidate

| | Work |
|---|---|
| **Week 12** | Set list price from ≥3 real conversations. Decide per-seat vs certification-based (`GTM_AND_FUNDING.md` §4.1) — that structural question stays open until customers answer it |
| **Week 13** | Measure both real metrics: certified-skill executions/week from a live workspace, and time-to-first-certified-skill end to end. Both are defined in `metrics.md` and neither has ever been measured on a real user.<br>Re-check the §5.3 fundraising trigger list. Rewrite the deck's traction slide with an actual number in it |

---

## The four numbers to put on a wall

Everything else is commentary.

1. **Outreach sent** — target 500 by 11 Nov
2. **Demos run** — target 20
3. **Confirmed active users** — target 3
4. **Paying customers** — target 1

Update weekly. If #1 is behind, nothing else can be.

---

## What this plan deliberately does not include

- **Press.** Mañalac: *"if you're an early stage company that hasn't raised say a million or more,
  it's going to be incredibly hard to land press stories… it will not get you to product-market
  fit."* Skip it entirely for 90 days.
- **Paid ads.** No validated conversion path yet.
- **Hiring.** Not before a paying customer.
- **New features not requested by a real conversation.** The hardest rule here, and the one this
  team is most likely to break.
- **A rigid script for days 30–90.** Weeks 4 onward are a rhythm and a set of gates rather than 60
  scripted days, because by week 4 real customer conversations should be redirecting the work — and
  a plan that ignores them would be theatre. If nothing has redirected it by then, that itself is
  the finding.

---

**Sources:**
[How to get your first customers — Gustaf Alströmer, YC](https://www.ycombinator.com/library/Ip-how-to-get-your-first-customers) ·
[The best way to launch your startup — Kat Mañalac, YC](https://www.ycombinator.com/library/Ir-the-best-way-to-launch-your-startup)
