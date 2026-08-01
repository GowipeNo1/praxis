# Eldrion — YC Fall 2026 application (live form answers)

*Form: `https://apply.ycombinator.com/apps/da83aebd-9a56-4460-964f-e111e05a26ae/edit`*
*Prepared 2026-07-26, editorial pass same day. This file is the source of truth for
what goes in the form. Founder: Prabhakaran S. Company: Eldrion.*

**Rule for this file:** every factual claim below is either verified in-repo (see the
provenance table in `application_answers.md`) or is a clearly-labelled estimate. Four
answers in the founder's first draft were changed because they conflicted with the
repo — each is flagged **[CORRECTED]** with the reason. Judgment-call rewrites are
flagged **[REWRITTEN]** and are easy to revert.

**How a partner reads this application (the 90-second skim):** 50-char line → what
are you making → how far along → who are you. The four answers below those headings
carry the whole application; everything else just has to not contradict them. Every
answer is written so its first sentence could stand alone.

---

## Founders

**Who writes code…** — *unchanged, accurate.*

**Are you looking for a cofounder?** — *unchanged, accurate.*

---

## Company

### Describe what your company does in 50 characters or less **[REWRITTEN]**

> Your company's rules, compiled for AI agents

*(44 chars. Was: "AI operating system for organizations" — accurate but generic, and
it puts you in the crowded "AI OS" bucket you spend the rest of the application
climbing out of. The replacement names the buyer's problem in the first four words.
Revert freely if you disagree — this one is taste, not a factual fix.)*

### What is your company going to make? **[REWRITTEN — same facts, sharper open]**

> Eldrion is a company brain: we compile your team's real knowledge — code, PR
> threads, docs, decisions — into something an AI agent can actually work from. AI
> agents are getting write access to production codebases and they're guessing at
> how your system fits together and why; we remove the guess.
>
> What the compiler produces is not a pile of text. It's a sealed artifact with
> four things in it: **a knowledge graph** of the system (what exists, what calls
> what, how the pieces relate); **the decisions and the reasoning behind them**, so
> an agent knows why it was built this way and not another; **evidence-cited
> claims**, each a verbatim quote from its source with a permalink to the exact
> line; and **certified skills** — the rules an agent executes. Together that's
> enough context for an agent to work on the project the way a senior engineer
> who's been there two years would.
>
> Everyone says "company brain," and most of it is search over your docs with a
> chat box on top. Ours differs in one way that decides everything: nothing enters
> the brain unless it can be quoted verbatim from a real source line, and nothing
> is served as a rule unless a named human approved it. If it can't be quoted, it
> doesn't ship — a fail-closed build gate, not a guideline. The brain also enforces
> its own decisions: work contradicting an accepted architectural decision is
> flagged as a violation.
>
> And unlike the rest of the category, the brain is shared. Every other tool here
> is single-player: your agent only knows what you did. Nobody ships a rule your
> teammate approved steering your agent — which is exactly what certification is,
> and it's live. Every certification by anyone on the team upgrades everyone's
> agent, so the brain compounds with team size rather than with usage.
>
> Compilation runs on the customer's machine and is deterministic — zero model
> calls on customer data, the raw repo never reaches us. Only the sealed artifact
> is pushed, and our cloud runs no inference: it verifies a hash and serves it over
> MCP to Claude Code, Cursor, Codex — whatever the team already uses.

*Was: led with "a company-brain compiler with a certification gate" — accurate, but
a category a partner has to decode. Now leads with the problem they already believe
in (agents + write access), then the mechanism. Every fact identical.*

---

## Progress

### How far along are you? — *lightly edited (paste this version)*

