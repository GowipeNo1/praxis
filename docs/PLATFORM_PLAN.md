# Eldrion — the merged platform plan

**Status:** proposed, 2026-08-05. Supersedes nothing; sits above `docs/SPRINTS.md`, which
stays the per-sprint gate record.

**Decision this encodes:** eldrion-os and Praxis become one product. eldrion-os is the
company brain — breadth, surfaces, ~80 engines. Praxis is the kernel that makes any of its
output trustworthy. Neither is a product alone: a brain nobody can trust, plus trust with
no surface.

---

## 1. Naming — no new name is needed

| Thing | Name | What it is |
|---|---|---|
| Company | **Eldrion** | the entity, eldrion.in |
| Platform | **Eldrion** | the governed company brain — what a customer buys |
| Kernel | **Praxis** | the compiler + trust layer inside it |
| Donor | eldrion-os | read-only parts bin and regression guard. Never shipped, never edited. |

**One-liner:** *a company brain whose every answer is quoted from its source, approved by a
named human, and sealed so an auditor can verify it without trusting us.*

The noun gets us understood in three seconds. The clause after it is why anyone picks us.
We never lead with retrieval — that is Glean's fight and we lose it on index quality.

---

## 2. Architecture — one rule decides everything

```
  Surfaces        CLI (praxis review) · MCP · web later
      |
  Organs          ported eldrion-os engines — emit CANDIDATE claims only
      |
  Kernel          Praxis: extraction · faithfulness gate · certification
                  · Merkle seal · attestation · quorum · hosted serving
```

**The one-way rule: port mechanisms, never conclusions.**

Engines, algorithms, data structures and surfaces port freely — the reuse ladder ranks a
ported engine highest. **Outputs do not.** Every claim an organ produces re-enters through
the kernel and is re-derived under ADR-0001 before it can be sealed.

The reason is not tidiness. The moment a sealed artifact carries an unverified claim, **the
seal certifies a fabrication** — and the product *is* the trustworthiness. That is the one
failure with no recovery path. It is also why the radioactive blacklist exists and stays
hook-enforced.

Praxis is **not** upstream of the brain — it is the gate the output leaves through. If it
compiled and then handed off to eldrion-os to serve, eldrion-os could emit claims that never
passed the gate. Compile, certify and seal are one path, and nothing reaches an agent that
skipped it. That is the difference between combining the two and merely stacking them.

### 2b. MCP is the distribution strategy, not the plumbing

The membrane deserves to be named as a strategic asset, because it is the reason a platform
this wide is achievable at this size.

- **Distribution without a client.** No IDE plugin, no web app, no UI war. Claude Code,
  Claude Desktop, Cursor, Windsurf and whatever ships next are surfaces we did not build and
  do not maintain. Five agent surfaces are served today.
- **It is the only channel where "agents obey" is implementable.** You cannot steer an agent
  through a dashboard. MCP is where a rule reaches an agent at the moment of action, which
  makes it the mechanism the positioning depends on rather than a delivery detail.
- **It inverts the integration burden.** The normal path is integrating with N tools. Here
  the tools point at one server: one implementation, N clients, no per-client work.
- **A standard we did not have to establish.** Protocol-level distribution without the cost
  of winning a standards fight.
- **The trust boundary survives the network.** Most MCP servers ask the client to trust
  them. Ours does not need to be trusted — `load_artifact(verify=True)` means the ADR-0003
  seal holds across the wire and the client verifies what it received. That is a
  differentiator at the protocol layer rather than the feature layer.

**The consequence for how we build:** the product surface is a tool list, not a UI.
Expanding means adding tools with schemas, not shipping screens — `log_execution_outcome` is
a function, not a product launch. This is the concrete reason a small team can carry a wide
platform, and the reason adjacent-looking ideas that need screens, workflows and a sync
engine (project management being the live example) are a different kind of undertaking
regardless of how similar they sound.

