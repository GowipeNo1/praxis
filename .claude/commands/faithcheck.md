---
description: Faithfulness gate — run before any commit (ADR-0001)
---

Run the praxis faithfulness gate:

1. `.venv/Scripts/python.exe -m pytest tests/test_conversation_faithfulness.py -q -rs`
   - 0 failures required.
   - `test_invariant_holds_on_real_ruff_data` must RUN, not skip. A skip means `data/cache/ruff/` is missing — report RED and say why.
2. `.venv/Scripts/python.exe -m pytest -q` — full suite (expected: all pass, 3 known skips: `tree_sitter_languages` missing, shallow git history, and the S1 after-precision live gate which needs `GEMINI_API_KEY`).
3. Report GREEN or RED with the pytest tail. RED blocks any commit: fix the root cause. Never mock, weaken, skip, or bypass the faithfulness tests to get green. (A PreToolUse hook in `.claude/hooks/faithcheck_gate.py` also enforces this mechanically on `git commit`.)