> The full loop is built, tested, and deployed — extract → judge → distill →
> certify → seal → push → serve into a real agent.
>
> - **Proven on messy public data:** 40 `astral-sh/ruff` threads / 992 turns → 342
>   evidence-cited claims across 38 topics, every claim verbatim from its source
>   with a permalink. Enforced as a fail-closed CI gate, not a guideline.
> - **A certified skill served over live MCP** — an agent fetched it over real
>   JSON-RPC and applied ruff's formatter conventions citing clickable ruff
>   permalinks.
> - **Cryptographically sealed serving:** served ⇔ certified ⇔ hashed. A skill
>   dropped in post-build or edited in place fails closed and is never served.
> - **Hosted gateway deployed and live** on Cloud Run. Compile stays client-side;
>   only the sealed artifact is pushed; the gateway runs zero inference.
> - **Per-user auth shipped:** GitHub Device Flow, signed session tokens, every
>   push/pull/serve authorized against that identity, cross-tenant access returns
>   403 (IDOR-tested). A mandatory security review caught and fixed two real issues
>   before merge.
> - **Served into a real agent from the deployed endpoint, today:** my Claude
>   Desktop is wired to the cloud gateway over MCP and returns live governance state
>   from a sealed brain — 1,006 claims, score 100 / grade A, 0 violations. Not a
>   localhost test: the deployed URL, a real client, a real bearer identity.
> - **Client shipped at 0.1.15**, installable, with one command wiring five agent
>   surfaces (Claude Code, Claude Desktop, Cursor, Codex, Antigravity).
> - **Team sharing is live** — `praxis members add <github-user>` grants a teammate
>   read access; the owner certifies and pushes, members' agents pull and execute,
>   writes stay owner-only. Tested three ways: a member reads the certified skill
>   but cannot push, a non-member is forbidden everywhere, and only an owner may
>   add members.
> - **Tests:** 597 pass / 5 skip on the compiler, 1,217 pass / 3 skip on the client;
>   faithfulness suite 38/38 with the real-data invariant running, not skipped.
> - **25 architecture decision records** govern the frozen invariants; a commit hook
>   blocks any commit while the faithfulness gate is red.
> - **Task-scoped context, not a repo dump:** `get_context(task)` / `praxis onboard
>   <area>` ranks every compiled claim against a task and returns the top slice —
>   rules, decisions, citations, available skills — so an agent gets exactly what's
>   relevant instead of the whole brain or a cold repo scan. It's the same mechanism
>   behind "a new hire's agent is governed on day one," not a claim without a tool
>   behind it.
> - **A second, independent safety net:** any claim under a 0.6 confidence
>   threshold queues for human review before it's ever eligible for certification —
>   catching shaky extraction going in, not after it's shipped as a rule.
> - **Adversarial self-audit, fully closed:** a 69-agent audit of the demo path
>   produced 46 independently reproduced findings — all 46 now closed, each
>   re-verified against live source. I ran the audit against myself and kept the
>   defect list in the repo rather than discovering it in front of a customer.
>
> **What is not done — three things, tracked in-repo the same way the wins are:**
>
> 1. **Extraction generalization is the weak link, and it's measured, not assumed.**
>    The model-free extractor's precision is 0.750 on the repo it was tuned on and
>    0.058 on a repo it wasn't — hand-labeled, 2 real among 34 kept spans. This is exactly the layer I
>    argue commoditizes, and the layer a better model fixes; it does not touch the
>    certification guarantee, which is a substring check, not a judgment.
> 2. **The workspace currently served from the cloud holds no certified skills** — it
>    is a code-graph brain, so queries against it return structural facts rather than
>    governed rules. That's a rebuild-and-push, not a missing capability, but until
>    it's done I'm not showing a cloud demo.
> 3. **No paying users, no revenue — external usage starts tomorrow.** Our first
>    design partner, Kenesis (kenesis.ai), begins using it 2026-07-27; five
>    independent developers at companies including Commvault are in talks behind
>    them. Founder-as-first-client is real and instrumented: 0.4s to compile, one
>    certified skill I personally approved, and a skill-read counter that fired on
>    a real agent call — the same counter will report the partners' usage
>    honestly.

*Changes from the draft: internal file paths removed, and "this working session's
Claude Desktop" reworded — it read as if written from inside a tool session.*

### How long have each of you been working on this? **[CORRECTED]**

> Three months full-time, since May 2026 — and two weeks on the code you'd actually
> read, because I threw the first version away and rebuilt.
>
> That rewrite is the most useful thing I've done. The first system worked; it
> taught me that extraction quality commoditizes with every model release and
> certification doesn't, so I rebuilt around certification rather than patching a
> design I'd stopped believing in. Two weeks later: a full extract → certify → seal
> → serve loop green on public data, a deployed gateway with per-user auth, five
> agent surfaces wired, team sharing live, and 597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02).

*Was: "Six months, full-time… vision and architecture stable for the last two
months." **Six months is not supportable** — the earliest git history in either repo
is 2026-07-13, and the same application says the product has 597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02) and a
0.1.15 client. A partner who opens the repo sees two weeks. Three months from May is
both true and stronger, because velocity is the actual signal here.*

### What tech stack are you using? **[CORRECTED]**

