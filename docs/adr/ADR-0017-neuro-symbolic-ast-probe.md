# ADR-0017 — Neuro-symbolic AST validation: one structural rule class, not a general engine

## Status

Proposed (2026-07-29). Companion to ADR-0015/0016; same founder decision. Not baselined RED — scoping only.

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
