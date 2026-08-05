# Eldrion — business plan

*Written 2026-08-04. Every figure about our own product is measured and traceable to this
repository. Every figure about the market is an **assumption, labelled as one**, because we
have never commissioned or validated a market study and inventing one would poison the
rest of the document.*

---

## 1. Where we actually are

| | |
|---|---|
| **Built** | Full loop deployed and tested — extract → judge → distill → certify → seal → serve. 610 tests in the compiler, 1,217 in the client. Hosted gateway live on Cloud Run with per-user auth. Serves into 5 agent surfaces over MCP. |
| **Measured** | Extraction precision **0.750** on the tuned corpus, **0.525** on a held-out document corpus, **0.058** and **0.0** on two held-out casual-discussion corpora. |
| **Sold** | **Nothing.** Zero revenue, zero paying customers, **zero confirmed users.** |
| **Team** | Two co-founders. One full-time technical, one part-time on GTM finishing a degree. |
| **Company** | Not yet incorporated. |

**That table is the whole strategic problem in one frame: the engineering is far ahead of
the commercial.** Everything on the left is real. Nothing on the right is.

## 2. The tension nobody has named yet — read this before anything else

We have measured, precisely, where extraction works:

- Teams that write conventions down as structured prose → **0.525–0.750**
- Teams that argue conventions out in casual threads → **0.058–0.0**

Now state the ICP that implies, out loud: **our product works on teams that already write
their rules down properly.**

And that is exactly the tension. **A team disciplined enough to maintain good ADRs, RFCs
and contributing guides is the team that least feels the pain of scattered knowledge.**
They already know where their conventions live. Meanwhile the team drowning in tribal
knowledge — rules trapped in threads and in people's heads — is the team where our
extractor measures **0.058**.

**If we sell "we find your team's lost knowledge," we are selling a painkiller to the
people who aren't in pain, and a broken product to the people who are.** That is a
positioning dead end, and no amount of sales effort fixes it.

### The way out: stop selling extraction, start selling enforcement

For a team that has already written its rules down, the unsolved problem is **not finding
them**. It is:

> *"Our AI agents are writing production code right now, and we cannot make them follow
> the rules we already wrote, or prove afterwards that they did."*

That problem is new, urgent, growing fast, and has no incumbent. And it is the one our
architecture was actually built for — verbatim citation, a named human approver, hash
sealing, an inclusion proof any third party can check. **Nobody builds a Merkle-sealed
certification chain to solve search.** We built an audit instrument and have been
describing it as a knowledge tool.

**The repositioning, in one line:**

> Not *"we compile your team's knowledge"* — but *"we make your AI agents provably follow
> the rules you already approved."*

Same product. Same code. Completely different buyer, urgency and budget line. And it turns
our narrow ICP precondition from a weakness into a qualifying question: *"do you have your
conventions written down?"* → **yes** → you are ready to buy today.

## 2b. What this is being built into — the platform frame

*Added 2026-08-05, when the decision was taken to merge eldrion-os and Praxis into one
product. Full architecture and port order: `docs/PLATFORM_PLAN.md`.*

**The product is a company brain that agents obey rather than one people query.** That
sentence is a category claim, not a comparative one — we are not asserting we are better
than Glean at retrieval; we are asserting that steering agents is a different product,
which is why their index quality is not the axis we compete on.

The two halves only work together. **eldrion-os** is the brain — organizational twin,
decision ancestry, knowledge decay, contradiction detection, repository intelligence,
weekly briefs. **Praxis** is the proof — faithfulness, certification by a named human,
sealing, attestation, verification that requires no trust in us. A brain nobody can trust
is a demo; trust with no surface is a library.

Five organs, sequenced so each supplies the next one's raw material: the **review desk**
(approval queue — the loop that does not close today), the **decay watchdog** (what makes
this a subscription rather than a one-time compile), the **decision ledger** (lineage from
a line of code to the human who approved it), the **cited brief** (the surface a buyer
opens, as opposed to the queue a champion opens), and the **contradiction gate** (trust at
scale).

**Two disciplines keep this from becoming a wish list.**

*Port mechanisms, never conclusions.* Engines and surfaces move between the repositories
freely; outputs never do. A seal placed over an unverified claim certifies a fabrication,
and the product is the trustworthiness — that is the one failure with no recovery path.

