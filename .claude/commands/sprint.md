---
description: Run one eval-gated praxis sprint (usage — /sprint S1)
argument-hint: <sprint-id>
---

Run sprint $ARGUMENTS.

1. Read `SHARED_TASK_NOTES.md`, then the $ARGUMENTS section of `docs/SPRINTS.md`.
2. Restate that sprint's Gate verbatim before writing any code.
3. Eval-first: create/extend the capability + regression evals and BASELINE them before implementing. No implementation before the eval exists.
4. Probe before scale: any expensive or full-corpus pass gets a bounded `/probe` first.
5. Implement per the reuse ladder (ported engine → stdlib → installed dep → vetted permissive OSS; see `CLAUDE.md` gate rules).
6. Re-run evals, compare deltas to the Gate. Stop at the Gate — never start the next sprint in the same session.
7. `/faithcheck` green, then commit (conventional format) and push `GowipeNo1/praxis` `main`.
8. Update `SHARED_TASK_NOTES.md` (Done / Next / Decisions / Probes / OSS adoptions) before ending.

If the Gate cannot be met, record the precise breakage under Blocked in `SHARED_TASK_NOTES.md` instead of forcing green.
