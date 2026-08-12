# Eldrion / Praxis — Positioning

*One brain per team. Your company, compiled.*

> **Naming:** the company is **Eldrion**. **Praxis** is the working name of the
> product (the compiler and CLI ship as `praxis` today; the name may change).
> `eldrion-os` is Eldrion's first system — internal, no outside users — cited as
> evidence of execution, never as traction.
>
> **[2026-07-30, ADR-0019] Two parallel tracks, two audiences — do not blend them.**
> This document is the YC track: developer productivity, multiplayer governance, a US
> investor audience. As of ADR-0019 the founder is running an India incorporation +
> DPIIT deep-tech application + provisional patent track in parallel and now primary
> ("YC is going to take a month, India filings start now"). That track has its own
> voice (Section 3(k) technical-effect framing, DPIIT criteria) and its own honesty
> gate (no deep-tech *status* claimed until DPIIT grants it). Keep the two pitches
> separate documents — a YC partner and a DPIIT examiner are reading for different
> things, and mixing the framing weakens both.

## One line

**Eldrion is a company brain — one your agents obey, not one your people query.**

It compiles a team's fragmented knowledge — code, threads, docs — into evidence-cited
claims, then into **certified skills that agents execute**. Every skill is a governance
artifact a named human approved, and every step in it links to the exact source line it
came from.

**The category has entrants. Every one of them builds a brain a human asks a question of.**
Glean, Notion AI, Dust, and the fifty a year behind them are retrieval products: you type,
it answers, you decide whether to believe it. Nobody builds the brain that **steers every
agent in the company** — where the output is not an answer a human weighs, but a rule an
agent is bound by, carrying the name of the person who approved it.

That is the whole product. It is also the only version an auditor can check and an engineer
cannot quietly ignore.

Retrieval exists in the product — `ask`, `search` and `graph` ship on the MCP server today.
**We never lead with it.** Lead with retrieval and we get benchmarked against Glean on index
quality and integration count, which is a fight we lose. Lead with governance and retrieval
is a feature we happen to have. Identical code, opposite competitive position, decided
entirely by which clause comes first in the sentence.

## Why we can claim this category

Two halves that only work together, which is why nobody else is positioned to build it:

**The brain** — eldrion-os: organizational twin, decision ancestry, knowledge decay,
contradiction detection, weekly briefs, repository intelligence. Breadth, and the surfaces
people actually open.

**The proof** — Praxis: the faithfulness invariant, certification by a named human, Merkle
sealing, attestation, and consumer-side verification that needs no trust in us.

A brain nobody can trust is a demo. Trust with no surface is a library. **The combination is
the product**, and the architecture rule that keeps it honest is that mechanisms port
between them while conclusions never do — every claim re-enters through the kernel and is
re-derived before it can be sealed. See `docs/PLATFORM_PLAN.md`.

**And the origin is the strongest answer to "why you?"** We did not theorise about
ungoverned knowledge systems. We built one, and then found we could not prove a single
thing it told us — so we built the layer that can. Nobody can copy that, because it is
biography rather than strategy.

## The problem

Teams already have the knowledge. It is trapped — in PR threads, Slack, design
docs, the heads of people who left. New engineers and, increasingly, **agents**
act on a guess of what the team's conventions are. When the guess is wrong, the
cost lands downstream: the wrong migration, the reverted PR, the 3am page.

The AI-agent wave makes this acute. An agent that writes code for your team needs
your team's rules — not the internet's average of them. Today it either doesn't
have them, or it "remembers" them probabilistically with no way to prove where a
rule came from or who stands behind it.

## Who this is for (ADR-0025)

A **50–500 person engineering org**, sold to tech leads and architects — the people
accountable for conventions they cannot enforce across a team's agents.

With one precondition we state up front rather than discover during onboarding: **the team's
governance knowledge has to be written as structured normative prose** — ADR / RFC /
CONTRIBUTING / handbook *shape*: a rule, a reason, a decision. Well-run issue threads qualify;
a large but purely descriptive `docs/` tree does not.

