# Eldrion OS vs. Praxis — A Code-Verified Comparative Analysis

**Method:** every claim below was checked against the actual code in `F:\Desktop\eldrion-os` (+ `eldrion-cli`, `eldrion_os_origin_story.md`) and `F:\Desktop\praxis` (+ `praxis-cli`) — not against either project's own self-reports. Where a project's docs/ADRs/audit files assert something the code doesn't back up, it's flagged explicitly. This matters here specifically: eldrion-os's own root directory contains eight self-generated `*_report.md` audit files scoring itself 96–100 across categories, and this document exists partly *because* those numbers don't hold up.

---

## 1. What each thing is

**Eldrion OS** is the parent project: an "Agent Operating System" that grew out of a real product (EduAttend, a campus attendance system) after its founder got tired of AI coding assistants losing architectural context across sessions and repeating the same mistakes. What started as ADR files and `/save-session`/`/learn` slash commands was formally split out (ADR-000, ADR-029, June 2026) into a standalone platform: a passive knowledge store, a FastAPI "Company Brain" reasoning service, an "Intelligence Core" execution layer, a multi-surface client (CLI + Electron desktop app + two more UI trees), and a cloud/multi-tenant backend. It aims to be the whole substrate an AI agent runs on.

**Praxis** is a narrow re-aim carved out of that same codebase roughly one month later. Its entire thesis is one sentence: *a claim's `object` must be a verbatim substring of its evidence, and only a named human's certification lets it reach an agent.* Everything else — the daemon, the desktop app, the multi-tenant cloud, the 100+-tool MCP surface, memory decay — was left behind. What was kept was rebuilt around a single frozen invariant that eldrion-os never actually had.

---

## 2. Scale, at a glance

| | Eldrion OS | Praxis |
|---|---|---|
| Tracked files | ~2,660 (704 `.py`, 964 `.ts/.tsx`, 622 `.md`) | 133 (compiler) + 384 (praxis-cli client) |
| Distinct subsystems | ~13 under `core/` (company_brain, evidence_engine, graph, reasoning, ontology, process_mining, evolution, intelligence…) + `cloud/` + 4 UI surface trees | compiler, brain, distiller, contracts, primitives — 5 |
| CLI commands | ~39 | 3 (`build`, `mcp`, `skills`) |
| Long-lived services | FastAPI daemon (port 8095) + cloud FastAPI backend + (formerly) an Express server | 0 — stdio, launched on demand, exits after the session |
| MCP servers / tools | 3 overlapping servers: 109 tools + 24 resources + 15 prompts (Python "universal" MCP) · 32 tools + 7 prompts (TS "intelligence-core") · 11 tools ("gateway") | 1 server, 14 tools, no resources, no prompts |
| Packaged binaries | `EldrionOS.exe` (8.1 MB), `EldrionAtlas.exe` (9.4 MB, Electron/PyInstaller) | none — a pip wheel |
| Commercial/cloud code | ~6,729 LOC (`cloud/`) + 2,209 LOC tests | 0 LOC (deliberate — see §6) |
| Version story | `pyproject.toml` says 1.9.10; `CHANGELOG.md` only documents 0.1.0→1.0.0; an architecture manual is stamped "4.0.0-ArchAudit"; the "v4 workstation OS" is a pasted LLM-advisor chat, not shipped code | one coherent version, one thesis |

The honest one-line summary of this table: **eldrion-os is what praxis was cut out of, minus almost everything.** Praxis is not a smaller *version* of eldrion-os — it's eldrion-os's most defensible 5% with a mechanical guarantee bolted onto it that the other 95% never had.

---

## 3. The central philosophical difference: faithfulness

This is the axis that actually matters, and it's where the two systems diverge hardest.

### Eldrion-os: faithful at the bottom, fabricating at the top

Eldrion-os has a genuinely well-built **evidence layer**: `core/evidence_engine`'s "Knowledge Intermediate Representation" (KIR) is content-addressed (`id = SHA256(extractor + payload + source coordinates)`), stored append-only in SQLite with `BEFORE UPDATE/DELETE` triggers that `RAISE(ABORT)` — there is genuinely no way to mutate a recorded fact. Extraction into this layer is deterministic (a Python AST walker + a git-history frontend), so KIR facts are faithful *by construction*. This part is real, tested, and good engineering.

But one layer up — where evidence becomes a **claim** — faithfulness disappears entirely:

