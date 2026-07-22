# Praxis — Metrics

*Three metrics, defined so they can't be gamed. Current values are from the spike
on real public data; anything not yet measurable is marked, not invented.*

---

## 1. Time-to-first-certified-skill (TTFCS)

**Definition:** wall-clock from `praxis` pointed at a fresh corpus → first
human-certified, evidence-cited skill served over MCP.

**Why it's the activation metric:** it's the moment the product delivers its whole
value chain — extract → judge → distill → certify → seal → serve — for a new team.
If it's short, adoption is cheap; if it's long, we're a services company.

**Current (ruff spike):** the full pipeline is proven end-to-end and reproducible
(`docs/spike/S3-execution.md`). A wall-clock number is *not yet honestly
measurable* — the spike ran the stages across sessions with a bounded live-judge
pass, not one timed cold run. Instrument a single cold-start run before quoting a
figure. **Target: < 1 hour for a mid-size repo.**

## 2. Certified-skill executions / week

**Definition:** count of agent `tools/call skills` reads of a *certified* skill per
week, per workspace. Only certified (sealed) reads count — draft reads don't.

**Why it's the retention metric:** a certified skill that no agent executes is dead
weight. Executions/week measures whether the governed corpus is actually load-
bearing in the team's daily agent work. It's the numerator of the compounding moat.

**Current:** 1 certified skill, executed over live MCP in the spike (proof the meter
exists and the path works). Not a rate yet — needs a real workspace with agents
running against it. **Target: grow monotonically per design-partner workspace;
first meaningful signal = first partner's agents reading certified skills daily.**

## 3. Faithfulness pass-rate

**Definition:** fraction of claims whose assertion is a verbatim substring of its
evidence chunk, with a resolvable permalink (ADR-0001). Measured by the
faithfulness suite; enforced as a fail-closed CI gate and a PreToolUse commit hook.

**Why it's the trust metric:** it is the property the entire moat rests on. It must
be **100%** — not "high." A single unfaithful claim that ships breaks the audit
guarantee we sell. This metric is model-independent by construction (select-not-
generate), so it does not regress when the underlying model changes.

**Current:** **100%.** The faithfulness suite runs the invariant against real ruff
data and is green; the commit gate blocks any commit while it's red. **Target:
stays 100%, forever — it is an invariant, not a KPI to optimize.**

---

## Reading the three together

- **TTFCS** says onboarding is cheap (go-to-market).
- **Executions/week** says the corpus is load-bearing (retention + moat compounding).
- **Faithfulness = 100%** says every one of those executions is provable (the thing
  competitors' probabilistic memory cannot claim).

Supporting quality signals from the spike (real): precision **1.000** / recall
**0.778** on the judge holdout; **342** claims over **38** topics from **992**
turns; serving cryptographically sealed (served ⇔ certified ⇔ hashed, ADR-0003).

## Honesty note

TTFCS and executions/week are defined but not yet quoted as numbers, because the
spike didn't produce an honest measurement of either — it proved the *path*, not the
*rate*. Kernel invariant 3: only real numbers get cited. We instrument and publish
these the moment a design partner generates real data, per the S6 measurement plan.