This is a measured boundary, not a preference. On `astral-sh/ruff`, whose maintainers argue
conventions out in issue comments, extraction precision is **0.750**. On `pallets/flask` and
`expressjs/express` — the same connector, the same source type, casual discussion instead of
normative prose — it is **0.058** and **0.0**. Widening that boundary is our stated research
programme (span-selection ranking).

**The boundary has two dimensions, not one, and we got this wrong before we measured it**
(ADR-0025, amended 2026-08-01). We first wrote that the precondition depended only on how a
team writes, and that the medium was immaterial. It is both. The same rule-and-reason register
surfaces differently by medium: a thread comment says "we should X because Y" in one breath,
while a document splits the rule under `## Decision` from the reason under `## Context` —
which is what makes it a good document. Our own ADR corpus, the most on-target prose we have,
scores *lowest* of every corpus we have measured on the shape detector built for threads. So
the ICP is a **(register, medium) pair**, and any answer that names only one of them is
incomplete.

Two consequences we would rather say than have found for us. **Our onboarding pre-check is
scoped to the medium it was validated on** — forge threads. On any other source it reports
that it did not run and why, because we measured it giving a false warning on an ADR-shaped
corpus, and a false alarm on the best possible input is worse than none: it teaches a partner
the warning means nothing. And **every precision figure on this page comes from forge
threads** — with one exception, added the day it was measured. **The document half of this
ICP now rests on a number: 0.525** on `kubernetes/community`, a public repository of
contributor guides and development conventions we had never tuned against (43 real
conventions among 120 kept claims, same extractor, same rubric as the thread corpora). That
is ~9x flask and about seven-tenths of ruff. It replaces what used to be one qualitative success —
the founder-as-first-client run on a real ADR repository — with a measurement.

## What we actually built (verified 2026-07-26, not aspirational)

**Shipped and running today:** a deployed serving gateway on Cloud Run (`/health`
200), per-user GitHub Device Flow auth with cross-tenant access returning 403
(ADR-0007, security-reviewed), a client shipped through `praxis-cli` 0.1.15 that
wires five agent surfaces (Claude Code, Claude Desktop, Cursor, Codex, Antigravity)
in one `praxis connect`, five connectors (GitHub/GitLab/Bitbucket threads, Slack
export, local docs), 25 ADRs, and **597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02)**.
A real agent session queried the
**deployed** endpoint over MCP today and got live governance state back from a
sealed brain — 1,006 claims, score 100, grade A, 0 violations.

Against real public data — 40 `astral-sh/ruff` GitHub threads, 992 turns (issue +
comments) — the pipeline runs end to end:

1. **Extract** → 342 evidence-cited claims across 38 topics. Every claim's
   assertion is a *verbatim substring* of its source turn, with a permalink to the
   exact comment (ADR-0001, the CI gate — fail-closed, model-independent).
2. **Judge** → a precision pass lifts the raw claims (~0.13 keep-rate) to a clean
   skill: **precision 1.000, recall 0.778** on a 24-span hand-labeled holdout.
3. **Distill** → one `SKILL.md` per topic cluster, every step a verbatim cited
   claim — *no LLM authoring* (ADR-0002). The distiller composes and cites; it
   never writes normative prose, so skills inherit faithfulness by construction.
4. **Certify** → `praxis skills approve` refuses any step marked `[uncited]`. A
   human promotes a draft to certified.
5. **Seal + serve** → `praxis build` folds certified skills into a hash-sealed
   brain (ADR-0003: served ⇔ certified ⇔ hashed); `praxis mcp` serves it over live
   MCP. An agent fetched the skill over real JSON-RPC and applied ruff's formatter
   conventions citing **clickable ruff permalinks**.

That is the whole loop, green on messy public data. Faithfulness suite **38/38**
with the real-ruff invariant running (not skipped), 2026-07-26.

**Self-audited in public.** A 69-agent adversarial audit of the demo path produced
46 independently reproduced findings — **all 46 are now closed**, each re-verified
against live source (`docs/DEMO_READINESS_AUDIT.md`). We ran the audit against
ourselves and published the defect list rather than discovering it in front of a
customer.

## Multiplayer — the frame that separates us from every AI memory product

