# ADR-0031 — Bots: named teammates with a job, a memory, routines, hand-offs, and an approval gate

## Status

**Proposed** (2026-09-26). Extends ADR-0030 (a run is a headless Claude Code session on a
fresh branch). The first slice lands in the same commit (`src/praxis/brain/bots.py`,
the `bots`/`routines`/`approve` endpoints of `praxis bot ui`, and the surface).
Flipping to Accepted is a founder act.

## Context

The founder's reference is **xAI's Grok Bot** (`https://x.ai/bot`, read 2026-09-26), whose
tagline was the founder's own brief verbatim: *"AI teammates you can give real work to.
Bots can sign in to your tools, use them just like you do, and come back with finished
work."* Its surface, function by function: a roster of **named bots each with a job**
(Sales Outbound, Chief of Staff, …); **a thread per bot**; a **live feed of tool actions**
(*"✓ Salesforce → list pulled · 52 accounts"*); *"Checking what's connected … Sign in to
Salesforce"* — the human signs in once, the bot reuses it; **nothing goes out until the
human has looked** (Draft badges, *"The top 10 look good. Send it."*); *"Run this every
week"* → **routines**; *"Noted for next time"* → **per-bot memory** that grows; bots in one
thread **hand work to each other**; teach-by-demonstration; one shared persistent computer.

ADR-0030 gave us the run. This ADR gives the run an identity, a memory, a schedule, a
successor, and a gate — without a second agent runtime.

## Decision

1. **A bot is a file, not a process.** `<brain>/../bots/<slug>.json`: `name`, `job`,
   `profiles` (ADR-0030 tool profiles — *this* is "signs in to your tools": the bot gets
   exactly the connected tools the founder hands it), `memory` (bullets), `color`. A run
   for a bot is an ADR-0030 run whose brief begins *"You are <name> — <job>"* and *"What
   you noted before"*. Three bots are seeded so the roster is never empty: Chief of
   Staff, Engineer, Researcher.

2. **The feed is the run's own tool calls.** `claude -p --output-format stream-json`
   yields every `tool_use` and `tool_result`; the harness turns each into one event
   (`tool`, one-line summary, ok/failed) and the surface renders them as they happen.
   No narration is generated; the feed *is* the trace.

3. **Memory is what the bot wrote down, read back.** House rules ask every run to end
   with `## Noted for next time`. The harness appends those bullets to the bot's file
   (deduped, capped at 50) and shows *"Updated memory for <bot>"*. The next brief carries
   them. Nothing is inferred; a bot remembers only what it said it learned.

4. **Hand-offs are lines in the report.** `## Hand-offs` with `- @<bot>: <task>` starts a
   run for that bot, at most two hops deep, with the source recorded. A bot works one
   task at a time; different bots work in parallel (each in its own worktree).

5. **Routines are stored, and run while the daemon runs.** `<brain>/../routines.json`:
   `bot`, `task`, `every` (hourly | daily | weekly), `next_at`. `praxis bot ui` (and
   `watch`) tick every 30 s and start due runs. There is no cloud computer: the
   founder's machine is the computer, and routines run when it is on. Said plainly in
   the surface.

6. **The approval gate is the push.** A run that ends with commits is *in review*:
   the branch exists locally, nothing has left the machine. **Approve** pushes and opens
   the PR (the ADR-0030 `--reply` step, as a button); **Discard** removes the worktree
   and branch. This is Grok Bot's *"nothing goes out until you've had a look"* with the
   same mechanism ADR-0030 already had.

7. **"What's connected" is read, never fixed by a bot.** The surface lists the MCP
   servers from `claude mcp list` with their state (connected / needs authentication /
   failed) and whether `GITHUB_TOKEN` is set. Anything that needs a sign-in says so and
   waits for the human. Bots never enter credentials (ADR-0030 §6).

## What does not change

- ADR-0001/0006: the brief's brain context is served claims, verbatim and cited; the
  run is local; only an approved push leaves the machine.
- ADR-0030's guardrails: budget and time caps, `git push` denied on every run's command
  line, one record per run in `teammate_runs.jsonl` (now with `bot` and `events`).

## Consequences

- One person can keep several named bots working in parallel from one page, approve
  what ships, and have each bot get slightly better at *this* team's work every run.
- **Not built, said plainly:** a bot that runs while the machine is off; any cross-machine
  sharing of bots. (Teach-by-demonstration: see the amendment below.) Threads are kept
  in the founder's browser; run records outlive the daemon, thread prose does not.

## Enforcement points

- `tests/test_bots.py`: seeds, persistence, `## Noted for next time` → memory (deduped,
  capped), `## Hand-offs` parsing, routine due/bump.
- `tests/test_teammate.py`: stream-json events become feed entries; the deny list and
  budget cap are unchanged on the streaming path.
- `tests/test_ui_server.py`: approve is a POST behind the `X-Praxis` header; a run with
  commits lands in `review`, never `shipped`, without it.

## Amendment (2026-09-26) — teach by watching

8. **A bot watches the founder's own Claude Code sessions.** Every session is already a
   transcript (`~/.claude/projects/<project>/<session>.jsonl`). *Watch* records a start
   time; the founder does the workflow once in a `claude` session; *Stop* reads only what
   was written inside that window — the founder's prompts and the tool calls that did the
   work — and distills them into numbered steps (`src/praxis/brain/watch.py`). Looking-around
   calls (reads, greps, `ls`, `git status`) are dropped; sidechains and bot runs are never a
   source. **No model infers anything: the playbook is what the founder did.** The founder
   edits the steps, then they become a routine (§5). A past session can be picked the same
   way. Nothing leaves the machine.

Enforcement: `tests/test_watch.py` — prompts and working calls become steps, noise does not;
bot-run sessions are excluded; a watch window keeps only entries inside it.
