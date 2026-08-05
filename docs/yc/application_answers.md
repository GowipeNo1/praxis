# Praxis — YC Application Answers

*Updated 2026-07-26. Every number below was re-verified today against the live
system or a real test run — see the provenance table at the bottom. No fabricated
benchmarks (kernel invariant 3). Where something is not measurable yet, it says so
instead of guessing.*

---

## Company

**Name:** **Eldrion**

*Naming, stated plainly: the company is Eldrion. **Praxis** is the working name of
the product — the compiler and the CLI ship as `praxis` today, and the name may or
may not survive. Where this document says "Praxis" it means the product; "Eldrion"
means the company. `eldrion-os` is our first system, built by the same founder under
the same company before the product was scoped down to what it is now.*

**Describe what your company does in 50 characters or less.**

> `Your company's rules, compiled for AI agents` — 44 chars

*(Alternate, 50 chars exactly: `We compile team knowledge into certified AI skills`)*

**Company URL / demo:** live serving gateway —
`https://praxis-gateway-457338286117.us-central1.run.app` (`GET /health` → 200,
unauthenticated; everything else requires a per-user token).

---

### What is your company going to make?

**A company brain — one your agents obey, not one your people query.**

Every other entrant in this category builds a brain a human asks a question of, where the
output is an answer someone weighs and may ignore. Ours emits a rule an agent is *bound
by*, carrying the name of the person who approved it. Mechanically, that is a
**company-brain compiler with a certification gate.**

Connectors ingest a team's real artifacts — GitHub, GitLab and Bitbucket threads,
Slack exports, local docs, git history. The compiler extracts **claims** where each
assertion is a *verbatim substring* of its source, carrying a permalink to the exact
line or comment. A precision pass drops discussion noise. A distiller composes one
`SKILL.md` per topic out of nothing but cited claims — it never authors prose. A
**named human certifies** it. Certified skills are folded into a hash-sealed brain
artifact and served over MCP, so any agent — Claude Code, Claude Desktop, Cursor,
Codex, Antigravity — executes governed, provable, team-specific rules with an audit
trail from *action → skill → source line → the person who approved it*.

Compilation runs on the customer's machine and is deterministic: **zero LLM calls on
partner data, the raw repo never reaches us.** Only the sealed artifact is pushed,
and our cloud runs no inference — it verifies the seal and serves.

### Why did you pick this idea? What's your domain expertise?

B.Tech in Computer Science, specialization in AI/ML — so the machine-learning half
is formal training, and the part that decides this company is not.

I built **eldrion-os** first — Eldrion's first system, a compiled-knowledge engine
that runs today as a live brain with **111,678 claims** (grade A governance, 0 active
violations, verified 2026-07-22), a CLI through **v1.9.x**, and 5 connectors, over
280 commits. It is our own internal system, not a product with outside users, and I
cite it as evidence of execution rather than traction.

Building it taught me the lesson the product is now built on: **extraction quality
commoditizes with every model release; certification and accountability do not.**
Knowing *which* rule a team stands behind, and who put their name on it, is not
something a better model produces. Praxis is that thesis cut down into a focused
product and proven on public data I don't control.

### How long have you been working on this?

**About three months, full-time — started May 2026.** The current codebases are
much younger than that, and both numbers matter: the product's first commit is
**2026-07-22**, the client's **2026-07-23**, and Eldrion's first system ran
2026-07-13 → 2026-07-23 over 280 commits.

Three months on the problem, two weeks on the code you would actually read. The gap
is a rewrite, not a gap in effort: the first version taught me that extraction
quality commoditizes and certification doesn't, so I rebuilt around certification
rather than patching the old design.

I'm giving you the real dates rather than implying one long runway. What matters is
what is running, and that list is below.

### How far along are you? (all verified 2026-07-26)

**The full loop is built, tested, and deployed — extract → judge → distill →
certify → seal → push → serve into a real agent.**