**Every AI coding tool today is single-player.** Cursor's context is *my* context.
Copilot's suggestions come from *my* file. Agent memory — Mem0, Zep, Graphiti —
stores what *the agent* saw in *its* session. All of it is one person's assistant,
remembering one person's work. That's why none of them change how a *team* behaves:
a tool that only ever learns from you can only ever repeat you.

The thing nobody ships is the multiplayer act: **a rule your teammate approved,
steering your agent.**

That is exactly what certification is. Approval is the multiplayer handshake — the
moment a sentence stops being one engineer's opinion in a PR thread and becomes
something every agent on the team obeys, with that engineer's name attached. And it
is shipped, not roadmap: the owner certifies a skill and pushes the sealed brain,
`praxis members add` grants teammates read access, and their agents pull and execute
it. Writes stay owner-only, which is the correct asymmetry for governance — one
accountable approver, many consumers.

Three things fall out of being multiplayer that single-player memory can never get:

1. **Knowledge stops being per-person.** When the engineer who knew why the
   migration must run before the deploy leaves, the rule stays — certified, cited,
   still steering everyone's agent. Single-player memory leaves with the laptop.
2. **The network effect is inside the company.** Every certification by any
   teammate improves every other teammate's agent immediately. A ten-person team
   compounds ten times faster than a solo user, and the corpus gets more valuable
   the more of the team writes into it — which is why this is a company and not a
   feature. Retention isn't a subscription, it's the fact that leaving means your
   agents forget what your team decided.
3. **Onboarding inverts.** A new hire's agent starts on day one already governed by
   the team's certified rules, citing the threads that produced them. The most
   expensive week in engineering — figuring out how *this* team does things — gets
   handed to the agent, with sources. This isn't aspirational: `get_context(task)` /
   `praxis onboard <area>` ranks every compiled claim against the task and hands back
   the top slice — rules, decisions, citations, available skills — not the whole
   brain and not a cold repo scan. Same mechanism, incidentally, is why an agent
   built on this uses fewer tokens per session than one re-reading the repo each time.

Git made *code* multiplayer: shared state, attributed changes, a history you can
audit. Nothing has done that for the rules the code is written under — and now
agents, not just people, need to follow them.

**A different axis from live co-presence.** "Multiplayer" also describes agents
you watch and steer together in real time, in one running session. That's not
this — our sessions today are per-user conversation logs, not shared live state.
Ours is *governed* multiplayer: async, write-once by an approver, read by every
teammate's agent from then on — closer to git than to a shared cursor. The two
aren't competing claims; a certified-skill session is a natural place to add
watch/redirect later, but that's future work, not what's built.

## The moat

**Extraction quality commoditizes. Certification + accountability does not.**

Every model release makes raw extraction cheaper and better. If our edge were
"we extract knowledge well," the next Claude/Gemini erases it. So that is
deliberately *not* the edge.

The edge is the **certified-skill corpus**: an accumulating body of skills a named
human approved, each cryptographically bound to the source evidence, each
executable by any MCP-speaking agent. That corpus is:

- **Deterministic and provable** — a claim's assertion is a substring of its
  evidence or it does not ship. Not "the model thinks this is right."
- **Accountable** — a person certified it; there is an audit trail from executed
  action → certified skill → source line → the human who approved it.
- **Compounding** — every certification adds to a per-company asset that a
  competitor cannot buy or scrape. It is *your* company's compiled rules.

Better models make our *inputs* cheaper and our skills *more* trustworthy. We ride
the extraction curve instead of betting against it.

## Margins — the honest version

Do **not** anchor the pitch on token savings; that number moves with model prices
and invites a race to zero. The margin is structural: compilation (extract/judge/
distill) runs **local / client-side and is deterministic by default** — zero LLM
calls on partner data, so nothing leaves the customer's machine during compile,
which is the enterprise trust story (data residency).
Serving runs on our hosted cloud — **hosted only, no self-hosted deployment.** That
hosting + serving layer is the actual margin driver, and we don't sell a version
that removes it. The privacy story never depended on self-hosting anyway: it comes
from compilation being client-side and deterministic (the raw repo never reaches
us) and from our cloud running zero inference. Self-hosting would have traded away
100% of the revenue layer to solve a problem the architecture already solves. Certification is a thin human-in-the-loop step, not a
per-token cost. The asset (certified corpus) is built once and served
indefinitely. Expected structural gross margin **80–90%**, driven by hosting +
serving, not inference arbitrage.

