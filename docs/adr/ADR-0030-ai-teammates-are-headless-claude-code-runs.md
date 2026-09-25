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
   the founder's machine. We do not write an agent loop, a tool registry, a planner,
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

4. **Finished work is a PR a named human merges.** Only with an explicit `--reply`
   does the harness push the branch, open the PR (body = the run's own report +
   cost + session id), and answer the thread with the link. Certification is the
   merge — GitHub already records who approved. No new certification mechanism.

5. **Money and time are capped at the boundary.** `--max-budget-usd` and a wall-clock
   timeout are passed to / enforced around the process, defaulting low. A timed-out or
   errored run is a *reported failure*, never a silent one.

6. **Sign-in is the human's, once.** Bots never enter credentials. The teammate
   inherits what the human already signed into on this machine: `GITHUB_TOKEN` /
   `gh auth`, the configured MCP servers, the logged-in browser. This is the same
   posture as `SLACK_TOKEN`-from-env (S-K4) and ADR-0007's per-user identity.

7. **Every run is recorded.** One JSON line per run in `<brain>/../teammate_runs.jsonl`
   (task, source thread, branch, session id, turns, cost, commits, outcome, permission
   denials) — the same idiom as `skill_reads.jsonl` (S-M1). Accountability is a record
   a person can read, not an event nothing consumes.

## What does not change

- ADR-0001 faithfulness: the brief's claims are the served `get_context` claims —
  verbatim objects, permalinks — nothing is generated. The run's *code* is reviewed by
  a human like any PR; the brain never vouches for it.
- ADR-0006 residency: compile stays local; the run is local; only a pushed branch
  leaves the machine, and only on `--reply`.
- ADR-0029's session objects are untouched. They can be wired to *observe* runs later;
  nothing here depends on them.

## Consequences

- One person can hand a task to a thread and get a reviewable branch back without
  opening a terminal. That is the whole product in one loop.
- The harness is ~200 lines of stdlib. Everything hard (tools, permissions, MCP,
  hooks) is Claude Code's, which is the point of paying for the subscription.
- **Known limits, deliberately not closed here:** one run at a time (a queue when two
  people tag it in the same minute); GitHub only (Slack has no events endpoint in our
  connector); the task's test command must be allow-listed per repo (`--allow`) because
  headless runs cannot prompt; the `claude` CLI must be logged in (`claude auth login`),
  which on 2026-09-25 it was not.

## Enforcement points

- `tests/test_teammate.py`: the brief carries task + cited context + house rules;
  a run gets a fresh worktree on a fresh branch; `git push` is disallowed on every
  run's command line; a timeout is a failure result, not a hang; every run appends a
  record.
- `tests/test_bot.py`: `do:` mentions are distinguished from questions.