*Position wide, build narrow.* The pitch describes the platform. The repository ships one
organ at a time, ordered by what a real user needs first. These are not in tension: **the
deck may describe the company we are becoming; `main` describes the one we are.** Section 1
of this document stays the honest ledger of the second.

The merge premise — that eldrion-os reads code better than Praxis does — is treated as
falsifiable rather than assumed. Praxis already extracts code (stdlib `ast` plus
tree-sitter across eight languages) with measured baselines of 1.000/0.778 on ruff and
0.058 on flask. The first port has to beat those numbers on the same corpora or the depth
thesis dies for two weeks' work and the roadmap re-ranks around surface instead.

## 3. Target audience

### Primary — the buyer we should chase

**A 50–500 person engineering organisation that has rolled out AI coding agents to most of
its engineers in the last 12 months, and has written engineering standards.**

- **Economic buyer:** VP Engineering / Head of Platform / Director of Engineering. Owns
  the AI tooling budget and is accountable for what ships.
- **Champion:** Staff engineer or architect who wrote the standards and is watching agents
  ignore them.
- **Trigger events, in priority order:** (1) an agent-authored PR caused an incident;
  (2) an AI-tooling rollout is being reviewed for renewal; (3) a new compliance or audit
  requirement mentions AI-generated code; (4) onboarding load — agents give new hires
  wrong answers about the codebase.
- **Why they buy:** they have already spent money on agents. They cannot show the agents
  are governed. We make that provable.

### Secondary — the highest-value segment, harder to reach, and the one that lasts

**Regulated engineering organisations** — fintech, healthtech, defence-adjacent,
public-sector suppliers.

For them "prove this code followed an approved standard, cite the source, name the human
who approved it, show the artifact was not tampered with" is not a nicety — it is a
**control they must evidence to an auditor.** This is where the sealing, attestation and
certification chain stop being engineering elegance and start being the reason for the
purchase order. Longest sales cycle, highest price, strongest moat.

**Why this segment is durable and the primary one may not be.** Demand for governance is
roughly *P(violation) × cost(violation)*. The primary ICP buys because agents visibly get
things wrong — so as models improve and P falls, that motive weakens with it. A regulated
buyer's obligation does not move with model quality: the control must be evidenced whether
or not the agent was going to comply anyway. **Proof is mandated independently of risk.**

The consequence is a property worth stating plainly, because most companies in this market
do not have it: **we are anti-fragile to model improvement.** A perfect agent still cannot
prove to an auditor that it was perfect — attestation is orthogonal to capability. The
usual failure mode for an AI startup is that the next model release eats the product; the
next model release makes ours easier to sell, because it raises deployment volume without
touching the evidence requirement.

*This does not change who we chase first.* The primary ICP is the reachable beachhead and
Phase 0 still targets it — a regulated buyer will not take a call from a company with zero
users. The distinction is temporal, not a re-ranking: **primary is who buys first,
secondary is who is still buying in five years.**

**The guardrail on that, because this is exactly how horizontal products die.** The known
failure mode for a developer tool is early users pulling it into a vertical until it becomes
"the AI coding tool for *X*", at which point the addressable market is whatever *X* is. Our
regulated framing is a statement about which segment's *demand* survives model improvement.
It is **not** permission to build compliance features for fintech. The product stays
horizontal — any team with written standards and agents — and the regulated buyer is served
by the same certification chain everyone else gets, not by a vertical edition. If a
prospective customer's requirements only make sense for their industry, that is a
consulting engagement wearing a product's clothes, and we say no.

### Explicitly NOT our audience — say no to these

- **Solo developers and small teams.** Our value is multiplayer: a rule *your teammate*
  approved steering *your* agent. With one engineer there is no second party, so there is
  no product.
- **Teams with no written standards.** Measured 0.058. We should disqualify them in the
  first call rather than discover it during onboarding — this is what `praxis precheck`
  exists for, and it is a sales asset, not just a safety net.
- **Anyone wanting a chatbot over their docs.** Crowded, commoditised, and not what we
  built.

## 4. Use cases — concrete, in the order a customer meets them