**The limit, stated so it is not forgotten:** MCP serves agents and does nothing for the
human. The approval queue still needs somewhere a person sits down, which is why Phase 1 is
`praxis review` regardless of how good the tool surface gets. Agents get MCP; humans get the
desk; neither substitutes for the other.

---

### 2c. The end state, and what it makes scarce

Take the belief to its conclusion rather than arguing today's version of it. **If agents write
most production code in five years, then the volume of work needing governance rises with
them — and human approval becomes the bottleneck in our own thesis.** A product that requires
a named human to approve every rule does not obviously survive its own success.

It survives for one reason, and the reason dictates what to build: **one approval amortises
across unlimited agent executions.** Approve a rule once and every agent, on every repository,
for as long as the rule holds, is bound by it. Value scales with the number of *rules
approved*, not with usage — which is why the deck can say value grows with team size rather
than with tokens.

The consequence is a priority we would not otherwise have picked: **the metric to optimise is
approval throughput, not extraction precision.** How many rules can one architect certify in
ten minutes, and how few of those does anyone have to revisit? That makes Phase 1 the core
product rather than a convenience, and it puts the span-selection ranker — which improves
extraction, already documented as commoditising — behind it.

The end state also settles what "governed" has to mean. Not *most* agent actions carrying
provenance: **no agent shipping production code ungoverned.** Anything less is a feature
inside someone else's product; that version is a category.

## 3. Phase 0 — falsify the premise first (1–2 weeks)

The merge is motivated by a specific claim: *eldrion-os extracts from code better than
Praxis does.* That claim is testable now, cheaply, and everything downstream depends on it.