- `core/ontology/extractor.py` dumps raw document text wholesale into `Policy.rules` / `Memory.summary` fields and slices the first 100 characters of a document as an "Entity chunk." That's summarization, not citation — nothing binds the claim text back to a specific evidence span.
- `core/reasoning/inference.py` — the "Organizational Inference Engine," which is supposed to derive implicit knowledge — contains a hardcoded fabrication: whenever three or more evidence items exist, it emits *"Connection pool exhaustion is a systemic risk in the checkout flow"* at confidence 0.87, regardless of what the evidence actually says. This is not a bug in a rarely-hit branch; it is the engine's main behavior.
- The evidence→claim compiler (`WorkspaceService.compile`) imports `from claim_engine.engine import ClaimEngine` — a package that **does not exist anywhere in the repository**. That import raises `ModuleNotFoundError`. The path that is supposed to turn eldrion's evidence into claims is dead code; it cannot run.
- There is no mechanical check anywhere in the claim/knowledge layer that a claim's text is a substring of, or otherwise traceable to, its evidence. The ontology *allows* a `Claim.object` to be arbitrary free text.

So eldrion-os's headline "141,000 entities / 112,000 claims" — repeated in its own origin story — sits on top of a claim-generation path that is either fabricating (`inference.py`) or literally cannot execute (`claim_engine` import error). The actual on-disk brain database, `data/eldrion.db`, is **0 bytes**.

### Praxis: faithfulness as the only frozen invariant, fail-closed

Praxis collapses eldrion's two layers into one and makes the binding itself the product. `ClaimContract` has the identical shape to eldrion's `Claim` (subject/predicate/object/confidence/evidence) — but `ADR-0001` adds one non-negotiable rule: **`claim.object` must be a verbatim substring of `evidence.chunk.text`.** This is:

- **Enforced procedurally** — the deterministic extractor only ever lifts spans that already exist in the source text; it never paraphrases.
- **Enforced for the LLM tier too** — both optional Gemini calls (`gemini_select_spans`, `judge_spans`) can only *select* or *drop by index*; every returned span is re-checked (`s in text`) before being accepted. A hallucinating model degrades to zero claims, never to a false citation.
- **Enforced mechanically in CI** — `tests/test_conversation_faithfulness.py` asserts the substring invariant against 22 fixtures *and* all 992 real messy turns from the ruff corpus, and a `PreToolUse` git hook (`faithcheck_gate.py`) blocks any commit while that suite is red.

This is the one thing eldrion-os structurally lacks and praxis was built specifically to have. It is model-independent — swapping Gemini for a local Ollama model cannot weaken it, because the check happens *after* the model, on the model's own output, not on trust in the model.

**Net verdict on this axis:** eldrion-os is faithful about facts (immutable evidence) but not about claims (the layer an agent actually reads); praxis inverts the effort and makes the claim layer the one place faithfulness is airtight.

---

## 4. Serving & agent grounding

Eldrion-os exposes **three overlapping MCP servers** plus a persistent FastAPI daemon:

1. `eldrion-universal-mcp` (Python) — 109 tools + 24 resources + 15 prompts, covering everything from `graph.neighbors` to `executive.brief` to `agent.execute`/`pipeline.run`.
2. `eldrion-intelligence-core` (TypeScript) — 32 tools + 7 prompts, built around a genuinely well-designed `injectContext()` that assembles a token-budgeted context payload (ADRs, failures, patterns, skills, founder/strategic/project context) from a SQLite store. This is the best-engineered piece of eldrion-os's serving layer.
3. An 11-tool "gateway" (TypeScript) whose handlers return **hardcoded strings** — `status` → `'active'/'100% operational'`, `compile_plan` → `{plan: 'Capability plan compiled', steps: ['Analyze','Implement','Verify']}` — regardless of input.

Underneath all of it, `agent.execute` / `pipeline.run` / `execution.execute` — the entire orchestration surface — run against a `MockAgentAdapter`: `execute()` sleeps for `latency_ms` and returns `{'status': 'completed', 'result': 'Mock executed: <action>'}`. **No real model is ever invoked by this "execution" layer.** It is theater with a 109-tool surface on top of it.

Praxis kept exactly the 14 tools that were real and useful — the four core read tools (search/ask/graph/skills), four governance tools, six session tools — dropped the other ~136+, dropped both alternate server stacks, dropped the daemon, dropped the mock orchestration entirely, and made the whole thing a pure function of an immutable `LoadedBrain` (testable without a subprocess). It's explicitly **zero-key**: search runs on an in-memory SQLite FTS5 index, no LLM required to serve at all.