## Prepared answers

**"Won't the next model just extract all this natively?"**
Yes — and that helps us. Native extraction commoditizes *step 1* of our pipeline
(cheaper, better claims). It does nothing for steps 4–5: certification,
accountability, the sealed corpus, the audit trail. A model that extracts
perfectly still can't tell an agent *which* extracted rule your team stands
behind, or prove who approved it. We are the governance layer *on top of*
whatever the best extractor of the day is.

**"There must be hundreds of startups saying 'we're building the company brain.'
Why are you different?"**
There are — and that's the tell about the category, not about us. A "company
brain" demo is a weekend of work: RAG over your docs, a chat box, done. That's why
hundreds exist, and why they're interchangeable — they all compete on retrieval
quality, which is a race the next model release resets to zero.

We don't compete there. The one-minute test that separates us from every one of
them: ask the brain a question, then ask **"where did that rule come from, and who
approved it?"** Every RAG brain's honest answer is *"the model retrieved something
similar."* Ours is a **permalink to the exact source line and the name of the human
who certified it** — and if either is missing, the claim never shipped, because
that's a fail-closed build gate, not a feature. Three structural differences fall
out of that one choice:

1. **They retrieve; we certify.** Their output is a suggestion with confidence.
   Ours is a governance artifact with an approver. Only one of those goes in front
   of an auditor, a compliance team, or a post-incident review.
2. **Their quality claim expires; ours doesn't.** Every retrieval-quality brain
   re-benchmarks against each new model. Our core guarantee is a substring check —
   model-independent by construction. A better model makes our inputs cheaper and
   changes our guarantee not at all.
3. **Their moat is engineering; ours is accumulation.** Retrieval pipelines get
   copied in a quarter. A corpus of rules that named humans at *your* company
   certified cannot be scraped, bought, or reproduced by a competitor with a better
   model — the scarce input is accountability, not compute.

So when a hundred company brains and Eldrion all sit in front of the same
enterprise buyer, the question that ends the meeting is the one only we can
answer: *prove it.*

**"Why not Graphiti / Zep / Mem0 — isn't this just agent memory?"**
Memory is not governance. Those systems store what an agent saw and retrieve it
probabilistically — uncertified, unattributed, best-effort. Praxis is
deterministic (verbatim-cited or it fails closed), attributed (permalink to the
exact source), and human-approved (a named certifier). Their output is "here's
what I recall." Ours is "here is a rule a human on your team certified, and here
is the line it came from." A regulated buyer can put ours in front of an auditor;
they cannot do that with a probabilistic memory.

**"Spotify shipped Xirp. Aren't you dead?"**
*(Assessed 2026-08-12 from public material only — the landing page, the Backstage
docs listing and the Portal launch post. We have not run it: it is macOS-only and
this is a Windows shop, and it entered public beta on 10 August 2026, two days
before this was written. Treat every "they don't" below as **not claimed in public
material**, never as verified absent.)*

Xirp is a **session manager**, not a knowledge compiler. It runs Claude Code,
Codex and Gemini CLI as concurrent agent sessions, each in its own git worktree,
under one surface. Its context comes from **Portal's catalog** — services,
ownership, dependencies, wiki pages: structured data a human already curated. We
compile claims out of *unstructured* prose, which is where team knowledge actually
sits, and which is exactly what a half-filled catalog does not hold. Different
input, different output.

We share the problem statement — agents making fast, confident decisions that are
operationally wrong because they do not know what they are working inside — and
that is worth saying plainly: it is independent confirmation of the wedge from a
company with far more usage data than we have.

**The honest strategic read is that they are more likely a channel than a
competitor.** Spotify has run this play: open-source Backstage, become the standard
developer portal, sell Portal on top. If Xirp becomes the standard agent harness,
whoever owns the harness owns the *context slot* inside it — and we already serve
over MCP into harnesses. Owning the certified-claim layer that feeds a surface
Spotify is busy standardising beats competing with Spotify on distribution, which
we would lose. That is a positioning question, not a defensive one.

