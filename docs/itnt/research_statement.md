# Eldrion Research Statement — Reducing Drift and Hallucination in Compiled Organizational Knowledge

*Prepared 2026-07-28. Written to be pasted directly into a Stage A self-declaration
("technology, scientific foundation") or grant narrative — every claim below is
either verified in-repo or explicitly marked as the open hypothesis being tested.
No claim here asserts a result that doesn't exist yet.*

---

## The one-paragraph version, ready to paste

> Eldrion compiles organizational knowledge (code, conversation, decisions) into
> claims and executable rules for AI agents. Our faithfulness gate (ADR-0001)
> already eliminates hallucination in *extraction* by construction — a claim's
> content must be a verbatim, mechanically-checked substring of its source, so a
> failing or hallucinating model degrades to zero claims, never a false one. What
> remains genuinely open, and what we are actively researching, is hallucination
> and drift in the two places that guarantee doesn't reach: **(1)** estimating
> how much to trust an LLM judge's decisions on a new, unlabeled domain, where we
> have direct empirical evidence that standard weak-supervision methods fail;
> **(2)** detecting when a previously-certified rule has semantically drifted
> from the code or conversation it was distilled from, beyond simple keyword
> contradiction; and **(3)** verifying that an LLM's *generated* output actually
> complies with the certified rule it was conditioned on, rather than merely
> retrieving it — the open problem behind any coding assistant that claims to be
> "governed" rather than just prompted. Each is a defined research question with
> existing evidence, a concrete hypothesis, and a falsifiable success criterion.

---

## Why this isn't a generic "we care about AI safety" statement

Each thread below starts from a result that already exists in the codebase — this
is extending measured findings, not proposing to explore hallucination in the
abstract.

---

## Thread 1 — Judge calibration without labels

**Existing evidence.** `src/praxis/eval/label_model.py` and `agreement.py`
implement two independent unsupervised precision estimators (method-of-moments
and correlation-corrected triplet, both from published weak-supervision
literature — Platanios et al. UAI'14, Jaffe et al. AISTATS'15, Fu et al. 2020) to
estimate an LLM/lexical judge's precision without ground-truth labels. Validated
against real labeled holdouts (leave-one-repo-out), both estimators are accurate
on a healthy-base-rate repo (ruff, true precision 0.75, estimates within a
reasonable band) and **both are confidently, tightly wrong** on low-base-rate
repos: flask's true precision is 0.058, but the estimators report 0.45 and 0.92
respectively. The failure mode is diagnosed, not just observed: at low base rates,
every candidate detector agrees on *topic* far more than it agrees with *ground
truth*, and the moment math mistakes shared topic-homogeneity for shared
correctness.

**Research question.** How do you bound an LLM judge's precision on a new,
unlabeled domain when the standard unsupervised methods provably fail exactly in
the regime (rare true positives) where trust matters most?

**Hypothesis.** Statistically rigorous uncertainty quantification (conformal
prediction / selective prediction) applied to the judge's own confidence signal,
combined with a small, actively-selected label budget (rather than zero labels),
can produce a *calibrated* trust bound — one that correctly widens instead of
confidently misleading — on domains where agreement-based estimation fails.

**Method.** Implement a conformal wrapper around the existing judge tier;
benchmark its calibration (coverage of the true precision within the reported
interval) against the two existing estimators on the same three repos (ruff,
flask, express) plus additional held-out repos; measure the label budget required
to reach a target confidence level via active learning versus random sampling.

**Success criterion.** The conformal/active approach produces intervals that
actually contain the true precision on low-base-rate repos (which both current
estimators fail to do), at a labeling cost materially lower than full direct
labeling. **Kill criterion:** if calibration requires as many labels as direct
estimation would, the honest conclusion is that no unsupervised or semi-supervised
shortcut exists for this regime, and every new domain needs labels — a real,
reportable finding either way.

**TRL:** 1–2 (method design and small-scale validation against existing repos).

---

## Thread 2 — Semantic drift detection

**Existing evidence.** `src/praxis/brain/governance.py`'s `skill_drift` and
`src/praxis/distiller/skill_distiller.py`'s `detect_drift` currently implement
only polarity-flip detection (a claim directly contradicting a certified rule via
negation) — explicitly labeled "Drift v0" in the code's own docstring, with
"code-AST checks" named as unscoped future work.