1. **Governed agent execution (the wedge).** An engineer's agent is about to write a
   database migration. It fetches the team's certified migration convention over MCP,
   applies it, and cites the exact approved line. *Value: the agent stops guessing.*
2. **Provable compliance after the fact.** A PR is questioned in review or audit. Every
   agent-applied rule has a permalink to its source and the name of the human who approved
   it, sealed so tampering is detectable. *Value: the audit answer already exists.*
3. **Onboarding without a human bottleneck.** A new hire's agent is governed on day one by
   the same certified rules as everyone else's. *Value: senior time back.*
4. **Convention drift detection.** Work contradicting an accepted architectural decision is
   flagged as a violation. *Value: standards stop rotting silently.*
5. **Token cost reduction.** The compiled brain replaces whole-repo scanning for context.
   *Value: measurable spend reduction — and the one benefit a CFO understands immediately.*

**Lead with 1 and 5 in a first meeting. Sell 2 to the regulated segment. 3 and 4 are
expansion.**

## 5. Business model and the arithmetic

**Structure:** per-seat B2B SaaS. Free for individual developers (distribution, no
revenue). Team tier per seat per month. Enterprise tier for self-hosting, SSO and audit
export. Compilation runs client-side; **hosted serving is the margin** — our cloud runs no
inference, so gross margin should be high (hosting and bandwidth only).

**The revenue arithmetic — inputs are ASSUMPTIONS and are marked:**

| Input | Assumed | Confidence |
|---|---|---|
| Price per seat / month | **$25** | **Untested.** No customer has ever been quoted a price |
| Seats per customer (of 50–500 engineers, ~40% adoption) | **80** | **Untested** |
| Annual contract value | **$24,000** | Derived |
| Customers needed for $1M ARR | **~42** | Derived |
| Customers needed for a $250k ARR seed story | **~10** | Derived |

**The honest read of that table:** ten paying customers is a credible seed-stage business
and a plausible 18-month target. Forty-two is a Series A. Neither is unreachable — **but
every input above needs a real customer conversation to become a number rather than a
guess, and we have had zero.**

**Market sizing — what we are not going to fake.** A defensible TAM needs three figures we
do not have: how many organisations sit in the 50–500-engineer band in our reachable
market; what share of them have both rolled out AI agents *and* written standards; and
what they will actually pay. **Do not put a TAM slide in front of an investor until at
least the third is answered by a customer, not a spreadsheet.** Being able to say *"we
don't know yet, here is how we will find out"* is more credible than a fabricated
₹X,000 crore number, and far more credible than being caught.

## 6. Go-to-market — the sequence that matters

**The core constraint: we cannot sell to a 50–500 person org without a reference, and we
cannot get a reference without a first user.** Everything below is designed around
breaking that loop.

### Phase 0 — first user (now → 30 days). Nothing else matters until this is done.

- **Close the Kenesis loop.** The product was sent 2026-07-28 and installation was never
  confirmed. That is a live thread and the cheapest possible first user. One message.
- **Land 2 more design partners**, free, in exchange for a reference and a case study.
  Best sources: Chennai engineering orgs, SRM's network via Athithya, and open-source
  projects that already keep good ADRs — the last group is *pre-qualified by our own
  precheck* and costs nothing to approach.
- **Instrument everything:** time-to-first-certified-skill, skill reads per week, and a
  before/after token measurement on one real task. These three numbers are the entire
  Phase 1 pitch.

**Exit criterion: 1 confirmed active user, with a number attached.**

### Phase 1 — proof (30 → 120 days)

- Convert one design partner into a **paid pilot**, however small. **The first invoice is
  worth more than its value** — it converts every "would you pay?" conversation from
  hypothesis to evidence.
- Publish the case study: their measured token reduction, their governed agents.
- Use iTNT PATHFINDER's mentor network for warm introductions — this is the part of
  incubation worth more than the money.

**Exit criterion: 1 paying customer and a repeatable 30-minute demo.**

### Phase 2 — repeatability (120 → 365 days)

- 5–10 paying customers, all from one segment. Resist widening.
- Hire the first GTM person, or Athithya goes full-time post-graduation.
- Then, and only then, raise on measured traction rather than on architecture.