**What would change our mind:** if Xirp's generated documentation ships with
verbatim source links, a human approval step, and a revocation path, the gap
narrows to certification alone and we should say so out loud rather than discover
it in a sales call. Nothing in the public material claims any of the three. Citations
are not hard to add; the accountability chain — named certifier, hash-chained
approval, revocation as a recorded act — is the part that is hard to copy, which is
the same reason `CLAUDE.md` invariant 2 puts the moat there and not in extraction
quality. This competitor is a reason to hold that line, not to drift off it.

**"Isn't this a feature, not a company?"**
The feature is one certified skill. The company is the compounding corpus + the
certification workflow + the accountability trail across a team, plus the connectors
that feed it (code, threads, chat) and the hosted certification queue. Single
skills are the wedge; the governed corpus is the retention.

**"Will you offer a self-hosted deployment for enterprises?"**
No — and not because of margin. Self-hosting breaks the *product*.

**It collapses the trust triangle.** The seal's whole value is that verification
happens somewhere the audited party doesn't control. Served ⇔ certified ⇔ hashed is
a guarantee precisely because we enforce it; hand the gateway to the customer and it
degrades into a self-attestation — the team being audited now operates the auditor.
A compliance officer can't hold up evidence their own engineers could have
regenerated. The thing enterprises want from us is the part self-hosting removes.

**It fragments multiplayer.** One brain per team, every certification upgrading
everyone's agent, requires a single serving point. Self-hosted instances silo per
team, drift across versions, and turn membership and revocation into the customer's
ops problem — the network effect inside the company is exactly what gets cut.

**It blinds the metric the product runs on.** Certified-skill executions per week is
our retention signal and the moat's numerator; telemetry is local-only by design
(ADR-0008). Self-hosted, we cannot tell whether a customer's corpus is load-bearing
or dead weight — and neither can they.

**And it kills velocity.** Every gateway fix would have to be shipped, adopted and
version-skewed across N customer deployments. We've already been bitten once by a
stale client resolving old code on a single machine; that failure mode multiplied
across enterprises is a two-person team's whole calendar.

The honest trade: some regulated buyers will demand self-hosting and we will lose
them for now. We think that's the right loss, because the architecture already
answers what they actually need — **the raw repo never leaves their machine and our
cloud runs no inference.** What crosses the boundary is a sealed artifact of spans
they chose to certify. A buyer who still refuses isn't a customer we're built for
yet, and that's a segment decision rather than an oversight.

**"Who's accountable when a certification is wrong? What stops someone certifying a
bad rule to unblock their own PR — or leaving the company afterwards?"**
The question a technical partner should ask, and the answer is mechanical rather
than cultural.

**You cannot certify anonymously.** Approval refuses to run without a local
identity and stamps `approved_by` (name, email, linked GitHub handle),
`approved_at`, and `device_id` into the skill's frontmatter (ADR-0009). Those
fields sit inside the ADR-0003 hash seal, so they can't be edited after the fact
without the artifact failing closed. Every executed rule traces to a person and a
timestamp.

**You cannot certify a fabrication.** This is the part people miss: approval
refuses any step marked `[uncited]`, and every step is a verbatim quote with a
permalink. So a certifier's discretion is only over *which real rules the team
stands behind* — never over what the source says. The worst a bad-faith certifier
can do is promote a genuine quote that's wrong *for us*; they cannot invent a rule.
That bounds the damage to something a reviewer can catch by clicking one link.

**Wrong rules get caught mechanically, not by vigilance.** Drift detection marks a
certified skill stale when a later claim contradicts it — polarity flip ("must" →
"must not") or value swap (line-length 88 → 100). That's v0: it catches the sign
flipping on a rule the brain already knows about, not "the code moved on and no
one re-certified" — the broader code-AST drift check is scoped for Sprint 55+.
Revocation is a rebuild: because served ⇔ certified ⇔ hashed, dropping a skill and
rebuilding stops it being served everywhere at once. A second, earlier net catches
the other failure mode: any claim under a 0.6 confidence threshold queues for human
review before it's ever eligible for certification — shaky extraction gets flagged
going in, not discovered after it's shipped as a rule.

