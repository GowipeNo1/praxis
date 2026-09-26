# ADR-0030 — AI teammates are headless Claude Code runs, dispatched from a thread, finished as a branch a human merges

## Status

**Proposed** (2026-09-25). The first slice of code lands behind it in the same commit
(`src/praxis/brain/teammate.py`, `praxis bot do` / `@praxis do:`). Flipping to Accepted
is a founder act, per the S-IN1b precedent.

## Context

The founder's stated end state (2026-09-25): *"AI teammates you can give real work to.
Bots sign in to your tools, use them like you do, and come back with finished work.
One person and a Claude subscription runs the entire startup."*

A survey of both donors and this repo (recorded in `SHARED_TASK_NOTES.md`, same date)
found **no working teammate anywhere**: eldrion-os's `gateway_execute_task` logs and
gates but runs no agent; its runtime pipeline falls back to a `MockAgent`; the
multiplayer `steer` / `handoff` / `approve` calls (ADR-0029) append events that nothing
reads; the only real agent runner is a benchmark adapter that shells out to
`claude --print … --output-format json`. What *does* exist and works: the `@praxis`
mention bot (front door), `get_context(task)` (cited brain context, no LLM), the
certification transparency log + quorum (ADR-0023/24), and `gh`/`GITHUB_TOKEN` sign-in.

## Decision

1. **The engine is Claude Code itself, headless.** A teammate run is
   `claude -p` fed a brief on stdin, executed on the founder's own subscription, on
   the founder's machine — the process is local, the model is Anthropic's (amendment
   A1). We do not write an agent loop, a tool registry, a planner,
   or a worker pool. Claude Code already has tools, MCP, hooks, and a permission model;
   the harness only decides *what to hand it, where, with what limits, and what to keep*.

2. **Work arrives as a thread mention and leaves as a branch.** `@praxis do: <task>`
   in a GitHub issue/PR comment (or `praxis bot do "<task>"` from the CLI) becomes one
   run in a **fresh git worktree on its own branch**. The run may edit and commit there
   and nowhere else. **The run never pushes** — `Bash(git push*)` is disallowed at the
   CLI boundary, not by prompt — and never opens PRs.

3. **The brief is the brain's context, cited.** Every run's stdin is: the task, the
   `get_context(task)` projection (rules, decisions, files — each line with its evidence
   permalink), and a fixed house-rules block. The brain is context, not a gate: a task
   with no matching claims still runs, and the brief says so.

4. **Finished work is a PR a named human merges.** Only an explicit human approval
   pushes the branch and opens the PR (body = the run's own report + cost + session
   id) — since amendment A2 that is Approve in `praxis bot ui` for a run the UI started,
   or the founder's own `git push` for a `praxis bot do` / `watch` run; never `--reply`.
   Certification is the merge — GitHub already records who approved. No new
   certification mechanism.

5. **Money and time are capped at the boundary.** `--max-budget-usd` and a wall-clock
   timeout are passed to / enforced around the process, defaulting low. A timed-out or
   errored run is a *reported failure*, never a silent one.