**Research question.** Can a rule's staleness — the case where the code or team
convention has moved on without a direct contradiction ever being stated — be
detected as a textual-entailment problem between the certified rule and current
evidence, rather than only as explicit contradiction?

**Hypothesis.** A lightweight entailment/contradiction classifier trained on
(certified rule, later evidence) pairs, using the same span-selection
infrastructure as Thread 3's ranker, can catch staleness that polarity-flip
detection misses, without requiring a full LLM call per rule per check.

**Method.** Construct a labeled dataset of (rule, evidence-at-time-T,
evidence-at-time-T+1, drifted?) tuples from repo history already available in
`data/cache`; compare a trained classifier against the v0 polarity-flip baseline
on precision/recall for actual drift events.

**Success criterion.** Meaningful recall improvement over v0 at acceptable
precision, on held-out repos. **TRL:** 1–2.

---

## Thread 3 — Faithful generation conditioned on certified rules

**Existing evidence.** ADR-0001 and `STRATEGY_5Y.md` are explicit that the
faithfulness invariant governs *claims* (selected, verbatim), not *generated*
content — the plan's Year 4 (a coding model conditioned on certified rules)
requires that "the output is verified against" the rules it follows, but no
method for that verification exists anywhere in the current codebase. This is
the one thread with no existing partial implementation — named here because it's
the most consequential gap, not the most mature.

**Research question.** Given a certified, verbatim-cited rule, how do you verify
that an LLM's *generated* code output actually complies with it — not merely that
the rule was retrieved and shown to the model?

**Hypothesis.** Compliance is checkable as a two-part problem: (a) a
specification-extraction step that turns a certified rule into a checkable
predicate where possible (a lint rule, an AST pattern, a test), and (b) for rules
that resist formalization, a verification pass that checks the generated output
against the rule using the same verbatim-grounding discipline as extraction — the
compliance claim itself must cite the specific part of the output and the specific
part of the rule it satisfies or violates, fail-closed on ambiguity.

**Method.** Start narrow: take certified skills already in the repo's own brain,
each backed by a real rule (e.g., ruff formatting conventions already
demonstrated end-to-end), generate code with and without the rule as context, and
test whether a compliance-verification pass correctly flags violations introduced
deliberately (mutation-style evaluation, similar in spirit to how the faithfulness
suite already tests adversarial inputs).

**Success criterion.** The verification pass catches deliberately-introduced
violations at meaningfully-above-chance rate without producing high false-positive
rates on compliant generations. This is the least mature thread — an honest
Stage A framing is "problem precisely scoped, method proposed, not yet
implemented," which is a legitimate TRL 1 statement, not a weakness to hide.

**TRL:** 1 (problem formalized, no implementation yet).

---

## Relation to existing literature — grounding the novelty claim honestly

None of these three threads is being proposed as untouched territory. What's
specific to Eldrion is applying them inside a system that already has a
verbatim-grounding invariant to build on top of, rather than starting from
scratch:

- **Thread 1** extends published weak-supervision theory (Platanios, Jaffe, Fu —
  already correctly cited in-repo) with conformal/selective prediction, applied
  to a documented failure case, not a hypothetical one.
- **Thread 2** sits in NLI/textual-entailment research, applied to the specific
  domain of rule-vs-evolving-code staleness rather than general-purpose
  contradiction detection.
- **Thread 3** sits adjacent to constrained/specification-guided generation and
  program synthesis verification literature, combined with the citation-grounding
  discipline already proven in the extraction path (ADR-0001) — the contribution
  is carrying that discipline from *selection* into *verification-of-generation*,
  which is a different and harder problem than anything currently implemented.

---

## What "we are going to research this" concretely commits to

- Thread 1 and Thread 2 are scoped for near-term execution — both have existing
  code, existing data, and a clear baseline to beat.
- Thread 3 is scoped for design and formalization now, implementation once
  Thread 1/2 free up capacity — it is the highest-value thread long-term (it's
  the actual blocker on Year 4) but the least mature today, and that's stated
  plainly rather than glossed over.
- None of the three threads is claimed as solved. Each has a stated kill
  criterion. A negative result on any of them is a valid, reportable outcome —
  consistent with the self-audit discipline already practiced in
  `label_model.py` and the YC application's "what is not done" section.