> **Compiler and runtime (Python 3.14), deliberately dependency-light:** typer,
> rich, pydantic and PyYAML for the CLI; PyJWT and cryptography for auth;
> tree-sitter for code parsing; SQLite with FTS5 for retrieval; NetworkX-style graph
> structures held in the sealed artifact itself. The serving gateway is **stdlib
> `http.server`, not a web framework** — shipping zero HTTP dependencies was a
> recorded decision (smaller CVE surface, nothing to keep patched). Packaged with
> Docker, deployed on Google Cloud Run. The earlier system (eldrion-os) also carries
> a TypeScript/React surface and an Electron desktop shell.
>
> **Models:** compilation is **deterministic — zero model calls on customer data.**
> That is the privacy guarantee, not a preference: the raw repository never reaches
> us, and our cloud runs no inference; it verifies a hash and serves a sealed
> artifact. An optional judge tier (Gemini) is used only for evaluation on public
> data. The architecture is model-agnostic in the strongest sense — the faithfulness
> guarantee is a substring check, so it holds whether or not a model is in the loop
> at all, and doesn't need re-benchmarking when models change.
>
> **AI coding tools I build with:** Claude Code, ChatGPT, Antigravity.

*Was: "FastAPI, Turso (libSQL) … OpenAI GPT-5.5 and Anthropic Claude … no code leaves
the machine." Three problems: (1) **FastAPI is not used** — choosing stdlib over it
is a documented decision, and the honest version is the better answer; (2) there is
**no OpenAI or Turso integration** anywhere in either repo; (3) **"no code leaves the
machine" is an overclaim** — the raw repo never leaves, but the sealed brain contains
verbatim source spans and is pushed to the cloud on `push`. The corrected wording
says exactly what crosses the boundary, which is the version that survives a
security review.*

### How many active users? **[CORRECTED + UPDATED 2026-07-26]**

> 1 active user today (me), 0 paying customers, no revenue — and the first external
> usage starts tomorrow.
>
> I use the system daily as the environment for building the company itself — the
> ADRs, decisions and sprints of this codebase run through it, and my Claude
> Desktop is connected to the deployed cloud endpoint over MCP. Our first design
> partner, Kenesis (kenesis.ai), is onboarded to begin using it tomorrow
> [2026-07-27]. Behind them, five independent developers — employed at companies
> including Commvault — are in active talks to run it on their own work. I'm
> counting users only when their agents actually read certified skills, because
> that's the metric the product lives on, and I'd rather report it late than
> inflate it.

### Revenue — No. *unchanged*

### Previous batch / incubators — *unchanged*

---

## Idea

### Why did you pick this idea? Domain expertise? **[CORRECTED — six-month claim]**

> I didn't pick it. It fell out of a different project.
>
> I was building an attendance system for universities — real institutional
> software, real constraints. And my AI agents kept forgetting things: a security
> constraint I'd set, an architectural decision made two sprints earlier. I was
> re-explaining the same rules every session and the agent would still violate
> them. Claude Code and Cursor are fast at generating code, but they have no
> account of what's *forbidden*, so the burden of remembering what the team already
> decided lands back on a human in review.
>
> So I built myself a tool: a compiler that reads a codebase and turns its
> knowledge into something an agent can actually load. That tool became Eldrion OS.
> The attendance system was the customer; the compiler turned out to be the
> product, and it took me a while to notice.
>
> **What I was originally chasing was accuracy and token cost** — make the agent
> get it right, stop paying to re-explain the same context every session. That
> motivation was half wrong, and working out why is the most valuable thing that
> happened to me. Accuracy and cost are *symptoms*; token savings also evaporate
> the moment models get cheaper, which they do every quarter. The durable problem
> underneath is that nobody can say which rule the team actually stands behind, or
> prove where it came from.
>
> My background is B.Tech in Computer Science with a specialization in AI/ML, but
> the expertise that matters here is that I built the wrong version of this first.
> That first system works — it's live with 111,678 claims in it — and building it
> taught me that extraction quality commoditizes with every model release, and
> **certification doesn't**. Who stands behind a rule, and where exactly it came
> from — no model produces that. So I rebuilt around certification, and I build the
> system with the system: this codebase's own ADRs, failures and constraints run
> through the brain, which enforces them on new work.
>
> How I know it's needed, beyond my own pain: I run it against public repos I
> don't control, and I audited my own demo path adversarially — 46 reproducible
> defects found, all 46 fixed, list published in the repo. You don't do that to a
> toy. You do it to something people are about to depend on.

### Competitors **[CORRECTED — removed unverified funding figures]**