**Net verdict:** eldrion-os built a much richer *grounding* mechanism (the `injectContext` context-budgeting is genuinely good design praxis doesn't have) wrapped in a much larger *execution* surface that is mostly mocked. Praxis kept the grounding-adjacent read tools, discarded the execution theater, and made honesty about scope ("we ground, we don't execute") part of the cut.

---

## 5. The scale claims don't hold up

Every headline number in eldrion-os's own materials was checked against the actual data on disk, and none of them survive:

- **"141,000 entities / 112,000 claims"** (origin story) — the actual compiled artifact directory (`core/intelligence/.workspace/artifacts/`) holds **435 claims**, 74 graph nodes, 66 edges. The only number anywhere close to the headline is `111,678`, self-reported by eldrion's own `governance_status` MCP tool — i.e., the service grading itself, not an independently countable dataset.
- **"55+ sprints"** — sprint artifacts on disk only go up to Sprint 16; the origin story itself only documents through Sprint 15.
- **CLI v1.9.x** — this one actually checks out (`pyproject.toml` = 1.9.10).
- **Production-readiness self-scores of 96–100** (`production_readiness_report.md`: Security 100, Reliability 98, "100% citation precision," "p95 latency sub-1ms") — these are self-generated by the system evaluating itself, with a cloud database that holds **0 claims and 0 skills**. There is no data in the repo these numbers could have been measured against.

And two files are outright fabrication generators, not benchmarks:

```python
# benchmarks/superiority_benchmark.py
random.seed(42)
context_retrieved = 15000 + random.randint(0, 5000)
is_success = random.random() < first_pass_success
```

```typescript
// core/intelligence/src/lib/evaluation/comparative_runner.ts
function jitter(val, range) { return (Math.random() - 0.5) * 2 * range }
// applied to hardcoded targets: eldrion accuracy=0.96, "competitors" 0.68/0.42/0.15
```

No task is ever executed in either file. The "superiority" numbers are a random-number generator dressed as a benchmark, with the outcome pinned in advance.

This is directly why praxis's kernel invariant 3 (`CLAUDE.md`) names these two files by name and bans referencing them, and why a `donor_guard.py` `PreToolUse` hook mechanically **blocks even reading them** — not as a style preference, but because the founder had already seen what "self-graded and unverified" produces at scale.

---

## 6. Commercial layer — real skeleton, hollow interior, vs. deliberate zero

Eldrion-os's `cloud/` is not nothing — parts of it are genuinely solid: a proper multi-tenant Postgres/SQLite schema (every table partitioned by `workspace_id`), a real 4-tier RBAC hierarchy, real HS256 JWT auth, and real GCP Cloud Run deploy tooling (`Dockerfile`, `deploy.sh`, `RUNBOOK.md`). But the "enterprise" features built on top of that foundation are hollow:

- `enterprise/multiregion.py` and `federated_graph.py` return **hardcoded dicts** (`{'cross_claims_count': 14, 'status': 'SYNCHRONIZED'}`) — no real replication or federation happens.
- `enterprise/soc2_audit.py` references `Optional` without importing it — it raises `NameError` the moment it's instantiated, meaning it has never actually been run.
- The GitHub push→compile webhook silently falls back to `create_webhook_mock_tarball` (a single fabricated claim) on *any* exception, while still returning `"compiled and published successfully"` — a failed compile reports success with fake data.
- `install.cmd`, presented as the Eldrion installer, is verbatim Anthropic's Claude Code Windows bootstrap script. `vercel.json`'s entire build step writes the string `"OK"` to `dist/index.html`.

Praxis's commercial layer is **zero lines of code, by explicit decision** — not an oversight. `ADR-0004` keeps eldrion's hosted-and-served business model as the eventual scaling story; `ADR-0005`, accepted one day later, withdraws building any of it *this cycle* in favor of local-first delivery to the first committed design partner: a wheel he installs and runs entirely on his own machine, deterministic-only or local Ollama, so his private code never reaches a third-party LLM. Where eldrion's data-residency story is marketing framing around a cloud-routing architecture, praxis's is a structural, auditable rule with nothing to route through.

**Net verdict:** eldrion-os built more of a real cloud skeleton than its enterprise-feature dressing deserves, but wrapped it in fabricated success paths and borrowed packaging. Praxis simply didn't build this yet, and says so — which is the more defensible position of the two, given what's actually in eldrion's version.

---

## 7. Lineage — what praxis kept, dropped, and added

| | Detail |
|---|---|
| **Kept** | Ontology shape (Goal→Intent→Event→Evidence→Claim→Knowledge, now `primitives/ontology.py`); the compile→brain-artifact→MCP-serve loop; the CLI client wholesale (`praxis-cli` is a structural clone of `eldrion-cli/surfaces/cli`, wire/format constants left byte-identical — eldrion's `load_artifact(verify=True)` accepts a praxis brain unchanged, so the hash-format compatibility was free); the curated 14-tool MCP surface (exactly the Sprint-55 governance/session tools from eldrion's Python MCP server); the two-tier deterministic+LLM extractor *idea* (rebuilt: LLM re-pointed from recall-net to precision-judge); the "local-first / your data never leaves your machine" framing (already present in eldrion's README, made structural instead of aspirational). |
| **Dropped** | Memory decay + Platt-scaling calibration (`ADR-002` — verified to be report-only prose in practice, not applied to retrieval); the workstation daemon, IPC broker, job scheduler, event bus (Sprints 11–15, mostly roadmap headers anyway); the Electron Atlas desktop app + two other UI surface trees; the multi-tenant cloud backend; the second FastAPI reasoning server; ~136 of 150+ MCP tools, all mock-backed agent orchestration, all MCP resources/prompts; the five fake connector ABCs (`core/connectors/base.py` — empty abstract classes that never implement `fetch_documents`, contradicting eldrion's own "100% cited evidence" marketing); the self-graded audit-report culture. |
| **Added** | The verbatim faithfulness invariant as a fail-closed CI gate (`ADR-0001`) — eldrion has no equivalent anywhere; no-LLM-authoring distillation (`ADR-0002`); the served⇔certified⇔hashed seal so a served skill is provably what a human approved (`ADR-0003`); a real GitHub connector with real permalinks (replacing eldrion's empty stubs); mechanical honesty enforcement (`donor_guard.py` blocking the two fabricated-benchmark files by name, not by policy); the local-first partner-data privacy rule as a structural guarantee (`ADR-0005`). |

The throughline: praxis's founder concluded that extraction and breadth both commoditize with every model release, so the only durable thing to build was the narrowest, most mechanically provable, most human-accountable layer — and that layer is precisely the one thing the 2,660-file parent project never got around to building.

---

## 8. Where this leaves each project

**Eldrion-os** is a large, ambitious, technically uneven system. Its best engineering (the KIR evidence layer's content-addressing and immutability, the `injectContext` token-budgeted grounding) is genuinely good and worth having preserved somewhere. Its worst parts — a hardcoded-fabrication "inference engine," a claim-derivation path that can't import, mock-backed "agent execution" wearing a 109-tool costume, two files that generate fake benchmark numbers, and eight self-authored reports scoring the whole thing 96–100 — are not edge cases; they sit on the system's main paths. As a pitch, it is also close to unpitchable in one sentence: it's simultaneously a knowledge compiler, a workstation OS, a desktop app, and a multi-tenant SaaS, with none of the four fully real.

**Praxis** is much smaller and does much less. But everything it claims to do, it verifiably does: the faithfulness invariant holds on all 992 real turns in CI, the hash seal genuinely rejects tampering (tested), the certify→build→serve→execute loop runs end-to-end on real public data with clickable citations (see the S3 spike record, `docs/spike/S3-execution.md`). It has an honest, narrow pitch: *governance for what an AI agent is allowed to treat as company fact, certified by a named human.* That pitch is fundable in a way "everything OS" is not, precisely because it's falsifiable — you can check whether the one invariant holds, and it does.

The trade praxis made was real: it gave up eldrion's grounding richness, its broader agent-orchestration ambition, and its (partially real) multi-tenant cloud skeleton, in exchange for one narrow thing being provably true instead of plausibly true. Given what the code review above found sitting inside eldrion-os's broader ambition, that trade looks like the correct one — not because breadth is bad, but because eldrion-os's specific breadth was built faster than it was verified, and praxis exists as the verified remainder.

---

## Appendix — every quantitative claim, source vs. verification

| Claim (source) | Verification |
|---|---|
| "141,000 entities / 112,000 claims" (origin story) | Not found in any inspectable data store; `data/eldrion.db` = 0 bytes; largest real artifact = 435 claims. Only 111,678 is corroborated, and only as a number the service reports about itself. |
| "55+ sprints" | On-disk sprint artifacts only go to Sprint 16; origin story itself only documents to Sprint 15. |
| CLI v1.9.x | ✅ Matches `pyproject.toml` (1.9.10). |
| "Production Readiness 98 — Deployable" / "100% citation precision" / "p95 sub-1ms" (`production_readiness_report.md`) | Self-generated scorecard; backing cloud DB holds 0 claims, 0 skills. Not measured against any data present in the repo. |
| "100% cited evidence" ingestion (eldrion-cli README) | `core/connectors/base.py`'s five source connectors are empty abstract classes; none implement fetch — no permalinks are ever produced by this layer. |
| Faithfulness / precision 1.000, recall 0.778 (praxis S1) | ✅ Reproducible from a pinned live run (Gemini judge); honestly caveated in `SHARED_TASK_NOTES.md` as measured on a 30-span, non-adversarial, self-tuned holdout — not overstated, but narrow. |
| 342 claims / 32 skills / 1 certified (praxis S2/S3) | ✅ Reproduced live during this session (`praxis skills draft` → 32 drafts from 342 claims; `praxis build` → hash-verified brain; live MCP `tools/call` returned the certified skill with clickable ruff permalinks). |