- **Proven on messy public data:** 40 `astral-sh/ruff` threads / 992 turns →
  **342 evidence-cited claims** across 38 topics, every claim verbatim from its
  source with a permalink (ADR-0001, enforced as the CI gate, fail-closed).
- **A certified skill served over live MCP** — an agent fetched it over real
  JSON-RPC and applied ruff's formatter conventions citing clickable ruff
  permalinks (the go/no-go spike: **GO**, `docs/spike/S3-execution.md`).
- **Cryptographically sealed serving:** served ⇔ certified ⇔ hashed (ADR-0003). A
  skill dropped in post-build or edited in place fails closed and is never served.
- **Hosted gateway deployed and live** on Cloud Run. Compile stays client-side;
  only the sealed artifact is pushed; the gateway runs zero inference.
- **Per-user auth shipped** (ADR-0007): `praxis login` runs GitHub Device Flow, the
  gateway mints a signed session token, every push/pull/serve is authorized against
  that identity, cross-tenant access returns 403 (IDOR-tested). A mandatory
  security review caught and fixed two real issues before merge.
- **Served into a real agent from the deployed endpoint, today:** this working
  session's Claude Desktop is wired to the cloud gateway over MCP and returned
  live governance state from a sealed brain (1,006 claims, score 100 / grade A,
  0 violations). Not a localhost test — the deployed URL, a real client, a real
  bearer identity.
- **Client shipped through `praxis-cli` 0.1.15**, installable, with `connect`
  wiring five agent surfaces (Claude Code, Claude Desktop, Cursor, Codex,
  Antigravity).
- **Tests:** kernel **597 pass / 5 skip**; client **1,217 pass / 3 skip**;
  faithfulness suite **38/38** with the real-ruff invariant running (not skipped).
- **25 ADRs** govern the frozen invariants; a commit hook blocks any commit while
  the faithfulness gate is red.
- **Adversarial self-audit, fully closed:** a 69-agent audit of the demo path
  produced **46 independently reproduced findings — all 46 are now closed**, each
  re-verified against live source. We ran the audit against ourselves and published
  the defect list rather than discovering it in front of a customer.

**Honest status of what is *not* done** — three things, all recorded in-repo:

1. **Extraction generalization is the weak link, and it's measured, not assumed.**
   The model-free extractor's precision is **0.750 on ruff (in-sample)** but
   **0.058 on flask** — hand-labeled, 2 real among 34 kept spans. It overfits the repo it was tuned
   on. This is exactly the layer we say commoditizes, and the layer a better model
   or a correlation-aware label model fixes; it does not touch the certification
   guarantee, which is a substring check, not a judgment.
2. **The workspace currently served from the cloud has no certified skills in it.**
   It is a code-graph brain (imports/contains/calls), so `ask` over it returns
   structural facts, not governed rules. The certified-skill path is proven on the
   ruff and docs corpora locally; the *cloud* workspace has not been rebuilt with
   one. That is a rebuild-and-push, not a missing capability — but until it is
   done, no cloud demo should be shown.