**And leaving is the case this is built for.** The approver's name persisting in
the artifact after they leave isn't a bug in the model — it's the entire point. The
rule outlives the person, and you still know who stood behind it and which thread
it came from. Compare that to the status quo, where the knowledge and the
accountability both walk out together.

What this does *not* claim: certification proves provenance and accountability, not
correctness. See the next answer.

**"Doesn't a citation stop short of proving the rule is correct for THIS new
code?"**
Yes — and we don't claim otherwise. A citation proves *provenance*: a named
human certified this is a rule the team stands behind, and here is the exact
line it came from. It does not prove the rule *applies* to new, modified,
situation-specific code — no static artifact can, since every new task is by
definition not the cited precedent. That's why a certified skill is a
**convention an agent should follow** ("use this commit-message format," "run
ruff before merge"), not code it should paste in. Correctness on the new code
itself still comes from where it always has — tests, review, CI. Praxis
narrows what the agent has to guess at; it doesn't replace the loop that
checks the result.

**"What actually protects the sealed artifacts sitting in your cloud?"**
Per-user auth, not a shared secret. `praxis login` runs GitHub Device Flow, the
gateway verifies the identity, mints a signed session token, and every
push/pull/serve request is authorized against that identity — a workspace is
owned by the GitHub account that provisioned it, and cross-tenant access
returns 403 (IDOR-tested, not assumed). This shipped 2026-07-24 (ADR-0007),
went through a mandatory security-reviewer pass that caught and fixed two real
issues before merge (a cross-tenant blob-overwrite bug, a DoS gap), and is
running against the live gateway today. **Team sharing ships too:** `praxis members
add <github-user>` grants a teammate read access — the owner certifies and pushes,
members' agents pull and execute, and only the owner can write. Verified by tests
that a member reads the certified skill but cannot push, that a non-member is
forbidden everywhere, and that only an owner may add members.

**"Your own numbers say extraction precision drops to 0.058 on a repo you didn't
tune on. Isn't that fatal?"**
It would be, if extraction were the product. We hand-labeled 44 flask spans and
published the number against ourselves: **0.750 precision on ruff (in-sample),
0.058 on flask, 0.0 on express.** Four reasons that is a cost, not a kill: (1) low
precision costs a certifier *review time* — it never
produces an unfaithful claim, because faithfulness is a substring check, not a
judgment; (2) it is precisely the layer we say commoditizes — the LLM judge tier
already gets 1.000 precision at 0.778 recall on the same holdout; (3) a named human is
the filter of last resort by design; (4) **we know which corpora it holds on, we sell to
those, and a partner outside them is now told by a mechanism rather than by our judgment**
(`praxis precheck`, plus a warning at build) — see "Who this is for." What would be fatal is a
*certification* defect. There isn't one: served ⇔ certified ⇔ hashed, enforced mechanically.

Be precise about what "which corpora" means, because we tightened it after measuring: the
boundary is a **(register, medium) pair**, not register alone, and those three figures all
come from forge threads. The document medium has now been measured once — **0.525 on
`kubernetes/community`**, held out and never tuned against — so we quote that, and only that,
for documents. One document corpus is one data point, not a medium-wide claim.

We also know what *won't* fix it, because we tried. Lexical reject rules move flask
0.045 → 0.058 and stop; the residual false positives use the same markers as real
conventions. A correlation-aware label model — the obvious next rung, already built — is
confidently wrong off-corpus, estimating ~0.92 on flask against a direct 0.058, because
the failure mode is base-rate collapse rather than the conditional-independence violation
it corrects. That negative result is the reason the next rung is a learned span-selection
ranker, and it is the unresolved technical uncertainty our deep-tech filing rests on.

**"The codebase is two weeks old. Isn't that a red flag?"**
Work started May 2026; the current codebase's first commit is 2026-07-22, and we
give both numbers rather than blending them. The gap is a **rewrite**, not idle
time: the first system taught us that extraction commoditizes and certification
doesn't, so we rebuilt around certification instead of patching. What landed in
those two weeks: a full extract→certify→seal→serve loop green on public data, a
deployed gateway with per-user auth that survived a security review, five agent
surfaces wired, 597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02), 25 ADRs, and a published list of our own defects — all
46 found and all 46 closed. The velocity is the signal; the age is the honest label
on it.

