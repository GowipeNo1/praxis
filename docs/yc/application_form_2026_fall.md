# Eldrion — YC Fall 2026 application (live form answers)

*Form: `https://apply.ycombinator.com/apps/da83aebd-9a56-4460-964f-e111e05a26ae/edit`*
*Prepared 2026-07-26. This file is the source of truth for what goes in the form.*

**Rule for this file:** every factual claim below is either verified in-repo (see the
provenance table in `application_answers.md`) or is a clearly-labelled estimate. Four
answers in the founder's first draft were changed because they conflicted with the
repo — each is flagged **[CORRECTED]** with the reason. Judgment-call rewrites are
flagged **[REWRITTEN]** and are easy to revert.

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

### What is your company going to make? — *unchanged*

The existing answer is accurate and stays as-is.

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
> - **Tests:** 294 pass / 3 skip on the compiler, 1,201 pass / 3 skip on the client;
>   faithfulness suite 38/38 with the real-data invariant running, not skipped.
> - **10 architecture decision records** govern the frozen invariants; a commit hook
>   blocks any commit while the faithfulness gate is red.
> - **Adversarial self-audit, fully closed:** a 69-agent audit of the demo path
>   produced 46 independently reproduced findings — all 46 now closed, each
>   re-verified against live source. I ran the audit against myself and kept the
>   defect list in the repo rather than discovering it in front of a customer.
>
> **Honest status of what is not done — three things, all recorded in-repo:**
>
> 1. **Extraction generalization is the weak link, and it's measured, not assumed.**
>    The model-free extractor's precision is 0.750 on the repo it was tuned on and
>    ≈0.091 on a repo it wasn't — hand-labeled, 44 spans. This is exactly the layer I
>    argue commoditizes, and the layer a better model fixes; it does not touch the
>    certification guarantee, which is a substring check, not a judgment.
> 2. **The workspace currently served from the cloud holds no certified skills** — it
>    is a code-graph brain, so queries against it return structural facts rather than
>    governed rules. That's a rebuild-and-push, not a missing capability, but until
>    it's done I'm not showing a cloud demo.
> 3. **No paying users, no revenue.** One verbal design-partner commitment, not yet
>    onboarded. Founder-as-first-client is real and instrumented: 0.4s to compile,
>    one certified skill I personally approved, and a skill-read counter that fired
>    on a real agent call.

*Changes from the draft: internal file paths removed, and "this working session's
Claude Desktop" reworded — it read as if written from inside a tool session.*

### How long have each of you been working on this? **[CORRECTED]**

> About three months, full-time. I started in May 2026 on the underlying problem —
> how a team's real conventions can be made provable and executable by AI agents —
> and the systems have been rebuilt around what that work taught me. The current
> codebases are recent and deliberate rewrites: the first system's git history
> starts 2026-07-13, and the compiler that became the product starts 2026-07-22.
>
> I'd rather give you both numbers than average them into one that flatters me.
> Three months on the problem, two weeks on the code you'd actually read. The
> rewrite is the point: the first version taught me that extraction quality
> commoditizes with every model release and certification doesn't, so I rebuilt
> around certification instead of patching the old design. What's in those two
> weeks: a full extract → certify → seal → serve loop green on public data, a
> deployed gateway with per-user auth, five agent surfaces wired, and 1,495 passing
> tests across the two repos.

*Was: "Six months, full-time… vision and architecture stable for the last two
months." **Six months is not supportable** — the earliest git history in either repo
is 2026-07-13, and the same application says the product has 1,495 tests and a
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

### How many active users? **[CORRECTED — six-month claim]**

> 1 active user (me). 0 paying customers, no revenue.
>
> I use the system daily as the environment for building the company itself — the
> ADRs, decisions and sprints of this codebase have gone through it, and my Claude
> Desktop is connected to the deployed cloud endpoint over MCP today. Not launched
> externally. One design partner (a friend's startup) has verbally committed and is
> not yet onboarded.

### Revenue — No. *unchanged*

### Previous batch / incubators — *unchanged*

---

## Idea

### Why did you pick this idea? Domain expertise? **[CORRECTED — six-month claim]**

> I built this to solve a problem I was hitting every day as a developer using AI
> coding tools. Cursor and Claude Code are fast at generating code, but they have no
> account of what's forbidden — they'll violate a security constraint or an
> architectural boundary set two sprints ago, and it surfaces in review, if at all.
> Every engineering org adopting AI assistants is hitting this: the tools accelerate
> output and hand the entire architectural-review burden back to humans.
>
> The expertise is lived rather than credentialed. I've been on this since May, and
> I build the system with the system — the brain holds this codebase's own ADRs,
> failures and constraints across every sprint, and enforces them on new work. When
> it catches a violation it was designed to catch, that's the thesis validating
> itself. I also run the tool against corpora I don't control (public repos) so I'm
> not only testing on data I wrote.
>
> The strongest evidence that the problem is real is the part I can't fake: I
> audited my own demo path adversarially, found 46 reproducible defects, and fixed
> all 46. You don't generate that list unless people are about to depend on it.

### Competitors **[CORRECTED — removed unverified funding figures]**

> AI coding assistants (Cursor, Claude Code, Copilot) are not competitors — they
> connect to us over MCP. We're the governance and memory layer that makes them safe
> to use at scale. A developer in Cursor with our MCP server gets every task
> pre-loaded with the org's certified rules, cited to source. We sit behind the
> tools, not against them.
>
> Two real competitor sets. **Agent-memory systems** (Graphiti, Zep, Mem0) store and
> retrieve probabilistically — uncertified, unattributed. Their answer is "here's
> what I recall"; ours is "here is a rule a human on your team certified, and here
> is the exact line it came from." One of those can go in front of an auditor.
> **Developer-portal and catalog tools** (Cortex, Backstage, LinearB) document and
> measure, but none of them intercept AI-generated work against policy at execution
> time, and none compile knowledge into an artifact an agent executes.
>
> What we understand that they don't: the unit of value is not the UI or the chat
> box — it's the compiled organizational memory plus the enforcement runtime, and
> the accountability trail attached to it. Extraction quality commoditizes with
> every model release; certification doesn't, because the scarce input is a person's
> accountability, not compute. Any coding tool becomes policy-aware by connecting to
> our MCP server. That's our distribution, not our threat.

*Removed: "Cortex ($60M raised), LinearB ($50M raised), Backstage (500k+ users)" —
plausible but unverified, and one wrong figure in front of an investor costs more
than the sentence was worth. Added the agent-memory competitor set, which a partner
in this space will name first.*

### How do you make money? **[lightly corrected]**

> Per-seat SaaS aimed at tech leads and architects first: $50–150/seat/month.
> Enterprise tier with self-hosted deployment for regulated industries where the
> compliance requirement carries the ACV.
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

### Other ideas considered — *unchanged*

---

## Equity / Curious / Batch — *unchanged*

---

## Still blocking submission

1. **Founder video** — the form's own error. Script: `docs/yc/founder_video_script.md`.
2. **Demo video** (optional but strong) — `docs/yc/demo_script.md`, which carries a
   record-blocker: the cloud workspace currently holds **zero certified skills**.
   Rebuild and push a governance corpus before recording anything against it.
3. **Product link** — the form's "link to the product" field is empty; `eldrion.in`
   is in the company-URL field.