3. **No paying users, no revenue, one verbal design-partner commitment** (a
   friend's startup) not yet onboarded. Founder-as-first-client is real and
   instrumented: TTFCS **0.4s** on my own repo, one certified skill I personally
   approved, and a skill-read counter that fired on a real MCP call.

### Are people using it? Do you have revenue?

No revenue. Users today: me, on my own repos, daily, through the real client and the
real gateway. First external usage starts tomorrow (2026-07-27): our design partner
**Kenesis** (kenesis.ai) is onboarded and begins then. Behind them, **five
independent developers** — employed at companies including **Commvault** — are in
active talks; those are individuals, not company deals, and we say so. I'd rather
show you a working, self-audited system with an honest user count than a padded
one — and the skill-read counter reports partner usage the day it happens.

### The company brain is the product — and it's shared, which is why it's different

We build the **company brain**: your team's knowledge compiled into rules your
agents follow, every one quoted verbatim from its source and approved by a named
human. That's the product.

The property that separates it from every other company brain is that it's
**shared** — the rest of the category is single-player. Cursor's context is my
context; agent memory is what my agent saw in my session. Nobody ships **a rule my
teammate approved, steering my agent.** That is what certification is, and it is
live: the owner certifies and pushes the sealed brain, `praxis members add`
grants teammates read access, their agents pull and execute it, and writes stay
owner-only — the correct asymmetry for governance. Every certification by anyone on
the team upgrades everyone's agent, so the asset compounds with team size rather
than with usage, and it doesn't leave when the person who knew does.

### What's new about what you're making?

Three properties, combined, that no existing "AI memory" product has together:

1. **Deterministically provable** — a claim's assertion is a verbatim substring of
   its evidence or it does not ship. Fail-closed, model-independent.
2. **Accountable** — a named human certified it, and that name is recorded in the
   artifact (ADR-0009).
3. **Executable by agents** — sealed and served over MCP to whatever IDE the team
   already uses.

The unusual design choice: **we deliberately do not compete on extraction quality.**
The distiller is forbidden from writing prose (ADR-0002); it only selects and cites.
That makes faithfulness a property of the *mechanism* rather than a promise about a
model — which is why it survives model changes instead of being re-benchmarked
against each one.

### Why now?

- Agents are getting write access to real production codebases *this year*. They
  act on a guess of a team's conventions, because there is no accountable source
  for them.
- Every model release lowers the cost of the commoditizing half (extraction) and
  raises the value of the non-commoditizing half (certification), because more
  agents acting means more actions that need an audit trail.
- Enterprises will not let a probabilistic memory drive production changes. They
  will require exactly the property we make cheap: *prove where this rule came
  from and who approved it.*

### Who are your competitors? What do you understand that they don't?

Agent-memory systems (Graphiti, Zep, Mem0) and code-search/RAG tools.

**Memory is not governance.** They store and retrieve probabilistically —
uncertified, unattributed, best-effort. Their answer is *"here's what I recall."*
Ours is *"here is a rule a human on your team certified, and here is the exact line
it came from."* A regulated buyer can put ours in front of an auditor. That is the
whole difference, and it is a difference in kind, not in accuracy.

### Why won't a bigger model or an incumbent kill you?

A better extractor makes our *inputs* cheaper and our skills *more* trustworthy. It
commoditizes step 1 of the pipeline and does nothing for certification, the sealed
corpus, or the audit trail. We are the governance layer on top of whatever the best
extractor of the day is — we ride the extraction curve rather than betting against
it.

The moat is the accumulating **per-company certified corpus**: a body of rules a
named human approved, cryptographically bound to source evidence. It cannot be
scraped, bought, or produced by a better model, because the scarce input is a
person's accountability, not compute.

### How do you make money? What are the margins?

Free for solo developers. Teams: a per-seat floor plus certified-skill-execution
consumption.

Margins are **structural, not inference arbitrage** — we never anchor on token
savings, which races to zero with model prices. Compilation runs client-side and
deterministically (zero LLM cost to us, and the customer's raw data never leaves
their machine — the enterprise trust story). Serving is our hosted cloud, which runs
no inference: it verifies a hash and streams a sealed artifact. Certification is a
thin human step the *customer* performs. The corpus is compiled once and served
indefinitely.

Expected structural gross margin **80–90%**, driven by hosting and serving.
**Hosted only — we do not offer self-hosted deployment.** The privacy guarantee
never depended on it: compilation is client-side and deterministic, so the raw repo
never reaches us, and our cloud runs no inference. Shipping a self-hosted tier would
hand away the entire revenue layer to solve a problem the architecture already
solves.

### How will you get users?

Bottom-up through the agent surfaces teams already run. `praxis connect` writes the
MCP entry for Claude Code, Claude Desktop, Cursor, Codex and Antigravity in one
command, so the install cost is a single CLI call inside an IDE the team already
opened. The wedge is one certified skill that stops one recurring mistake; the
retention is the corpus that accumulates behind it.

### What have you learned from users?

The sharpest lesson came from turning the tool on myself and on a non-software
corpus: the extractor's accept-signals were hardcoded software-process vocabulary,
so genuinely normative sentences in another domain ("Every referral must be
scheduled within 48 hours") were silently dropped. Fixing it at the root — a
grammatical passive-deontic rule instead of a longer word list — generalized for
free. The second lesson is the flask precision number above: I labeled it, published
it against myself, and re-prioritized around it rather than quoting the flattering
in-sample figure.

### Founder / team

Two co-founders as of 2026-08-02: Prabhakaran S., technical — B.Tech CSE,
specialization in AI/ML, full-time, and the author of every line of production code
to date; and Athithya S A, CBO, holding equity and working **part-time alongside other
work**. Founder risk is
pre-empted by shipped systems rather than slides: eldrion-os (111,678-claim live
brain, CLI v1.9.x, 5 connectors, 280 commits — internal, no outside users) and the
Praxis product (full certify-and-execute loop green on public data, deployed gateway
with per-user auth, 597 passing tests in the kernel repo (2026-08-02) and 1,217 in the client (2026-08-02), 25 ADRs).

The genuinely hard part — a fail-closed faithfulness gate that survives model
changes — is built and enforced mechanically, not promised.

### Videos

- **Founder video (1 min):** `docs/yc/founder_video_script.md`
- **Product demo (≤90s):** `docs/yc/demo_script.md`

---

## Number provenance — everything above, sourced

| Claim | Source | Verified |
|---|---|---|
| kernel suite 597 pass / 5 skip | `pytest` this repo | 2026-07-31 |
| faithfulness 38/38, real-ruff invariant ran | `tests/test_conversation_faithfulness.py` | 2026-07-26 |
| praxis-cli 1,217 pass / 3 skip | `pytest` in `praxis-cli` | 2026-08-02 (re-run today) |
| praxis-cli version 0.1.15 | `praxis-cli/pyproject.toml` | 2026-07-26 |
| gateway live, `/health` 200 | `curl` against the Cloud Run URL | 2026-07-26 |
| cloud-served brain: 1,006 claims, score 100, grade A, 0 violations | `governance_status` over remote MCP from Claude Desktop | 2026-07-26 |
| 5 connect targets | `praxis-cli/surfaces/cli/services/connect_service.py` | 2026-07-26 |
| team sharing live (owner writes, members read) | `tests/test_gateway_auth.py` — member-reads-not-writes, non-member-forbidden, owner-only-add | 2026-07-26 |
| 5 connectors | `src/praxis/connectors/` | 2026-07-26 |
| 25 ADRs | `docs/adr/` | 2026-07-31 |
| 40 threads / 992 turns (ruff) | `data/cache/ruff/` | this repo |
| 342 claims / 38 topics | S3 build record | this repo |
| judge precision 1.000 / recall 0.778 | 24-span holdout, `evals/conversation_precision_holdout.json` | this repo |
| model-free precision 0.750 (ruff, in-sample) | `evals/conversation_precision_holdout.json` | this repo |
| model-free precision 0.058 (flask) | `evals/conversation_precision_flask_holdout.json`, 2 real among 34 kept spans; pinned at `tests/test_conversation_precision.py:157` | this repo |
| 1 certified skill served over MCP | `docs/spike/S3-execution.md` | this repo |
| TTFCS 0.4s | `praxis build --docs` on `GowipeNo1/eldrion-architecture` | this repo |
| audit: 46 findings, all 46 closed | `docs/DEMO_READINESS_AUDIT.md` | 2026-07-26 |
| first commits 2026-07-22 / 2026-07-23 | `git log --reverse` both repos | 2026-07-26 |
| eldrion-os 111,678 claims, grade A | eldrion-company-brain `governance_status` | 2026-07-22 |
| eldrion-os CLI v1.9.x, 5 connectors, 280 commits | eldrion-os repo + founder record | **confirm exact CLI version at submit** |