**"Founder risk?"**
Two co-founders as of 2026-08-02: Prabhakaran S., technical — B.Tech CSE with an
AI/ML specialization, full-time, and every line of production code to date is his
own; and Athithya S A, CBO, holding equity. **Athithya S A is part-time, alongside other
work** — say that before anyone asks, because "we added a CBO" without it invites
the assumption of two full-time founders. The engineering side is covered and
demonstrated; **the go-to-market gap is now owned rather than closed** — a named
part-time co-founder is not the same as proven distribution, and no customer count
has moved (still zero confirmed users).
Pre-empted by shipped work, not promises — see `application_answers.md`. Eldrion's
first system (eldrion-os) is a live compiled brain with **111,678
claims** (grade A, 0 active violations, verified 2026-07-22), a CLI shipped
through v1.9.x, and 5 connectors. Praxis is the certification thesis extracted
from that system and proven on public data. IP is clean: eldrion-os is the
founder's own work, built on personal accounts and hardware, no employer or
contractor entanglement — founder-confirmed 2026-07-26.

## Why now

- Agents are being handed write-access to real codebases *this year*. They need
  governed, provable team rules, and there is no accountable source for them.
- Every model release lowers the cost of the commoditizing part (extraction) and
  raises the value of the non-commoditizing part (certification), because more
  agents acting means more actions that need an audit trail.
- Enterprises will not let probabilistic memory drive production changes. They
  will require exactly the property we make cheap: *prove where this came from and
  who approved it.*

## Voice of the customer — the turnover "why"

> These are the demo's fourth beat: an engineering leader naming, in their own
> words, the cost of losing tribal knowledge on turnover. They must be **real,
> attributed, and consented** — sourced from the founder's design-partner and
> advisor calls (the parallel non-code track), never fabricated.

Fill each slot with a real quote in this exact shape (name/role/company + the
call it came from), then remove this note:

> "[verbatim quote about knowledge walking out the door on turnover]"
> — [Name], [VP/Director of Engineering], [Company] (design-partner call, [date])

> "[verbatim quote about agents acting on the wrong internal convention]"
> — [Name], [Role], [Company] (advisor call, [date])

> "[verbatim quote about auditability / proving where a rule came from]"
> — [Name], [Role], [Company] (design-partner call, [date])

*Status: 0 of 3 real quotes collected in-repo (2026-07-26). This is a gating item —
see `SHARED_TASK_NOTES.md` → Blocked. If no real quote exists by record time, **cut
demo Beat 4** rather than shipping a placeholder.*

---

## Open, and said out loud

Three things are not done, and the application says so:

1. **Extraction generalizes poorly** — 0.750 (ruff, in-sample) vs 0.058 (flask), 0.0
   (express). Measured and published, not assumed. As of ADR-0025 this is answered by
   scoping rather than solved: we sell to the corpus shape it holds on, say so up front,
   and treat widening it as the research programme. See the prepared answer above.
2. **The corpus-shape pre-check is built, and it works on one medium only.** S-ICP1 shipped
   it: `praxis precheck`, and a warning from `praxis build`, so a partner outside the boundary
   is told rather than silently handed 0.058. It ranks ruff above flask and express on a
   signal pre-registered before it was computed. **Two limits we publish with it.** Three
   labelled corpora are the whole evidence base, so this is a hypothesis about corpus shape,
   not a proven predictor, and we quote no separation figure as an accuracy. And it is
   **validated on forge threads only** — measured against our own ADR corpus it *inverts*, so
   it is scoped to threads and reports "not calibrated" elsewhere rather than guessing. A
   per-medium baseline needs a labelled holdout per medium; that is a labelling effort we have
   not done.
3. **No revenue, no paying users.** Design partner: Kenesis (kenesis.ai) — praxis was sent
   2026-07-28; installation and usage are **not confirmed**, so the honest count of external
   users is zero. Pipeline: five independent developers employed at companies including
   Commvault, in talks — individuals, not company deals, and we say so. Founder-as-first-client
   is real and instrumented; the skill-read counter reports partner usage the day it happens.