> AI coding assistants (Cursor, Claude Code, Copilot) are not competitors — they
> connect to us over MCP. We're the governance and memory layer that makes them safe
> to use at scale. A developer in Cursor with our MCP server gets every task
> pre-loaded with the org's certified rules, cited to source. We sit behind the
> tools, not against them.
>
> Two real competitor sets. **Agent-memory systems** (Graphiti, Zep, Mem0) store and
> retrieve probabilistically — uncertified, unattributed, and **single-player**:
> they remember what *your* agent saw in *your* session. Their answer is "here's
> what I recall"; ours is "here is a rule a human on your team certified, and here
> is the exact line it came from." One of those can go in front of an auditor, and
> only one of them changes what a *team's* agents do.
> **Developer-portal and catalog tools** (Cortex, Backstage, LinearB) document and
> measure, but none of them intercept AI-generated work against policy at execution
> time, and none compile knowledge into an artifact an agent executes.
>
> And the honest elephant: hundreds of startups say "we're building the company
> brain." Nearly all of them are RAG over your docs with a chat box — which is why
> they're interchangeable, and why they all compete on retrieval quality, a race
> every model release resets. We refuse that race. The one-minute test that
> separates us from all of them: ask *"where did that rule come from, and who
> approved it?"* Their honest answer is "the model retrieved something similar."
> Ours is a permalink to the exact source line and the name of the human who
> certified it — and if either is missing, the claim never shipped. That's a
> fail-closed build gate, not a feature.
>
> What we understand that they don't: the unit of value is not the UI or the chat
> box — it's the certified corpus plus the enforcement runtime, and the
> accountability trail attached to it. Retrieval pipelines get copied in a quarter;
> a corpus of rules that named humans at *your* company certified cannot be
> scraped, bought, or reproduced by a better model — the scarce input is
> accountability, not compute. Extraction quality commoditizes with every model
> release; certification doesn't. Any coding tool becomes policy-aware by
> connecting to our MCP server. That's our distribution, not our threat.

*Removed: "Cortex ($60M raised), LinearB ($50M raised), Backstage (500k+ users)" —
plausible but unverified, and one wrong figure in front of an investor costs more
than the sentence was worth. Added the agent-memory competitor set, which a partner
in this space will name first.*

### How do you make money? **[lightly corrected]**

> Per-seat SaaS aimed at tech leads and architects first: $50–150/seat/month.
> Enterprise tier for regulated industries, where the compliance requirement
> carries the ACV. **Hosted only — we don't sell a self-hosted deployment**, because
> the privacy guarantee comes from compilation being client-side and our cloud
> running zero inference, not from where the server sits. Self-hosting would trade
> away the whole revenue layer to solve a problem the architecture already solves.
>
> The wedge customer is a 50–500 person engineering org in a regulated industry that
> has already deployed an AI coding assistant and is now managing architectural
> drift. They're already paying for Cursor or Copilot; we're the governance layer
> that makes deploying those tools defensible. A 200-person team at $100/seat/month
> is $240K ARR — that's arithmetic on a list price, not a forecast.
>
> Margins are structural rather than inference arbitrage: compilation runs on the
> customer's machine at zero cost to us, our cloud runs no inference (it verifies a
> hash and serves), and certification is a thin step the customer performs. Expected
> gross margin 80–90%.

*(Same funding figures removed as above.)*

### Other ideas considered **[REWRITTEN — adds Eldrion Atlas + Echo]**

*YC says they often fund the thing listed here. So this answer should read as two
real products that exist, plus three ideas correctly killed — not five regrets.*

> **Eldrion Atlas** — the Electron desktop app that makes the compiled brain
> visible: the org's knowledge graph, decisions and skills as an interface rather
> than a terminal. Built and shipping as a binary today. I didn't apply with it
> because it's a *surface* over the brain rather than a company on its own — but if
> the wedge turns out to be visual (a tech lead who wants to see the graph before
> they trust an agent with it), Atlas is the product and the compiler is the
> backend.
>
> **Eldrion Echo** — a conversational and ambient voice/desktop assistant console
> for the OS: you talk to your company's brain instead of querying it. Built in
> TypeScript/Electron/React over the same Python core, active repo. I didn't apply
> with it because voice is a *distribution* bet where governance is a *correctness*
> bet, and I think correctness is the more defensible thing to be early on — an
> ambient assistant that confidently repeats an uncertified rule is exactly the
> failure mode I'm trying to remove from the industry. But it's the idea I'd most
> want to be talked into, because it's the one where the compiled brain stops being
> developer infrastructure and becomes something everyone in the company touches.
>
> Three I considered and killed, with the reason:
>
> - **General-purpose AI agent memory layer** — too horizontal, no wedge customer,
>   commodity problem with no moat.
> - **Post-PR ADR violation checker** — catches violations too late; the developer
>   has already built the wrong thing.
> - **Documentation search / RAG wrapper** — saturated, no defensibility.
>
> I chose the certification wedge because the buyer already exists (tech leads
> accountable for architectural governance), the gap is demonstrably absent from
> every competitor, and the guarantee is mechanical rather than a model's opinion.

