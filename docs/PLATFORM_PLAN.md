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

---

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
