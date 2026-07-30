---
name: sprint
description: Run one eval-gated praxis sprint end to end (restate the Gate, eval-first, probe-before-scale, faithcheck-green, commit + push, update notes). Use when the user runs `/sprint <id>` or explicitly asks to run/continue a named praxis sprint (e.g. S-A…S-F, S1…S9). Requires an explicit sprint id from the human — never auto-start a sprint on your own.
---

# Praxis sprint runner

Run exactly one eval-gated sprint. The sprint id is passed as the argument
(e.g. `S-F`). Do the work for that one sprint and **stop at its Gate** — never
begin the next sprint in the same session.

## Procedure

1. Read `SHARED_TASK_NOTES.md` (the cross-session bridge), then the
   `<sprint-id>` section of `docs/SPRINTS.md`.
2. **Restate that sprint's Gate verbatim before writing any code.**
3. **Eval-first:** create or extend the capability + regression evals and
   BASELINE them (run them RED) before implementing. No implementation exists
   before its eval does.
4. **Probe before scale:** any expensive or full-corpus pass gets a bounded
   `/probe` first — log what was sampled/dropped, no silent caps.
5. **Implement per the reuse ladder** (ported engine → stdlib → already-installed
   dep → vetted permissive OSS; see `CLAUDE.md` gate rules). Proprietary
   throughout; donors stay read-only.
6. Re-run the evals and compare deltas to the Gate. **Stop at the Gate.**
7. Run `/faithcheck`; only when it is green, commit (conventional format) and
   push `GowipeNo1/praxis` `main`. Never `--no-verify`; never mock/weaken/skip
   the faithfulness suite.
8. **Update `docs/SPRINTS.md` — every sprint, no exceptions.** Three places, or
   the file goes stale and the next session runs off a wrong map:
   - the sprint's own `###` section header → `— COMPLETE (<date>), Gate MET`
     (or `NARROWED` / `BLOCKED`, whichever is true), plus a short paragraph:
     what shipped, the commit, and any limit or negative result;
   - the **run-order list** → strike the finished item (`~~**S-X**~~ — DONE
     <date> (`<sha>`)`) and mark whatever is now next;
   - the **Completed / shipped** line at the top, plus the unpushed-commits note
     if the push did not land.
   Carry any honest limit into the run-order entry too — a sprint recorded as
   plain DONE when its stated motive failed to hold is a lie the next session
   inherits.
9. Update `SHARED_TASK_NOTES.md` (Done / Next / Decisions / Probes / OSS
   adoptions) before ending.

## If the Gate cannot be met

Record the precise breakage under **Blocked** in `SHARED_TASK_NOTES.md` instead
of forcing green. Recording an honest failure is a successful sprint outcome;
faking the Gate is not.

## Guardrails (from `CLAUDE.md`)

- One sprint per session; fresh session on phase transition.
- Auto sessions execute the **settled** scope only — re-scoping requires the human.
- Partner data never goes to a third-party LLM; API keys in env only.