*Atlas and Echo were resolved from the Eldrion brain rather than guessed: Echo is
`PROJ-004` in the project registry ("Conversational and ambient voice/desktop
assistant operating console for Eldrion OS", repo `GowipeNo1/Eldrion-Echo`,
TypeScript/Electron/React/Python/SQLite, status active, last validated
2026-06-25); Atlas is the Electron surface at `surfaces/atlas/` in eldrion-os,
shipping as `EldrionAtlas.exe`. **Founder: sanity-check both one-liners before
pasting — a partner may probe them in the interview.***

---

## Curious

### What convinced you to apply? **[REWRITTEN — tightened]**

> I've proven the technical thesis alone: the loop works, it's deployed, and it's
> self-auditing. What I can't compress alone is the market half — finding which
> regulated-industry segment pays first, and pressure-testing the wedge with people
> who've watched a hundred infra companies pick theirs. YC's batch structure forces
> those conversations into weeks.
>
> Timing is the other reason. "AI coding governance" is a differentiated category
> right now; it becomes a checkbox feature the moment an incumbent bolts on a shallow
> version. The certified corpus compounds for whoever starts accumulating it first —
> I want that to be us, and YC is the fastest route to the customers who start it
> compounding.

## Equity / Batch / remaining Curious — *unchanged, reviewed, accurate*

---

## Prepared for the interview — the question the application doesn't answer

*Not a form field. A technical partner will ask this live, so have it ready:*
**"What stops someone certifying a bad rule to unblock their own PR? And what
happens when that person leaves?"**

> Three mechanical answers, not cultural ones. **You can't certify anonymously** —
> approval refuses to run without an identity and stamps approver name, email,
> GitHub handle, timestamp and device id into the skill, inside the hash seal, so
> it can't be edited afterwards. **You can't certify a fabrication** — approval
> refuses uncited steps and every step is a verbatim quote with a permalink, so a
> certifier's discretion is only over *which real rules we stand behind*, never
> over what the source says; the worst case is promoting a genuine quote that's
> wrong for us, which a reviewer catches by clicking one link. **Wrong rules get
> caught mechanically** — drift detection flags a certified skill when a later
> claim contradicts it (polarity flip, value swap). That's v0 — code-AST drift
> against the actual repo, not just against other claims, is scoped for
> Sprint 55+ — and revocation is a rebuild, because served ⇔ certified ⇔ hashed.
> As for leaving: the name persisting after they go is the point. The rule
> outlives the person and you still know who stood behind it — today both walk out
> together.

**"Is this the same 'multiplayer' as the current YC RFS language?"** No, and
worth being precise if asked. That framing means live co-presence — multiple
people watching and steering one running agent session. Ours is asynchronous:
one person certifies a rule, every teammate's agent inherits it from then on,
closer to git than to a shared cursor. Both are real; we built the governance
one because it's the one that makes an agent trustworthy on someone else's
code, not the one that makes pairing easier. Live co-presence is a plausible
later layer on the same session primitive, not something we're claiming today.

Full version: `positioning.md`, prepared answers.

## Still blocking submission

1. **Founder video** — the form's own error, and the single highest-leverage hour
   left. Script: `docs/yc/founder_video_script.md`. One clean take beats eight
   polished ones.
2. **Demo video** (optional but the strongest evidence you can attach) —
   `docs/yc/demo_script.md`, which carries a record-blocker: the cloud workspace
   currently holds **zero certified skills**. Rebuild and push a governance corpus
   before recording anything against it.
3. **Product link** — the form's "link to the product" field is empty; `eldrion.in`
   is in the company-URL field. Put `https://eldrion.in/` in the product-link field
   too if the site shows the product; leave blank if it's a landing page only.

## What makes this application interview-worthy — the honest read

**Working for it:** a deployed, working system with a real cryptographic guarantee
at its core; a falsifiable thesis ("extraction commoditizes, certification
doesn't"); measured self-criticism (the 0.058 number, the 46-defect audit) that
reads as operator discipline; genuine velocity — the rebuilt codebase went
loop-green to deployed-with-auth in two weeks; and a clean answer to "why won't a
better model kill you."

**Working against it:** two co-founders and one of them part-time, no users, no
revenue, pre-launch. None of
those are fixable by Tuesday — but all four are *named in the application on our
own terms* rather than discovered by the reader, which is the only version of those
facts that interviews well.

**The two levers that remain human:** record the founder video (blocking), and get
even one design partner from "verbal yes" to "ran `praxis build` on their repo" —
a single sentence of real outside usage upgrades the weakest answer in the form.