## 7. iTNT — do we have hope? Honestly, yes.

**Against PATHFINDER's published bar** — *"TRL 3 and above, idea validated tech startups"*,
*"working prototype / MVP / scalable product"*, *"deep-tech and emerging-tech ventures
ready to scale"*:

| Criterion | Us | Verdict |
|---|---|---|
| TRL 3+ | Deployed, tested, serving live over MCP | **Clear pass** |
| Working prototype / MVP | Well past MVP | **Clear pass** |
| Deep / emerging tech | AI/ML compiler with a novel verifiable-provenance mechanism | **Pass** |
| Ready to scale | Zero confirmed users | **The gap** |

**What genuinely helps us**, and most applicants will not have it: a *deployed* product
rather than a deck; two peer-reviewed papers between the founders including an IEEE one; a
documented research programme where **three of four pre-registered probes failed and we
published the failures** — for a technical panel that reads as method, not weakness; a
Chennai base with an SRM link; and a patent disclosure drafted to Section 3(k).

**What works against us:** zero users, a part-time GTM co-founder, not yet incorporated,
and no revenue.

**The realistic read:** incubators select on *founder credibility × technical
substance × market plausibility*. We are strong on the first two and weak on the third,
and **an incubator exists precisely to fix the third** — so zero users is not the
disqualifier it would be for an investor. I would not call it a certainty, but it is a
genuinely competitive application, and the single act that would most improve it is
**one confirmed user before the panel meets us.**

**Where we should be honest rather than optimistic:** the TNDTSP *deep-tech* designation
is a different and higher bar, and we do not currently clear it — the notified attribute
requires *"high capital and infrastructure requirements"*, which is false for a two-person
software project (`docs/itnt/dpiit_application.md` Part B). PATHFINDER is winnable now.
The deep-tech money is not, until the research programme produces held-out results.

## 8. The risks, stated plainly

1. **We may be a feature, not a company.** Cursor, GitHub or Anthropic could ship "cite
   your team's rules" as a checkbox. *Our defence is the part that is tedious to copy:
   certification as a governance artifact, sealing, attestation, and the accumulated
   corpus of approved skills — not extraction, which commoditises.*
   **Observed instance (2026-08-05):** Plane (plane.so) sells project *and* knowledge
   management "for teams and agents", ships an air-gapped edition, and states that
   "Plane AI reads across every project, cycle, doc, and thread in your workspace" —
   to Sony, Accenture, Dolby, Amazon and aramco. They hold the corpus and the
   distribution we would need, and they are one product decision away from this space.
   *What they do not have, anywhere on the product: provenance, citation, evidence
   trails, approval workflow, or any way to show an agent followed a rule.* Two
   consequences. First, this is the sharpest form of the risk — they start closer to
   the customer than we do. Second, it is the clearest external evidence that the
   problem is real: ungoverned agents reading everything are already in production at
   that tier of enterprise. It is **not** evidence that anyone will pay to govern them;
   that is risk 3, and it stays open.
2. **The ICP may be too narrow to be a business.** If the set of teams with both written
   standards *and* agent rollouts is small, this is a consultancy, not a product.
   **Phase 0 answers this** — it is the real reason to get users fast.
3. **Nobody may pay for governance until forced.** Compliance-driven demand is real but
   slow. Mitigation: lead with token-cost reduction, which needs no mandate.
4. **Extraction does not generalise yet** — measured, documented, and the reason the
   ranker matters.
5. **Founder bandwidth.** One full-time engineer who is also the only salesperson, and a
   part-time co-founder. This is the constraint that quietly caps everything above.

## 9. What to do this week

1. **Message Kenesis.** One message. Highest-value action available.
2. **Submit the iTNT EOI** — it is ready and does not need incorporation.
3. **Pick 5 open-source projects with good ADRs**, run `praxis precheck` on each, and
   approach the two that score highest. They are pre-qualified, free to reach, and produce
   public case studies.
4. **Decide the repositioning in §2** — knowledge tool vs governance instrument. Every
   piece of copy we own depends on it.

**The one-sentence summary:** the engineering is genuinely ahead of most seed-stage
companies and the commercial side is at zero, so **every hour spent on product right now
is worth less than an hour spent getting one person to use it.**