6. **Sign-in is the human's, once.** Bots never enter credentials. The teammate
   inherits what the human already signed into on this machine, as far as its tool
   profile allows (amendment A4: read-only MCP servers; never the logged-in browser,
   never the founder's tokens — A1). This is the same
   posture as `SLACK_TOKEN`-from-env (S-K4) and ADR-0007's per-user identity.

7. **Every run is recorded.** One JSON line per run in `<brain>/../teammate_runs.jsonl`
   (task, source thread, branch, session id, turns, cost, commits, outcome, permission
   denials) — the same idiom as `skill_reads.jsonl` (S-M1). Accountability is a record
   a person can read, not an event nothing consumes.

## What does not change

- ADR-0001 faithfulness: the brief's claims are the served `get_context` claims —
  verbatim objects, permalinks — nothing is generated. The run's *code* is reviewed by
  a human like any PR; the brain never vouches for it.
- ADR-0006 residency: compile stays local. **The run is not fully local:** its brief
  and everything it reads go to Anthropic (amendment A1). Only an approved push
  reaches GitHub.
- ADR-0029's session objects are untouched. They can be wired to *observe* runs later;
  nothing here depends on them.

## Consequences

- One person can hand a task to a thread and get a reviewable branch back without
  opening a terminal. That is the whole product in one loop.
- The harness is a few hundred lines of stdlib. Everything hard (tools, permissions, MCP,
  hooks) is Claude Code's, which is the point of paying for the subscription.
- **Known limits, deliberately not closed here:** `praxis bot watch` runs mentions one
  at a time (the UI runs different bots in parallel, capped — ADR-0031 amendment B4);
  GitHub only (Slack has no events endpoint in our
  connector); the task's test command must be allow-listed per repo (`--allow`) because
  headless runs cannot prompt; the `claude` CLI must be logged in (`claude auth login`),
  which on 2026-09-25 it was not.

## Enforcement points

- `tests/test_teammate.py`: the brief carries task + cited context + house rules;
  a run gets a fresh worktree on a fresh branch; `git push` is disallowed on every
  run's command line; a timeout is a failure result, not a hang; every run appends a
  record.
- `tests/test_bot.py`: `do:` mentions are distinguished from questions.

## Amendment (2026-09-26) — hardening after verification

An adversarial review of the first slice confirmed 104 findings. These decisions came
out of it; each is enforced in code and tests (see *Enforcement* below).

A1. **A run sends data to Anthropic, so teammates are for the founder's own data.**
    `claude -p` is a third-party LLM call. The brief (the task, the `get_context` claims
    of whatever brain `PRAXIS_BRAIN_DIR` points at, the bot's memory), every file the run
    reads, every command's output and, with the `web` profile, its URLs and search
    queries go to Anthropic under the founder's subscription. The original text said
    "the run is local"; the process and the worktree are local, the model is not.
    - **Never run a teammate over a partner brain or a partner repo.** CLAUDE.md's
      partner-data rule (no private partner data to any third-party LLM API) covers
      teammates exactly as it covers Gemini. Nothing detects partner data
      automatically; the rule is the founder's, written here and in CLAUDE.md.
    - `run_task(..., brain_context=False)` puts *"Team context: withheld for this run"*
      in the brief instead of the brain's claims, for a repo that is fine to send when
      the brain is not. It is a Python option only: no `praxis bot` flag or UI switch
      sets it yet.
    - The `claude` child's environment drops `GITHUB_TOKEN`, `GH_TOKEN`,
      `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` and every `*_TOKEN` / `*_SECRET` /
      `*_API_KEY`, so a run cannot read or echo the founder's keys. `claude` and `git`
      resolve to absolute paths with the current directory excluded, so a repo cannot
      plant its own `claude.exe`.
    - Public copy: *"nothing left this machine"* is said only on `ask` answers that made
      no remote call (brain lookup, optional loopback-only Ollama). A `do` reply says
      Claude Code was used.

A2. **The watch path never pushes; Approve is the only push praxis makes.**
    `praxis bot watch --reply` posts the run's report and says the branch is waiting
    locally for review by the maintainer. It never pushes and never opens a PR (§4
    amended). A watch-started run is not in `praxis bot ui`, which lists only the runs
    it started (its own `runs.json`), so it is reviewed with git: when the run
    committed, stderr prints `git -C <worktree> log --stat` and the push command for the
    founder to run by hand, and an unwanted run is cleaned up with
    `git worktree remove --force <worktree>` then `git branch -D <branch>`.
    A mention counts only when `@praxis` starts a line (at most three spaces of indent)
    outside a `>` quote and a fenced code block, and the handle is not followed by a word
    character, `.` or `-`; a mid-sentence `thanks! @praxis do: x` is ignored. A Bot
    author never counts. `ask` answers only OWNER / MEMBER /
    COLLABORATOR (or `--allow-author` logins); `do:` runs only for OWNER or
    `--allow-author` logins, and only when `--allow-tasks` is given. Everyone else is
    skipped with a line on stderr. Reason: a `do:` from a stranger on a public repo
    would spend the founder's money and send the founder's files to Anthropic on
    someone else's word. The watcher keeps one state file per repo, written
    atomically, saves `seen` after each mention, takes its `since` cursor from before
    the fetch, reads every page, and logs and continues past one bad comment or
    network error.

A3. **Approve never publishes more than the run.** `push_and_open_pr` first fetches
    `origin/<base>`. If the run's base commit is not on it, pushing the run branch would
    publish the founder's own unpushed local commits too, so it refuses with the count
    unless the founder approves with force. If the push succeeds and the PR call fails,
    the error says the branch *is* on origin (`PUSHED_NO_PR:`) and the run stays in
    review with no PR link: a half-published state is reported, never hidden.

A4. **Tool profiles are read-only by default and deny by name.** `mcp` no longer means
    every connected server. It allows a read-only allowlist of documentation, search
    and reasoning servers (context7, exa, sequential-thinking, graft, AWS knowledge; the
    list lives next to `PROFILES` in `teammate.py`). Every other connected server is
    denied explicitly, not merely left out. Browser-driving servers (playwright,
    chrome-devtools, claude-in-chrome, computer-use) and anything that can publish,
    write or delete are never allowed by `mcp` or `ecc`. `ecc` = Skill + Agent +
    TodoWrite + the `mcp` allowlist. This withdraws §6's *"the logged-in browser"*: a
    headless run driving the founder's signed-in browser is exactly the unreviewed
    action the approval gate exists to stop. `NEVER_ALLOWED` also denies edits and
    writes to `.git/**`, `.claude/settings*.json` and `.github/workflows/**`, and every
    form of push (`git -C x push`, `rtk git push`, `gh api …`).

A5. **The harness's own commit runs with hooks disabled.** The leftover commit runs as
    `git -c core.hooksPath=<an empty temp dir> commit`. Hooks reachable from a worktree
    are files the bot could have written; running them would execute bot-authored code
    outside Claude Code's permission model, with the harness's privileges.

A6. **Cancel, and failures that say what happened.** A `cancel` event kills the whole
    process tree (Windows `taskkill /T /F`, POSIX process group), because `claude`
    spawns node and MCP servers that outlive a plain kill. `RunResult.error_kind` names
    the failure: `timeout`, `cancelled`, `usage_limit`, `budget`, `harness`,
    `claude_error`; `base_sha` records what the run branched from. `run_task` never
    raises once the worktree exists: a git error after the run becomes report text plus
    `harness`, and the run is always recorded. `remove_worktree` (Discard) returns
    whether both the worktree and the branch were removed, and the surface says so if
    not.

A7. **The brain never ingests a worktree.** Teammate worktrees live under the repo's
    `.claude/worktrees/`. `praxis build --docs` now skips every nested git checkout
    (a `.git` file or folder below the root: teammate and Claude Code worktrees, clones,
    submodules), so an unreviewed branch never comes back as a cited "certified rule"
    in the next brief or a public reply, and never enters the attestation digest set.
    `praxis build --code` (`code_archaeology`) has the same walk and is not fixed in
    this slice.

Enforcement: `tests/test_teammate.py` (env scrub, cancel, `error_kind`, `brain_context`,
push refusal and `PUSHED_NO_PR:`, `remove_worktree`, profile allow/deny lists, the
hooks-disabled commit), `tests/test_bot.py` (mention rules, author policy, no push on
the watch path, footers), `tests/test_local_docs_faithfulness.py` (nested checkouts are
not ingested or digested).
