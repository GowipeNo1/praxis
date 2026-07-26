# Demo-readiness audit — praxis-cli

69-agent adversarial audit of the demo path (2026-07-25). Every finding below was
reproduced by an independent verifier before being recorded; unverified claims were
dropped. 59 confirmed of a larger candidate set.

Blockers fixed in commit 3f40e08 + follow-up: ask honesty (fabricated 0.75 +
stripped DRY RUN), banner product/version, push checklist tick, sync empty-brain
overwrite, typing imports (Python <3.14), .praxis self-ingestion, markup escaping,
bare skills, explain/graph guidance.

---

## Status (2026-07-25)

**All 12 blockers fixed and shipped** (praxis-cli 0.1.9 / 0.1.10), plus two
"embarrassing" ones found to be squarely on the demo path:

- `praxis ask "q" --live` errored "Missing argument" — flags after a positional
  argument were never parsed (fixed for callback-only commands; real groups keep
  the default or they swallow their subcommand's flags).
- `doctor --fix` printed nothing when nothing was auto-fixable, then told you to
  run `--fix` — a loop. Now explains, and prints each check's real remediation.

### Re-triage + S-R2 close-out (2026-07-25)

Headings below are prefixed `[CLOSED]` where the defect no longer reproduces.
**18 of the 46 listed findings are closed; 28 remain open.** _(Superseded — see
the 2026-07-26 close-out below: all 46 are now closed.)_

### Full close-out (2026-07-26)

Re-verified the 7 findings still marked open (1, 5, 12, 13, 14, 19, 26) against
current praxis-cli source. **Six were already fixed by earlier S-R sprints but
never re-marked here**, confirmed by reading the named code, not the doc:
- **1, 12** — `draft()` prints why 0 skills were drafted and what to do
  (`skills.py`, the `if not names:` branch); no longer a bare zero loop.
- **13** — `approve_skill` stamps `approved_by`/`approved_at`/`device_id` into
  the certified frontmatter (`_stamp_approval`, ADR-0009); `skills list` shows it.
- **14, 26** — `ConfigService._ALIASES = {"telemetry": "telemetry_enabled"}` plus
  bool-casting of `off`→`False` make `praxis config set telemetry off` actually
  disable telemetry; verified end-to-end (`config.json` → `telemetry_enabled:
  false` → `is_enabled()` False).
- **19** — telemetry is wired (`container.py`, `mcp_server.py` `record_event`),
  local-only; README's "Uploaded?" cell says "Never / none collected".
- **5 — fixed this session** (praxis-cli `1fd8f4f`): bare `skills draft` defaulted
  to a non-existent `data/cache/ruff` and told users to "run the connector fetch
  first" (no such command), and `--help` advertised `astral-sh/ruff`. Now defaults
  to the cwd's own docs; the `DEFAULT_CACHE`/`DEFAULT_REPO` ruff constants were
  removed at their root (`build` derived the same slug from the import — also fixed).
  Regression tests in `test_skills_cli.py`.

**All 46 findings are now closed.** Suite 1194 pass / 3 skip; honesty +
faithfulness + evidence-integrity gates green.

- **Closed by 0.1.9/0.1.10, independently re-verified against current source**
  (each read back in the file the fix names, and the repro re-run where it was
  safe to): **3, 4, 8, 10, 17, 18, 25, 41.**
  - The 3/25 fix landed at `registry.py:58-62` (`allow_interspersed_args` for
    callback-only groups), not at `ask.py` as the finding proposed — one line
    covers every group-mounted command. **It has no regression test**; a
    refactor could silently reintroduce it. Same for #18's `.pushed` marker.
  - **10 has a narrow residual:** a `--code`-only build that yields no
    `Class`/`Function` entities still falls into the docs-only branch and names
    the wrong cause.
- **Closed by S-R2** (praxis-cli `443b71d`, evals in
  `surfaces/cli/tests/test_no_fabricated_numbers.py`): **6, 20, 28, 30, 32, 37,
  38, 39, 42.**
  - **28 was NOT already fixed, contrary to the first re-triage.** `banner` and
    `praxis version` did single-source the real version, but `praxis config get
    version` still answered `0.1.0` from `~/.praxis/config.json` — a
    display-layer overlay on `config list` alone would have left the phantom
    live on a sibling command. `version` is now derived in `ConfigService` for
    `list` and `get`, and `set` refuses it.
  - **42 fixed by labelling, not by the proposed weight change.** The finding
    says the vector tier "returns 0 results for any real query" — it does not:
    `VectorProvider.search` substring-matches entity ids and can hit. Dropping
    its 0.30 weight would have been a fix built on an overstated premise, so the
    stub is labelled where it is printed instead.
- **15 — CLOSED, verified live.** `Eldrion` `eec5d7f` (`cli-studio/index.html:210`) is
  an ancestor of `origin/main`, and `dist/` is untracked (Vercel builds from source),
  so the stale `dist/cli-studio/index.html` seen locally was only a leftover local
  build, not what is served. Fetched `https://eldrion.in/cli-studio` and the copy
  block reads `praxis skills approve <skill>` — the erroring bare form is gone.

**28 findings remain open**, all "embarrassing" or minor. None are honesty
violations, crashes, or data-loss. Each entry below carries a verified repro and
a concrete fix.

S-R2 also fixed 12 doc defects that were **not** in the original 59 — surfaced by
executing every command string in README / kit / privacy doc, which is what the
S-R2 gate demands. They are recorded in the commit message rather than added as
findings here: push destination (a dead GitHub `brain-<id>` path with no command
callers), credentials path, `doctor --fix` overclaimed repairs, device-flow
"opens github.com", per-clone pre-push hook described as team-wide, `update`'s
non-existent periodic check, `login`'s real trigger, `ask` needing `--live`,
`connect --remote`'s required URL, the incomplete local-storage table, a `bash`
fence holding a non-command, and the telemetry section describing a file nothing
writes.

Known-good after the fixes: install → init → build → skills draft → approve →
build → explain / graph / status, on Python 3.10-3.14. `login`/`push`/`connect`
need a real account and were not exercised.

---

## Open findings

### [CLOSED] 1. [blocker] The documented certification step `praxis skills draft --docs .` silently drafts 0 skills, and `praxis skills` then tells you to run that exact command again

- **Repro:** `cd <a normal git repo> && praxis init && praxis build && praxis skills draft --docs . && praxis skills`
- **Why:** This is step 5 of eldrion.in/docs DESIGN_PARTNER_KIT — the certification moat, the whole point of the demo. On a typical repo the partner gets a zero-result line with no explanation and no next step, then guidance that loops them back to the command that just failed. There is no message explaining why 0 were drafted or what would fix it.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:231 — in `draft()`, branch on `if not names:` and print why plus a real next step ("no topic had >=2 related claims; point --docs at a dir with CONTRIBUTING/ADRs, or add rules to your docs") instead of a bare "Drafted 0 skill(s)"; and change the empty-state at skills.py:252-256 so it does not re-suggest `praxis skills draft --docs .` when that 

### [CLOSED] 2. [embarrassing] `praxis rebuild` never rebuilds — silent AttributeError fallback, prints "✓ Company Brain rebuilt" while producing no artifact

- **Repro:** `cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=/tmp/empty .venv/Scripts/python.exe -m surfaces.cli.main rebuild -y`
- **Why:** The compile step of rebuild is dead code that has never run. A partner told to "rebuild after a major refactor" gets a success message and an unchanged (or absent) brain. The failure is invisible — no error, no non-zero exit.
- **Fix:** surfaces/cli/commands/rebuild.py:70 — replace `sync.callback(ctx=ctx, ...)` with the direct call `sync(ctx=ctx, workspace=workspace, verbose=False)` and delete the bare `except Exception: _run_sync_inline(...)` fallback (:71-73) plus the unused `MagicMock` import (:68) so real failures surface instead of printing a false "✓ rebuilt".

### [CLOSED] 3. [embarrassing] `praxis ask` fails on the exact invocations printed in its own `--help`

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main ask "What policies are active?" --raw`
- **Why:** Copy-pasting an example straight out of `--help` produces a usage error. `--connector` is also the form referenced in the public PRIVACY_AND_SECURITY.md table. Any partner following the natural `command "arg" --flag` shell convention hits this on their first flag.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/core/registry.py:49 — before `app.add_typer(module.app, name=module_name)`, add `module.app.info.context_settings = {**(module.app.info.context_settings or {}), "allow_interspersed_args": True}` (one line, fixes ask/explain and all 18 other group-mounted commands at once).

### [CLOSED] 4. [embarrassing] `praxis doctor --fix` does nothing and then tells you to run `praxis doctor --fix`

- **Repro:** `cd F:/Desktop/praxis-cli && diff <(… main doctor) <(… main doctor --fix)`
- **Why:** `doctor` is the documented escape hatch ("If a step fails, `praxis doctor` … points at the fix"). On a clean machine it permanently shows 2 warnings and points at a flag that is a no-op — a closed loop with no way out.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/doctor.py:83 — print `result.fix` under each warn/fail line when set (honors the flag help), and at line 91/94 suppress the "Run `praxis doctor --fix`" tail when `fix` is already True.

### [CLOSED] 5. [embarrassing] `praxis skills draft` with no args points at a "connector fetch" command that does not exist, and defaults to a hardcoded third-party repo

- **Repro:** `cd <any repo> && praxis skills draft`
- **Why:** `praxis skills draft` is a plausible thing to type (the docs show `skills draft --docs .`, and tab-completion/muscle memory drops the flag). The guidance names a step with no corresponding command, and the error leaks a hardcoded path to an unrelated OSS repo (astral-sh/ruff) into a partner-facing message.
- **Fix:** surfaces/cli/commands/skills.py:219 — before the branch, fall back to the documented path instead of the ruff cache: `if docs is None and not cache.exists(): docs = Path.cwd()`, and drop DEFAULT_CACHE/DEFAULT_REPO (skills.py:34-35) so --help stops advertising data/cache/ruff and astral-sh/ruff.

### [CLOSED] 6. [embarrassing] `praxis history gate` prints "Precision: 0% (threshold 80%)" computed from zero judged claims, and `history scan` tells you to review an empty file

- **Repro:** `cd <demo git repo, registered> && praxis history scan demorepo && praxis history gate demorepo`
- **Why:** "Precision: 0%" from a 0/0 division is a printed metric with no measurement behind it, rendered as a red FAIL — on a repo where the tool simply mined nothing. The remedy "Review more claims in the sheet" is impossible: the sheet is empty. The empty "Sample:" header is visibly broken output.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/runtime/history/quality_gate.py:135 — cap the sample rule at what exists and stop rendering an undefined metric: `if judged < min(MIN_REVIEWED, total) or total == 0:` plus report precision as "n/a (0 judged)" when judged==0 (display at surfaces/cli/commands/history.py:92); and at surfaces/cli/commands/history.py:45 skip the "Sample:"/"mark each line's verdict" bl

### [CLOSED] 7. [embarrassing] Empty-state listings dead-end with no next step

- **Repro:** `cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=/tmp/empty .venv/Scripts/python.exe -m surfaces.cli.main repo list   /   … main workspace list`
- **Why:** `praxis repo add` is step 2 of the top-level help's own onboarding sequence, but `repo list` — the natural way to check that step — never names it. `workspace list` printing an empty list above "Active: default" reads as a bug. Contrast `praxis skills`, which does print next-step guidance when empty; the pattern just wasn't applied to these two.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/core/workspace.py:16 — make exists() agree with list(): `return (self.get_workspace_path(name) / "workspace.json").exists()`, so the auto-heal in commands/workspace.py:47-53 rewrites metadata for orphan dirs instead of raising AlreadyExists into a bare except (separately, add a `Run: praxis repo add <path>` hint to the empty branch of repo.py:56).

### [CLOSED] 8. [embarrassing] `praxis sync` — the first "Next:" step `praxis init` prints — silently wipes the compiled brain and reports success

- **Repro:** `cd <project> && praxis build --docs F:/Desktop/praxis-cli --repo local/test && praxis status && praxis sync && praxis status && praxis explain build   (source: F:/Desktop/praxis-cli/surfaces/cli/comma`
- **Why:** `praxis init` ends by telling the user to run `praxis sync` first. sync calls compile_registered_repos() on a workspace with no registered repos, gets nothing, and unconditionally write_artifact()s the empty result over the existing brain (sync.py:51-56). One keystroke destroys everything the demo just built, prints a green ✓, and `praxis status` still says "✓ Healthy" with 0 entities. Every subse
- **Fix:** surfaces/cli/commands/sync.py:51 - if compile_registered_repos returns no repositories, skip write_artifact and emit build.py:148's warning ("No repositories registered. Run `praxis repo add <path>` then `praxis sync`.") instead of sealing an empty brain over the existing artifact.

### [CLOSED] 9. [embarrassing] `praxis graph <topic>` finds nothing for every topic that works in `praxis explain` — all docs-build entities are named after the repo slug

- **Repro:** `praxis build --docs F:/Desktop/praxis-cli --repo local/test && praxis explain build && praxis graph build   (entity naming: F:/Desktop/praxis-cli/surfaces/cli/runtime/compiler/providers/conversation.p`
- **Why:** The demo sequence is `praxis explain <topic>` immediately followed by `praxis graph <topic>`. Because conversation.py sets every entity's name to the claim subject (the repo slug), a docs-only brain contains N identically-named entities and graph's name/id filter can never match a real topic. The partner sees explain succeed then graph dead-end on the identical word one line later, and the bare gr
- **Fix:** conversation.py:327 — add the doc path to the subject fallback: `subject = (meta.get("thread_title") or meta.get("doc_path") or chunk.repository).strip()` (local_docs.py:99 already emits `doc_path`); this fixes graph node names and explain's subject column at once — note it changes claim ids, so the "--docs reproduces byte-for-byte" comment at build.py:41 needs updating.

### [CLOSED] 10. [embarrassing] `praxis graph` tells you to run `praxis build --code .` even right after you ran `praxis build --code .`, and calls a source build "a docs-only build"

- **Repro:** `cd <project> && praxis build --code . && praxis graph   (F:/Desktop/praxis-cli/surfaces/cli/commands/graph.py:68-73)`
- **Why:** graph.py:68 keys the hint on `not brain.relationships` rather than on whether source was compiled, so any source build that yields no edges (a small module, a leaf package, a repo without cross-imports) is mislabelled "a docs-only build" and the user is instructed to re-run the exact command they just ran. On stage this is an unrecoverable loop: the partner does what the tool says, gets the same m
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/graph.py:68-73 — drop the "docs-only build" assertion and the self-referential `praxis build --code .` line; say instead that edges come from class/inheritance structure and this brain has none (real fix: have source_ast._compile_python emit the repo→entity `contains` relationship it already emits in _compile_declaration at source_ast.py:187).

### [CLOSED] 11. [embarrassing] The certified SKILL.md — the demo's core deliverable — is a list of truncated sentence fragments with raw markdown bold and unbalanced backticks/parens

- **Repro:** `praxis skills draft --docs F:/Desktop/praxis-cli && praxis skills approve local-praxis-cli && cat .praxis/skills/certified/local-praxis-cli.md`
- **Why:** This file is the product: the governance artifact a named human approves and the thing the moat is built on. Every step is a mid-sentence cut with unclosed parens (`(\`praxis build\` is deterministic`), a dangling bold marker (`local Ollama** —`), or a bare fragment (`code never leaves it.`). Ten of twelve "Prohibitions" are simply lines containing the word "never". A partner who opens the artifac
- **Fix:** Unwrap hard-wrapped paragraph lines when building chunk.text in F:/Desktop/praxis-cli/surfaces/cli/runtime/connector/connectors/local_docs.py:61 (split on blank lines, join intra-paragraph newlines to a space) so F:/Desktop/praxis-cli/surfaces/cli/runtime/compiler/providers/conversation.py:264 sentence-splits whole sentences instead of wrap fragments — doing it at ingest keeps ADR-0001's verbatim-

### [CLOSED] 12. [embarrassing] `praxis skills draft --docs .` — the exact next step `praxis skills` prints — outputs "Drafted 0 skill(s) from 0 claims" with no guidance, and `praxis skills list` then repeats the same suggestion

- **Repro:** `mkdir demo && cd demo && printf '# Demo Project\n\nWe use Postgres for the primary datastore.\n' > README.md && praxis init && praxis skills && praxis skills draft --docs . && praxis skills list`
- **Why:** A fresh project whose README states a real convention yields zero claims, and the command reports it as a bare zero with exit 0 and no explanation of why nothing was found or what to do instead. `praxis skills list` then prints the identical suggestion, so the user loops between two commands that each tell them to run the other. In a demo where the partner's own repo happens to lack the exact sent
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:231 — when `not names`, replace the bare count line with actionable text (e.g. "No normative claims found in the markdown under <path> — Praxis only drafts skills from rule-shaped sentences ('always/never/must/require'); point --docs at a repo with CONTRIBUTING/ADRs/decision docs") and gate the `list_cmd` hint at :254 so it doesn't re-suggest `

### [CLOSED] 13. [embarrassing] `praxis skills approve` advertises a "named approver" but records no approver anywhere in the certified artifact

- **Repro:** `praxis skills approve local-praxis-cli && head -8 .praxis/skills/certified/local-praxis-cli.md   (F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:88-107)`
- **Why:** `praxis skills list` tells the user "praxis skills approve <name>    # you certify — named approver", and certification-with-accountability is the pitch. The command copies the file unchanged: the certified artifact is byte-identical to the draft and names nobody. A partner asking "so where does it say I approved this?" during the demo has no answer. The bare lowercase `certified -> <path>` output
- **Fix:** In approve_skill() (F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:88-107), inject `approved_by` (from IdentityService's ~/.praxis/profile.json name/email, fallback `git config user.name`) and `approved_at` (UTC ISO-8601) into the YAML frontmatter before target.write_text(md) — otherwise delete the "your name is on it" claim from docs/DESIGN_PARTNER_KIT.md:30 and "approved by a named human"

### [CLOSED] 14. [embarrassing] Documented telemetry opt-out `praxis config set telemetry off` does not exist, and no `config set` variant actually disables telemetry

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main config set telemetry off`
- **Why:** This exact command string appears in three places a partner will read — README's privacy table, PRIVACY_AND_SECURITY.md §3 ("Opt out entirely"), and the telemetry service's own docstring. A privacy control that errors the moment a security-minded partner tries it is the worst possible thing to be wrong in a privacy doc.
- **Fix:** docs/PRIVACY_AND_SECURITY.md:55 (also README.md:67 and telemetry_service.py:10) — replace `praxis config set telemetry off` with `export PRAXIS_TELEMETRY=0`, the only mechanism is_enabled() actually honors; drop the §3/§4 claims about ~/.praxis/telemetry.json since TelemetryService is never instantiated and the file is never written.

### [CLOSED] 15. [embarrassing] cli-studio install block (with a one-click Copy button) contains `praxis skills approve` with no argument — it errors

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main skills approve`
- **Why:** This is the public product page's copy-pasteable getting-started block. A partner clicks Copy, pastes the whole thing, and line 5 of 6 fails with a usage error — on the certification step, the one the page's own "Certify" pillar is selling.
- **Fix:** No edit needed — commit the existing working-tree change at F:/Desktop/Eldrion/cli-studio/index.html:210 (`praxis skills approve &lt;skill&gt;`) and redeploy; git HEAD (the live site) still serves the bare erroring form.

### [CLOSED] 16. [embarrassing] Draft/certified skills render doubled bullets and truncate rules mid-sentence, under a header claiming each step is quoted verbatim

- **Repro:** `cd <repo with a bulleted CONTRIBUTING.md> && PRAXIS_SKILLS_DIR=./skills praxis skills draft --docs . --repo local/md && cat skills/drafts/local-md.md`
- **Why:** This file is the deliverable the docs put in front of the partner to review and personally certify (kit step 5; cli-studio pillar 03 "A named human reviews and approves"). Asking someone to put their name on a mangled half-sentence undercuts the certification story, and bulleted/bold CONTRIBUTING files are the norm, not an edge case.
- **Fix:** In `_extract_spans` (F:/Desktop/praxis-cli/surfaces/cli/runtime/compiler/providers/conversation.py:262): sentence-split over blank-line-delimited blocks instead of `text.splitlines()` (keeps spans verbatim substrings since the embedded newline is preserved), and strip a leading `- `/`* `/`1. ` bullet marker off each span before scoring so skill_distiller.py:344 does not re-prefix `- `.

### [CLOSED] 17. [embarrassing] Banner (the first screen a partner sees) reports a hardcoded "Version: 1.0.0" that contradicts the real version

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main banner   # then: ... main version`
- **Why:** Bare `praxis` is the very first thing a design partner types. It announces a version that does not exist (1.0.0 vs the shipped 0.1.8), and a partner who runs `praxis version` thirty seconds later sees the contradiction. A product whose pitch is "only real numbers" opening with a fake version number is the worst possible first impression, and it silently breaks any "which build am I on?" support co
- **Fix:** surfaces/cli/core/console.py:37 — drop the literal line, or make the banner an f-string using `from surfaces.cli.services.update_service import current_version` → `Version: {current_version()}`.

### [CLOSED] 18. [embarrassing] Banner checklist shows `[✓] praxis push  Publish to Company Brain repo` when nothing has ever been pushed — it keys off the local brain file

- **Repro:** `cd F:/Desktop/praxis-cli && USERPROFILE=<clean-temp-home> HOME=<clean-temp-home> PRAXIS_BRAIN_DIR=/tmp/audit_brain_h1 .venv/Scripts/python.exe -m surfaces.cli.main banner`
- **Why:** The checklist asserts a network side effect that provably did not occur — the run is not even logged in. It is fabricated state, not a fabricated number, but it lies about the one step the docs call "required; this is how Praxis serves your brain." A partner reads "✓ Publish to Company Brain repo" and believes their brain is live for teammates when it never left the disk; the checklist also skips 
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/push.py:66 — write a receipt after a successful push (e.g. `(container.get_brain_dir()/".pushed").write_text(brain_hash)`), then key F:/Desktop/praxis-cli/surfaces/cli/core/console.py:81 off `(container.get_brain_dir()/".pushed").exists()` instead of reusing `is_built`.

### [CLOSED] 19. [embarrassing] Telemetry described in detail across partner docs is never wired — TelemetryService is instantiated nowhere and the file it documents is never created

- **Repro:** `cd F:/Desktop/praxis-cli && grep -rn "TelemetryService" --include=*.py surfaces/ | grep -v tests   # and: ls ~/.praxis/telemetry.json`
- **Why:** Privacy is the first question every design partner asks, and this is the page you hand them to answer it. It describes a metrics subsystem that does not run, in present tense, with a field list. The README simultaneously tells them telemetry IS uploaded while the privacy doc says it never is. Whichever a partner believes, one of your two partner-facing documents is lying to them — and the opt-out 
- **Fix:** Docs are the liars, not the code — delete the telemetry section F:/Desktop/Eldrion/public/docs/PRIVACY_AND_SECURITY.md:41-58 plus the `telemetry.json` row at :69, and change F:/Desktop/praxis-cli/README.md:67 "Uploaded?" cell from "✅ **Optional**" to "❌ **Never** (not collected)"; leave TelemetryService unwired (or, if telemetry is actually wanted, wire it AND add a `telemetry` alias in surfaces/c

### [CLOSED] 20. [embarrassing] DESIGN_PARTNER_KIT tells partners `build` prints TTFCS (time to first certified skill) — no such metric exists anywhere in the CLI

- **Repro:** `cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=/tmp/audit_brain_h1 .venv/Scripts/python.exe -m surfaces.cli.main build --docs F:/Desktop/praxis-cli --repo local/test`
- **Why:** This is one of only three metrics the kit asks partners to measure and report back, listed under "What to measure" alongside the honest line "Report the numbers you actually see." The partner will look for TTFCS, not find it, and either give up on the measurement or — worse — read the 0.5s compile duration as "time to first certified skill," which it is not (0 skills were certified in that run). T
- **Fix:** docs/DESIGN_PARTNER_KIT.md:74 (and identical copy Eldrion/public/docs/DESIGN_PARTNER_KIT.md:74) — drop "Printed by `build`." and say partners time it themselves across steps 4-5; optionally also add the `built in {elapsed:.1f}s` line to the workspace path at build.py:154 so the bare `praxis build` step 4 at least reports a duration.

### [CLOSED] 21. [embarrassing] `praxis rebuild` reports success for work it did not do, and imports unittest.mock in a production command path

- **Repro:** `cd F:/Desktop/praxis-cli && USERPROFILE=<clean-temp-home> HOME=<clean-temp-home> PRAXIS_BRAIN_DIR=/tmp/audit_brain_h1 .venv/Scripts/python.exe -m surfaces.cli.main rebuild --yes`
- **Why:** Every line of this command's output is unconditional. "Clearing index... done" prints whether or not an index service exists; "✓ Company Brain rebuilt in 0.3s" prints after scanning zero files. A partner running rebuild to fix a stale brain gets a green checkmark and an unchanged brain. The MagicMock import is also a credibility hazard if anyone reads the source during a technical eval.
- **Fix:** surfaces/cli/commands/rebuild.py:70 — call `sync(ctx=ctx, workspace=workspace, verbose=False)` directly (drop `.callback`, the MagicMock import at :68, and the `_run_sync_inline` fallback), and replace the fake "done" echoes at :47/:59 with the real `delete_index`/`delete_graph` calls or delete those two steps entirely.

### [CLOSED] 22. [embarrassing] `praxis debug policy evaluate` crashes with FileNotFoundError on any org/repo slug — the CLI's own canonical repo-name format

- **Repro:** `cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=<isolated> .venv/Scripts/python.exe -m surfaces.cli.main debug policy evaluate acme/backend
F:/Desktop/praxis-cli/surfaces/cli/runtime/policy/stores/policy`
- **Why:** `persist_results` builds `reports_dir / f"{repo_name.lower()}_report.json"`. A slug like `acme/backend` turns the filename into a nested path `reports/acme/backend_report.json` whose parent directory was never created, so `open(..., "w")` raises. Slash-containing repo names are the CLI's own default convention — `praxis build` defaults `--repo astral-sh/ruff` and auto-generates `local/<dirname>` —
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/runtime/policy/stores/policy_store.py:47,50,54 — flatten the repo name into one filename component (e.g. `stem = repo_name.lower().replace("/", "_").replace("\\", "_")`) and use it in persist_results AND load_cached_report so the cache still hits; same one-line flatten is needed in the ~14 sibling stores that interpolate `f"{repo_name.lower()}..."` into paths (ch

### [CLOSED] 23. [embarrassing] `praxis graph` mangles file paths for the same unescaped-markup reason, and hard-crashes with a raw MarkupError traceback

- **Repro:** `mkdir -p <dir>/docs && printf '# T\n\nDeploys must be gated on a green build.\n' > "<dir>/docs/[draft] spec.md"
cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=<isolated> .venv/Scripts/python.exe -m surf`
- **Why:** graph.py:55 is `console.console.print(f"  [bold cyan]{e.name}[/bold cyan] [{e.kind}]  [dim]{e.document}[/dim]")` — `e.name`, `e.kind` and `e.document` all reach Rich unescaped, and line 60 does the same for `r.type` and `other.name`. Bracketed filenames (`[draft]`, `[WIP]`, `[deprecated]`) are ordinary in real repos, so the graph will quietly show partners the wrong path for their own files with n
- **Fix:** graph.py:55 and :60 — `from rich.markup import escape` and wrap e.name/e.kind/e.document and other.name/other_id/r.type, exactly as explain.py:76-82 already does.

### [CLOSED] 24. [embarrassing] `praxis explain` prints falsified evidence quotes — it strips `__` and backticks out of the claim object before showing it in quotation marks

- **Repro:** `PRAXIS_BRAIN_DIR=<isolated> ; cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main build --docs F:/Desktop/praxis-cli --code F:/Desktop/praxis-cli --repo local/praxis-cli && .venv`
- **Why:** The entire pitch is 'verbatim, evidence-cited claims' (ADR-0001 faithfulness). This command puts text in quotation marks that is not what the evidence says, and two commands in the same CLI print different quotes for the same claim. A design partner who greps their repo for the quoted string finds nothing. Any Python-heavy repo demo (dunders are everywhere) hits it on the first `explain`.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/explain.py:14 — drop `__` from the noise regex (`_MD_NOISE = re.compile(r"\*\*|`")`) and early-return `text` unchanged when `" " not in text` (a single code identifier is the whole verbatim object, not prose to tidy); this also kills the "5 commits…" spurious ellipsis if the elif at :28 additionally requires that truncation actually happened.

### [CLOSED] 25. [embarrassing] Documented `praxis ask` examples from the CLI's own --help fail with "Missing argument 'question'"

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main ask "What policies are active?" --raw   (examples documented at F:/Desktop/praxis-cli/surfaces/cli/commands/ask.py:46-48)`
- **Why:** Copy-pasting the CLI's own documented example produces a red error box. Every flagged flag (`--live`, `--connector`, `--raw`) is unusable in the natural order a presenter types, so any live improvisation on the headline `ask` command errors on stage.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/ask.py:11 — add `context_settings={"allow_interspersed_args": True}` to `typer.Typer(name="ask", ...)` (verified fix); same one-liner applies to any other callback-group command taking both a positional and options, e.g. connect.py:18.

### [CLOSED] 26. [embarrassing] The published privacy doc's telemetry opt-out command errors — real key is `telemetry_enabled`, not `telemetry`

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main config set telemetry off   (documented at F:/Desktop/Eldrion/public/docs/PRIVACY_AND_SECURITY.md:55 and F:/Desktop/praxis-cli/`
- **Why:** This is the privacy opt-out in the document design partners read before they trust the tool with their repo. A partner who follows it gets a red error and telemetry stays on. It is also the exact class of thing a security reviewer tries first.
- **Fix:** Fix the doc string, not the CLI (validation is correct, and a docs-only fix also repairs the already-published 0.1.8 wheel with no release): replace `praxis config set telemetry off` with `praxis config set telemetry_enabled false` in F:/Desktop/Eldrion/public/docs/PRIVACY_AND_SECURITY.md:55, F:/Desktop/praxis-cli/README.md:67, and F:/Desktop/praxis-cli/surfaces/cli/services/telemetry_service.py:1

### [CLOSED] 27. [embarrassing] The documented first-run flow ends in a 0-entity brain that `praxis status` reports as "✓ Healthy" with no guidance

- **Repro:** `mkdir demo && cd demo && git init && echo '# Demo' > README.md && echo "print('hi')" > app.py && praxis init && praxis sync && praxis status  (run via: PRAXIS_BRAIN_DIR=<isolated> F:/Desktop/praxis-cl`
- **Why:** Green ticks and 'Healthy' on a brain containing zero entities and zero claims. The three-command onboarding path the docs and `praxis init` both prescribe dead-ends with nothing on screen suggesting what went wrong or what to try next. If a design partner runs this on their own repo before committing, the demo is over.
- **Fix:** surfaces/cli/commands/status.py:98 — set checks["brain"]="⚠" and print a hint when brain.manifest.knowledge_nodes==0 (e.g. "0 entities — no supported source files or rule-shaped docs found; see `praxis doctor`"), which also flips the overall status off "Healthy"; mirror the same hint at sync.py:60.

### [CLOSED] 28. [embarrassing] Three different version numbers across three commands (0.1.8 / 1.0.0 / 0.1.0)

- **Repro:** `praxis version ; praxis banner ; praxis config list`
- **Why:** "What version am I running?" is the first question a design partner asks when reporting a bug, and the CLI gives three different answers. It also makes `praxis update` impossible to reason about.
- **Fix:** surfaces/cli/core/console.py:37 — drop the hardcoded "Version: 1.0.0" from the banner literal and interpolate current_version() (from surfaces.cli.services.update_service), the same source `praxis version` uses; optionally relabel config_contract.py:6 as `config_schema_version` so it stops reading as a third product version.

### [CLOSED] 29. [embarrassing] `praxis graph` with no target renders 13 of 15 rows as "(no relationships)" and prints a duplicated edge line

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main graph   (F:/Desktop/praxis-cli/surfaces/cli/commands/graph.py:53-63)`
- **Why:** This is the command named 'Visualize the Company Brain knowledge graph'. Its default screen is a flat list where most lines literally say '(no relationships)', one edge is printed twice, and the one node with 83 connections shows 1. It reads as a graph feature that does not work, entities are shown in file order so nothing interesting is ever on screen, and `└──` is used for every child so the tre
- **Fix:** surfaces/cli/runtime/compiler/providers/source_ast.py:135 — resolve `target=bn` to the base class's entity id when that class is a known entity (keep the name only as fallback), and dedupe relationships by `.id` when assembling the artifact; that single join fix makes graph.py:56-60 collect inbound edges and print real names instead of `local/praxis-cli` twice.

### [CLOSED] 30. [embarrassing] `brain search` / `brain inspect` print a silently-capped result count as if it were the total

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main brain search praxis   (F:/Desktop/praxis-cli/surfaces/cli/commands/brain.py:54 `limit: int = 20`, printed at brain.py:107)`
- **Why:** A partner asking 'how much do you know about X' is shown 20 for every query with more than 20 hits, so the brain looks uniformly shallow, and the number is wrong in a file whose docstring promises it never is.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/brain.py:57 — return the full `hits` list (drop the `[:limit]` slice), then at brain.py:77 and brain.py:109 print the true `len(hits)` while iterating `hits[:20]` and appending a "showing 20 of N" note; pluralize as "match/matches".

### [CLOSED] 31. [embarrassing] Raw markdown leaks into `praxis explain`'s quoted evidence — list bullets and link syntax rendered verbatim

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main explain privacy`
- **Why:** 'privacy' is the topic a design partner will actually type. The single claim that comes back is unreadable markdown source, in quotes, wrapped into the left margin — while `clean_evidence` is busy stripping the `**` and backticks it should have kept.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/explain.py:25 — in clean_evidence, before flattening, unwrap links and drop leading list markers (`text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)`; `text = re.sub(r"^\s*[-*+]\s+", "", text)`), and at line 94 print the quote with a hanging indent (e.g. `console.console.print(Padding(...))` or `rich.text.Text(..., justify="left")` inside a 6-space-in

### [CLOSED] 32. [minor] Documented `praxis build --docs` (partner kit step 4, published on eldrion.in) errors out

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main build --docs`
- **Why:** It is in the published 30-minute onboarding flow that partners are handed. The same doc also claims TTFCS is "Printed by `build`" — `build` prints no such number (the workspace path prints no timing at all; the --docs path prints only "built in X.Xs").
- **Fix:** F:/Desktop/Eldrion/public/docs/DESIGN_PARTNER_KIT.md:25 (and dist/docs/DESIGN_PARTNER_KIT.md:25) — change `praxis build --docs` to `praxis build --docs .` to match step 5's own usage; CLI needs no change.

### [CLOSED] 33. [minor] `praxis connect` with no AI tool detected dead-ends at exit 0 with no next step

- **Repro:** `cd F:/Desktop/praxis-cli && HOME=<empty dir> .venv/Scripts/python.exe -m surfaces.cli.main connect`
- **Why:** Step 7 of the published 30-minute flow. If detection misses (it keys off ~/.claude.json or ~/.claude existing), the partner gets two dashes and a success exit code with no instruction — no pointer to docs/antigravity-mcp.md (which exists and covers manual config), no manual MCP entry, no "install the tool first". This is the step where the demo is supposed to pay off.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/connect.py:73 — add an else after the `any(... == "configured")` block: `elif all(r.action == "skipped" for r in results): typer.echo("  No supported AI tool found. Install Claude Code, or configure MCP manually — see docs/antigravity-mcp.md.")`

### [CLOSED] 34. [minor] `praxis build` with no repos registered still writes a sealed 0/0 artifact and says "Next: praxis push"

- **Repro:** `cd F:/Desktop/praxis-cli && PRAXIS_BRAIN_DIR=/tmp/empty .venv/Scripts/python.exe -m surfaces.cli.main build`
- **Why:** write_artifact runs before the empty check, so the warning is immediately contradicted by "Next: praxis push" — inviting the partner to publish an empty brain to the gateway. The recovery it names (`praxis sync`) is the command from finding #2 that also produces an empty brain; the correct follow-up is `praxis build`.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/build.py:154 — make the last line conditional: `console.console.print(f"\n  Next: {'praxis repo add <path>' if not repositories else 'praxis push'}\n")` (optionally also flag the brain check ⚠ in status.py when entities==0 so an empty artifact doesn't read "✓ Healthy").

### [CLOSED] 35. [minor] Rich markup swallows `[uncited]` in `praxis skills --help`

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main skills --help`
- **Why:** Visible markup bug in the help for the certification command — the sentence no longer says what it refuses, which is the governance guarantee being demoed.
- **Fix:** surfaces/cli/commands/skills.py:264 — drop the brackets: """Promote a draft to certified. Refuses any uncited step.""" (or make it a raw docstring with r"""...\[uncited]...""" if the brackets must stay).

### [CLOSED] 36. [minor] `praxis init`'s next-steps contradict every other guidance surface and contain a typo

- **Repro:** `cd <fresh git repo> && praxis init`
- **Why:** init points at `sync` (finding #2, produces an empty brain and a false Healthy), never mentions `build` or the skills/certification flow at all, and renders a four-dot placeholder. Four surfaces give four different "next step" answers on the same onboarding path — the partner has no single thread to follow.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/init.py:130 — change `praxis ask \"....\"` to `praxis ask \"...\"`; optionally change line 129 to `praxis build` so init/banner/--help/explain/graph all name the same next step.

### [CLOSED] 37. [minor] DESIGN_PARTNER_KIT documents `praxis build --docs` with no path; the option requires an argument

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main build --docs`
- **Why:** It is presented as the alternative command for compiling ADRs/docs — the exact thing a partner with a docs-heavy repo will try first. It fails instantly with a bare error and no hint that a path is needed.
- **Fix:** docs/DESIGN_PARTNER_KIT.md:25 — change the comment to `# or: praxis build --docs <path>   to compile ADRs / docs` (matching line 28 and `build.py:8`).

### [CLOSED] 38. [minor] README's `praxis graph auth` sample output does not match what the CLI prints

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main build --docs . --code . --repo local/test && .venv/Scripts/python.exe -m surfaces.cli.main graph auth`
- **Why:** README presents this as a ```text transcript of a real run right under the sentence "Everything shown is read from your sealed brain — nothing is synthesized." A sample output that the code cannot emit is exactly the kind of thing a technical design partner diffs against their own terminal.
- **Fix:** F:/Desktop/praxis-cli/README.md:78-86 — replace the hand-written sample with real captured output in the renderer's actual shape (`     └── contains → <name>`, no file path on the child row).

### [CLOSED] 39. [minor] Kit claims TTFCS is "Printed by build"; build prints no such number

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main build --docs . --repo local/test`
- **Why:** The kit asks partners to report TTFCS as one of three headline metrics and tells them the tool prints it. It doesn't — so whatever number they report will be the compile time mislabelled, or they will conclude the metric is vapor.
- **Fix:** docs/DESIGN_PARTNER_KIT.md:75 — replace "Printed by `build`." with "Time it yourself across the build → draft → approve → rebuild sequence above; `build --docs` prints only its own compile elapsed."

### [CLOSED] 40. [minor] `praxis skills approve --help` renders "Refuses any  step." — Rich eats the `[uncited]` token as markup

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main skills --help`
- **Why:** It is the help text for the certification command, shown whenever anyone runs `praxis skills --help` during a demo. The one guarantee it is meant to state (uncited steps are refused) is the exact word that disappears.
- **Fix:** surfaces/cli/commands/skills.py:264 — reword the docstring to avoid Rich markup entirely: """Promote a draft to certified. Refuses any uncited step.""" (escaping as \[uncited] also works but the reword is the smaller, renderer-independent fix).

### [CLOSED] 41. [minor] `praxis doctor --fix` finishes by telling you to run `praxis doctor --fix`

- **Repro:** `cd <any dir> && .venv/Scripts/python.exe -m surfaces.cli.main doctor --fix`
- **Why:** README §4 and the kit both point at doctor as the "if a step fails" escape hatch. Sending the partner back into the same command with no new information is a visible dead-end in the recovery path.
- **Fix:** surfaces/cli/commands/doctor.py:91,94 — append the trailer only when `not fix`; when `fix` is set, print the already-computed hints instead: `for r in results: if r.fix and r.status != CheckStatus.PASS: typer.echo(f"  -> {r.name}: {r.fix}")`

### [CLOSED] 42. [minor] Retrieval "scores" surfaced by `praxis debug retrieve serve` are hardcoded provider constants, and the vector index is a self-described mock

- **Repro:** `F:/Desktop/praxis-cli/surfaces/cli/runtime/index/providers/vector.py:41-66`
- **Why:** A 4-decimal relevance score computed from five hardcoded literals reads as a measurement of semantic match; it is a weight lookup over substring hits, and the vector leg is a hash-derived constant vector by its own comment. It sits under `praxis debug`, so it is not on the primary demo path — but `debug retrieve explain` also prints "Providers Used / Retrieval Time / Ranking Time", and any partner
- **Fix:** surfaces/cli/runtime/retrieval/ranker.py:11-15 — drop the dead `"vector": 0.30` entry and give its weight to keyword (`"keyword": 0.60`) so 30% of every score isn't silently zero; the mock vector tier is self-labeled "mock-local" and returns 0 results for any real query.

### [CLOSED] 43. [minor] `praxis skills approve --help` renders "Refuses any  step." — Rich swallows the `[uncited]` token

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main skills approve --help   (F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:264)`
- **Why:** The deleted word is the governance guarantee — the whole moat claim is that certification refuses uncited steps — and it is missing from the help text of the command that does the certifying. It reads as a half-written sentence in the one place a partner looks to understand approval semantics.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/commands/skills.py:264 — drop the brackets: """Promote a draft to certified. Refuses any uncited step.""" (or escape as \\[uncited]); login.py:31 needs no fix, it is hidden=True and never rendered.

### [CLOSED] 44. [minor] Long paths are chopped mid-word across lines in `repo list`, `repo show`, and `brain export`

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main repo list  (also `repo show <name>`, `brain export`); COLUMNS=100`
- **Why:** The output the partner is meant to copy (a written artifact path) is broken across a line boundary and can't be double-clicked or copied cleanly. Any real customer with a deep monorepo path or a normal-width terminal sees this on `repo list`, which is step two of onboarding.
- **Fix:** F:/Desktop/praxis-cli/surfaces/cli/core/console.py:20 — `self.console = Console(theme=theme, color_system="auto", soft_wrap=True)` (verified: rich 15.0.0 accepts `soft_wrap` on the constructor; with it the `Path:` line emits intact as one logical line and the terminal, not Rich, does the folding — fixes repo list/show, brain export, and explain in one line; do the same on `error_console` at :21).

### [CLOSED] 45. [minor] `praxis doctor` prints raw Python list reprs in user-facing diagnostics

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main doctor`
- **Why:** Python list syntax with quotes leaking into a diagnostics screen looks like a debug print, and the same data is formatted two different ways two commands apart.
- **Fix:** surfaces/cli/runtime/diagnostics/checks.py:119-120 and :127 — join instead of interpolating the list: f"Available: {', '.join(live or ['local','mcp'])}. Dry-run only (no API key): {', '.join(dry_only)}" and f"Connectors available: {', '.join(ids)}" (matches the ", " format `praxis status` already uses).

### [CLOSED] 46. [minor] `praxis init` next-steps block prints `praxis ask "...."` with four dots

- **Repro:** `cd F:/Desktop/praxis-cli && .venv/Scripts/python.exe -m surfaces.cli.main init   (F:/Desktop/praxis-cli/surfaces/cli/commands/init.py:130)`
- **Why:** This is the very first screen of the onboarding demo and it is the block the presenter reads aloud. A stray fourth dot and a misaligned column in the three lines that define the product's happy path.
- **Fix:** init.py:130 -> typer.echo("    praxis ask \"...\" — ask a question")  (3 dots + single space realigns the dash to col 17); optional same-file init.py:115 -> f"Registered {n} {'repository' if n == 1 else 'repositories'} to workspace '{active_ws}':"
