# ADR-0017 — Neuro-symbolic AST validation: one structural rule class, not a general engine

## Status

Probe RUN and CONCLUDED (2026-07-31, S-IN3c). Proposed 2026-07-29; companion to ADR-0015/0016, same founder decision.

**Result: the eval gate's clause 3 was NOT cleared — the approach does not generalize at the judge-tier bar, and this stays a probe result, not a shipped feature.** Rule class chosen: *a function added to library code carries type annotations on every parameter (excluding a leading `self`/`cls`) and on its return* — a property of code shape with no verbatim string an ADR-0001 claim could cite. Checker: `src/praxis/compiler/ast_rule.py` (stdlib `ast`; wired into no pipeline, no CLI, no skill). Labeled sample: `evals/ast_typehint_convention.json`, 100 defs newly added in real commits — 50 from praxis (in-sample) and 50 from `pallets/flask` (held-out, never tuned against), baselined RED before the checker existed.

Measured: **in-sample precision 1.000 / recall 1.000** (tp=12 fp=0 tn=38 fn=0); **held-out precision 0.700 / recall 0.875** (tp=7 fp=3 tn=39 fn=1). Recall clears the 0.778 comparison; precision does not clear 1.000.

The failure is specific, not incidental. The checker infers *whether the convention exists here at all* from the file's own adherence, so nothing about "library code" is hardcoded. That single free parameter cannot be set to satisfy both repos: at 0.25–0.30 in-sample is 1.000/1.000 while held-out precision is 0.700; at 0.40 held-out reaches 1.000/0.875 but in-sample recall falls to 0.750. praxis holds a *low*-adherence file (`cloud/gateway.py`, dense with stdlib `BaseHTTPRequestHandler` overrides) to the convention; flask does *not* hold a similarly low-adherence file (`cli.py`, mid type-hint migration) to it. Adherence is therefore not a sufficient signal for "is this convention in force", and a checker that cannot answer that question flags correct code. Pinned as `test_no_threshold_satisfies_both_repos_at_the_judge_tier_bar`.

**Consequence: S-NS1 (rule classes 2–3) does not open** — its precondition was this probe passing. Anything built on this needs a better in-force signal (owner intent, per-directory policy, or the reviewer's own history), not a second rule class on the same foundation.

## Context

The rejected blueprint proposed a general engine that parses the AST of proposed code changes and formally verifies them against "historical conventions embedded in the company brain" — variable scoping, memory allocation patterns, dependency-graph structure. As stated, this is unscoped: "formally verify arbitrary conventions" is a research program, not a buildable feature.

ADR-0001's substring-check already handles conventions that are *textual* ("use `ruff format`," "commit messages follow `type: description`"). What it structurally cannot handle is a convention that's true of code *shape* but never appears as a literal quotable string anywhere — e.g., "public functions must have type hints," which is a property you check by parsing, not a sentence you cite.

## Decision

**Scope to one concrete, narrow rule class, not general AST verification:**

1. Pick a single structural convention type that's common, checkable by parsing, and *not* expressible as an ADR-0001 substring claim — e.g., "public function signatures carry type hints" or an equivalent single, well-defined syntactic property.
2. Build a checker for that one property against a representative corpus (reuse the cached ruff corpus).
3. Measure false-positive/false-negative rate against a hand-labeled sample of real diffs — the same discipline ADR-0001's own precision/recall numbers were held to (0.750 ruff in-sample, ≈0.091 flask out-of-sample — this class of claim needs the same honest, out-of-sample check, not just in-sample confidence).

**Explicitly out of scope:** general AST-based verification of arbitrary conventions, integration with the certified-skill pipeline, any claim that this "prevents a security vulnerability before it is ever committed" (the blueprint's phrasing) — that is a much larger claim than one rule-class checker supports.

## Eval-first gate

1. A labeled sample of real code diffs (some violating the chosen rule, some not), checked into the eval harness before any checker code is written.
2. Precision/recall of the AST checker against that sample, in-sample *and* on a held-out repo the checker wasn't tuned against — mirroring the ADR-0001 judge-tier discipline that already exists.
3. If recall or precision on the held-out repo doesn't clear a bar comparable to the existing extraction judge (precision 1.000 / recall 0.778 on ruff), the approach doesn't generalize and stays a probe result, not a shipped feature.

## Consequences

- **If it works for one rule class:** a template for adding more structural rule classes later, each individually evaluated — not a general "formal verification engine" claim.
- **If it doesn't generalize:** real, measured evidence about where AST-level checking helps vs. where textual citation (ADR-0001) already covers the ground — useful either way, and cheap relative to building the general engine first.

## Enforcement points

None yet — next artifact is the labeled diff sample and the single-rule checker, baselined RED per the sprint gate.