Praxis already extracts code — `providers/source.py` (stdlib `ast`: imports, inherits,
calls, contains) and `providers/tree_sitter.py` (TS/JS/Go/Rust/Java/C/C++/C#). It has
measured baselines on real corpora.

| | Baseline to beat |
|---|---|
| astral-sh/ruff | precision **1.000** / recall **0.778** |
| flask | **0.058** — the low-base-rate ceiling |

**Port:** `repository_intelligence.ts`, `git_crawler.ts`, `file_purpose_compiler.ts`.

**Gate:** beat 0.778 recall on ruff without losing precision, **or** move flask off 0.058.
Same corpora, same harness, no new metric invented for the occasion.

**Either outcome is a win.** Pass → the merge premise is evidence-backed and the rest of
this plan proceeds with confidence. Fail → the premise dies for the price of two weeks,
Praxis keeps its own extraction, and phases 1–4 re-rank around organs that add *surface*
rather than depth. Nothing later in this document depends on which way it goes.

---

## 4. Phase 1 — close the loop (days)

The single action that creates value in this business — a human approving a rule — has no
home. `governance_reviews()` lists low-confidence claims; `skills approve`
(`commands/skills.py:409`) certifies skills with `approved_by` / `approved_at` /
`device_id` per ADR-0009. **They are disjoint.** There is no queue an architect works
through.

**Build:** `praxis review` — prints the pending queue, y/n/edit each, calls the existing
approve path. CLI only. No web app, no dashboard, no new subsystem. This is wiring.

**Gate:** one human approves one rule end to end; the result seals, and
`tools/verify_answer.py` verifies it without importing praxis.

**Why first:** the primary metric — *certified skills approved by a named human, in
production* — is currently zero, and partly zero because nothing makes approving cheap.
Every organ below needs approvals to exist before it has anything to work on.

**Second ordering note (added 2026-08-07):** the review queue is the *write* side of
certification; **S-D2 (ADR-0028) is the read side, and it is currently missing.** The MCP
`skills` list returns filenames only (`mcp_server.py:489`), so a rule an architect approves
through the Phase 1 queue is then offered to agents as a slug. Approving cheaply does not
help if the approved rule cannot be selected — S-D1 → S-D2 → `praxis review` is the order
that makes each step worth the one before it.

**Ordering note (added 2026-08-07):** S-D1 (ADR-0026) adds a *second* refusal condition to
`approve` — a `description` not reproducible from its `applies_to` block — alongside the
existing `[uncited]`. A queue that refuses a draft without saying which condition fired is
worse than no queue, so either S-D1 lands first or `praxis review` must render both
refusals from the start. Cheapest is S-D1 first: it is a day's work and it fixes the
refusal set before anything is built on top of it.

---

## 5. Phases 2–4 — port order and why

| Phase | Organ | Ports | Unlocks | Evidence cost |
|---|---|---|---|---|
| **2** | **Decay Watchdog** | `knowledge_decay_engine`, `stale_detection_engine`, `claim_drift_engine`, `knowledge_versioning` | renewal. Turns a one-time compile into a subscription, and keeps the review queue non-empty | decay heuristics need a real baseline — the classic thing that looks right and isn't |
| **3a** | **Decision Ledger** | `trace_decision_ancestry`, `decision_impact_engine`, `timeline_engine_v2` | the demo. Click a line, get its lineage to the human who approved it | ancestry resolution across repos is unverified |
| **3b** | **Cited Brief** | `weekly_brief_generator`, `founder_query_service` | the **buyer** surface — what a VP opens, vs. the queue the architect opens | needs 2+3a to have content worth briefing |
| **4** | **Contradiction Gate** | `contradiction_engine`, `claim_assessment_engine` | trust at scale — a self-contradictory corpus is worth less than nothing | semantic contradiction is genuinely hard. Not needed below ~100 rules |
| **deferred** | **Compliance Gate** | `architectural_compliance_engine`, `drift_detector` | best distribution: lives on every PR | **highest risk.** We have a filename, not a verified capability. Hold until measured |

Sequential because each phase supplies the next one's raw material — not because capacity
forbids parallelism.

---

## 6. Evidence cost — the real budget line

Porting is cheap. **Re-establishing evidence is not**, and it is the actual cost of every
row above. This is the codebase that shipped `superiority_benchmark.py` and `jitter()`;
assume nothing works as named until re-measured.

Per port, non-negotiable:

1. **Capability eval, baselined before the port** — does it do what the filename claims?
2. **Regression eval** — `/faithcheck` green, full suite green.
3. **Measured delta** against the current Praxis baseline. No delta, no merge.
4. **Probe before scale** — bounded sample first; log what was sampled and dropped.

A port that cannot show a delta gets reverted, and that is a normal outcome rather than a
failure.

---

## 7. What stays fixed

- eldrion-os is **read-only** — donor guard hook enforced. It is the regression control;
  the moment it changes, we lose the ability to say the kernel did not regress.
- Radioactive blacklist unchanged: `superiority_benchmark.py` (+ report/results),
  `comparative_runner.ts`, `benchmark_methodology.md`. Never read, never cited.
- Faithfulness gate green before every commit. Never bypassed, never mocked.
- Compilation local, serving hosted (ADR-0006). Partner pipelines deterministic-only.
- Proprietary. No LICENSE file, no OSS language.

---

## 8. Position wide, build narrow

The pitch describes the platform — a governed company brain with five organs. The
repository ships one organ at a time. These are not in conflict, and the distinction is
what keeps the plan honest: **the deck may describe the company we are becoming; `main`
describes the one we are.**

Concretely: slide 9 can carry the platform. This month's sprint carries Phase 0 or Phase 1
and nothing else.

---

## 9. What would invalidate this plan

- **Phase 0 fails** → the depth thesis is wrong; re-rank toward surface organs. Cheap, and
  the plan is built to absorb it.
- **The approval step is not the blocker.** Every phase assumes the loop in Phase 1 is what
  is stopping adoption. If the real blocker is upstream — install, precheck, extraction
  quality — phases 2–4 are premature and this document re-ranks around whatever is actually
  breaking.

The second one is not answerable from inside the repository. It needs a user.
