# Praxis — Metrics

*Updated 2026-07-26. Three metrics, defined so they can't be gamed. Anything not
honestly measurable yet is marked as such rather than invented (kernel invariant 3).*

---

## 1. Time-to-first-certified-skill (TTFCS)

**Definition:** wall-clock from Praxis pointed at a fresh corpus → first
human-certified, evidence-cited skill served over MCP.

**Why it's the activation metric:** it is the moment the whole value chain —
extract → judge → distill → certify → seal → serve — lands for a new team. Short
means adoption is cheap; long means we're a services company.

**Current:** **0.4s** for the compile step (`praxis build --docs` on
`GowipeNo1/eldrion-architecture`, instrumented in the CLI and reported by `build`).
That is the machine half. The **human half** — reading the drafts and approving the
ones you stand behind — is the real cost and has not been timed across a cold start
on a repo the certifier didn't write. **Target: < 1 hour end to end for a mid-size
repo, human review included.**

*Do not quote 0.4s as TTFCS without saying it is the compile step only.*

## 2. Certified-skill executions / week

**Definition:** count of agent `skills` reads of a *certified* skill per week, per
workspace. Certified (sealed) reads only — draft reads don't count.

**Why it's the retention metric:** a certified skill no agent executes is dead
weight. Executions/week measures whether the governed corpus is load-bearing in the
team's daily agent work. It is the numerator of the compounding moat.

**Current:** the meter exists end to end and is now **readable**, which it wasn't
before S-R10 — `praxis status` reports total and last-7-days executions (and a
`--json` `executions` field), read locally with no network call. Real reads have
fired from real MCP calls. **Not yet a rate**: it needs a workspace where a team's
agents run against certified skills daily. **First meaningful signal = the first
design partner's agents reading certified skills on consecutive days.**

## 3. Faithfulness pass-rate

**Definition:** fraction of claims whose assertion is a verbatim substring of its
evidence chunk, with a resolvable permalink (ADR-0001). Measured by the faithfulness
suite; enforced as a fail-closed CI gate and a pre-commit hook.

**Why it's the trust metric:** the entire moat rests on it. It must be **100%**, not
"high" — a single unfaithful claim that ships breaks the audit guarantee we sell. It
is model-independent by construction (select, never generate), so it does not
regress when the underlying model changes.

**Current: 100%.** Faithfulness suite **38/38** on 2026-07-26 with
`test_invariant_holds_on_real_ruff_data` **running**, not skipped. Full kernel suite
558 pass / 5 skip (2026-07-31); client suite 1,213 pass / 3 skip (recorded 2026-07-31). **Target: stays 100%, forever —
it is an invariant, not a KPI to optimize.**

---

## Reading the three together

- **TTFCS** says onboarding is cheap (go-to-market).
- **Executions/week** says the corpus is load-bearing (retention, moat compounding).
- **Faithfulness = 100%** says every one of those executions is provable — the thing
  a probabilistic memory cannot claim.

## The number we publish against ourselves

Extraction precision, model-free, hand-labeled:

| Corpus | Precision | Recall | Labels |
|---|---|---|---|
| ruff (tuned on) | **0.750** | 1.0 | 24-span holdout |
| flask (never tuned on) | **0.058** | — | 2 real among 34 kept spans; pinned `tests/test_conversation_precision.py:157` (a higher figure was published here until 2026-07-31 — superseded; no recorded measurement supports it, and `tests/test_disclosure_traceability.py` now fails if it reappears in a filing-bound doc) |

The filter overfits the repo it was tuned on, and we say so in the application. This
is the layer we explicitly claim commoditizes — a better model or a
correlation-aware label model raises it, and none of it touches the certification
guarantee, which is a substring check rather than a judgment. A human certifier is
also, by design, the filter of last resort: low precision costs *review time*, never
faithfulness.

With the LLM judge tier enabled, precision on the same ruff holdout is **1.000** at
recall **0.778**.

## Honesty note

TTFCS's human half and executions/week are defined but not quoted as rates, because
nothing we've run produced an honest measurement of either — we've proven the *path*,
not the *rate*. Both get published the moment a design partner generates real data.
