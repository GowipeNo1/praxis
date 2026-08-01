# ADR-0025 — ICP narrowed to structured-governance-prose corpora

## Status

Accepted (2026-08-01). Founder decision, taken against `docs/GAPS.md` §10 P1, which named
two legitimate resolutions to the S-R11 corpus-dependence finding and required a founder
call to pick one. This ADR records the pick and, more importantly, corrects the mechanism
the narrowing rests on.

## Context

Extraction precision does not survive a corpus change (S-R11, closed 2026-07-27):

| Corpus | Precision | Recall |
|---|---|---|
| `astral-sh/ruff` (tuned on) | **0.750** | 1.0 on a 24-span holdout |
| `pallets/flask` | **0.058** | 2 real among 34 kept spans |
| `expressjs/express` | **0.0** | 0.2 |

This is a ceiling, not a bug. A2's four reject rules moved flask 0.045 → 0.058 and the
residual false positives are linguistically identical to real conventions — same markers
(should / always / we / you / need-to). The correlation-aware LabelModel
(`src/praxis/eval/label_model.py`) already returned a validated negative: it covers ruff and
is *confidently wrong* off-corpus, estimating ~0.92 on flask against a direct 0.058. The
failure mode is base-rate collapse (≤5% positives), not conditional independence, which
pre-empties Snorkel as well.

Two resolutions were available. Build the span-selection ranker and close the dependence —
a TRL 1–3 research programme measured in months. Or narrow the ICP to the corpus shape the
extractor demonstrably handles, at zero engineering cost, and keep the ranker as a stated
research programme rather than an unshipped dependency. The founder chose the narrowing.

### The correction — the predictor is register, not source type

The narrowing was requested as "structured-**docs** repositories." The measured evidence
does not support that framing, and shipping it would misdescribe our own mechanism.

**All three corpora are GitHub issue/PR threads.** `data/cache/{ruff,flask,express}` each
contain a `threads/` directory and nothing else; the labeled holdouts
(`evals/conversation_precision_{flask,express}_holdout.json`) cite `github.com/.../issues/`
and `/pull/` URLs exclusively. ruff scored 0.750 **on threads**. flask and express scored
0.058 and 0.0 **on threads**.

So the variable that separates them is not the document format and not the connector. It is
the **register of the prose**: ruff's maintainers write ADR-shaped normative rationale
inside issue comments — a rule, a reason, a decision. flask and express threads carry
casual discussion — bug narration, one-off clarifications, doc TODOs — which is
linguistically indistinguishable from a convention at the surface level, which is precisely
why lexical rules cannot separate them.

A pre-check built on the requested framing — "does this repo have a `docs/` directory" —
would have passed all three repositories and predicted nothing. Naming the ICP by document
format would also cost us the customers the extractor actually serves: a team whose
governance lives in well-run issue threads is *in* the ICP, and a team with a large but
purely descriptive `docs/` tree is not.

## Decision

**The ICP is a corpus whose governance knowledge is carried in structured normative prose —
ADR / RFC / CONTRIBUTING / handbook *shape* — irrespective of which connector it arrives
through.** Out of scope, until a mechanism exists that measurably handles it: corpora whose
conventions exist only as casual discussion.

1. **Positioning states the limit rather than burying it.** `docs/yc/positioning.md` and the
   India/DPIIT track both name the corpus-shape precondition. The published measured numbers
   stay published — the honesty gate does not relax because the ICP got smaller.
2. **The span-selection ranker remains the stated research programme**, not a shipped
   capability and not a roadmap promise. It is what would *widen* the ICP, and it is exactly
   the unresolved technical uncertainty the DPIIT deep-tech sub-category asks evidence of.
   The negative result is the evidence.
3. **Corpus shape becomes an onboarding pre-check, mechanically.** Recording an ICP without
   enforcing it leaves a partner with a casual-discussion corpus silently receiving 0.058
   precision — the failure mode this repo treats as worst (something reporting success for
   work it did not do). The pre-check is scoped as its own sprint below, eval-first, because
   the signal that predicts corpus shape is **not yet known** and the obvious candidate is
   already falsified.
4. **The pre-check warns; it does not refuse.** A partner may knowingly proceed on a
   casual-discussion corpus. What is not acceptable is proceeding without being told.

## What does not change

- No frozen invariant in `CLAUDE.md`. Faithfulness is unaffected: low precision costs a
  certifier review time and never produces an unfaithful claim, because faithfulness is a
  substring check, not a judgment.
- Extraction quality is still explicitly **not** the moat (invariant 2). Narrowing the ICP
  is a scoping decision about who we serve well today, not a claim that extraction became
  the product.
- The published flask/express numbers stay published, in the same documents, unsoftened.
- The LLM judge tier (precision 1.000, recall 0.778 on the ruff holdout) is unaffected — it
  was never the layer that failed, and it is not available on partner data anyway, since
  partner pipelines are deterministic-only.

## Consequences

- **S-ICP1** (registered in `docs/SPRINTS.md`) must find a signal that ranks ruff above
  flask and express using only what is observable *before* extraction runs. Kill criterion
  stated before it runs: if no candidate signal separates the three measured corpora, the
  pre-check ships as founder-reviewed onboarding guidance rather than as a computed score,
  and that is a legitimate outcome recorded as a negative result (S-R11's precedent).
- The three labeled corpora are the whole validation set. Three points is thin, and any
  signal that separates them is a hypothesis, not a proven predictor — the sprint must say
  so rather than quoting a separation as an accuracy.
- The connector roadmap's ICP rationale (`docs/SPRINTS.md` S-K track, which already reasoned
  from "structured governance prose, not casual chat") is consistent with this ADR and needs
  no revision. S-K2's Confluence-first ordering was argued on exactly this ground.
- A partner-corpus shape check belongs in onboarding material before the next design-partner
  conversation, not after.

## Enforcement points

- `docs/yc/positioning.md` — the corpus-shape precondition is stated in the prepared answer
  on extraction precision, not only in the "Open, and said out loud" section.
- `tests/test_disclosure_traceability.py` — already pins the corrected flask figure across
  `docs/patent`, `docs/itnt`, `docs/yc`; extended here to catch the `0.09` near-miss that
  the `0.091` guard did not.
- `docs/GAPS.md` §1.4, §10 P1 — marked resolved by this ADR, with the resolution named.
