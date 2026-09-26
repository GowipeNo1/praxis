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

4. **Hand-offs are lines in the report.** `## Hand-offs` with `- @<bot>: <task>` proposes
   a run for that bot, at most two hops deep, with the source recorded; the founder
   starts it (amendment B1). A bot works one
   task at a time; different bots work in parallel (each in its own worktree).

5. **Routines are stored, and run while the daemon runs.** `<brain>/../routines.json`:
   `bot`, `task`, `every` (hourly | daily | weekly), `next_at`. `praxis bot ui` ticks
   every 30 s and starts due runs; `praxis bot watch` does not run routines. There is no cloud computer: the
   founder's machine is the computer, and routines run when it is on. Said plainly in
   the surface.

6. **The approval gate is the push.** A run that ends with commits is *in review*:
   the branch exists locally and nothing has reached GitHub (the run itself already
   went to Anthropic — ADR-0030 amendment A1). **Approve** pushes and opens the PR for
   a bot that ships code, or keeps the work local for one that does not (amendment
   B2); **Discard** removes the worktree and branch. This is Grok Bot's *"nothing goes out until you've had a look"* with the
   same mechanism ADR-0030 already had.

7. **"What's connected" is read, never fixed by a bot.** The surface lists the MCP
   servers from `claude mcp list` with their state (connected / needs authentication /
   failed) and whether `GITHUB_TOKEN` is set. Anything that needs a sign-in says so and
   waits for the human. Bots never enter credentials (ADR-0030 §6).

## What does not change

- ADR-0001/0006: the brief's brain context is served claims, verbatim and cited. The
  run's process is local, its model is Anthropic's (ADR-0030 amendment A1); only an
  approved push reaches GitHub.
- ADR-0030's guardrails: budget and time caps, `git push` denied on every run's command
  line, one record per run in `teammate_runs.jsonl` (now with `bot` and `events`).

## Consequences

- One person can keep several named bots working in parallel from one page, approve
  what ships, and have each bot get slightly better at *this* team's work every run.
- **Not built, said plainly:** a bot that runs while the machine is off; any cross-machine
  sharing of bots. (Teach-by-demonstration: see the amendment below.) Thread prose is
  kept in the founder's browser; the run list itself survives a restart (amendment B6).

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
   way. Watching and distilling make no remote call; the playbook goes to Anthropic only
   as a routine's brief when it runs (ADR-0030 amendment A1).

Enforcement: `tests/test_watch.py` — prompts and working calls become steps, noise does not;
bot-run sessions are excluded; a watch window keeps only entries inside it.

## Amendment (2026-09-26) — hardening after verification

The same review as ADR-0030's amendment. Decisions, each enforced in code and tests:

B1. **Hand-offs are proposals, never auto-started.** A `## Hand-offs` line becomes a run
    with status `proposed` and `proposed_by` = the source run. The founder **Starts** it
    (it queues) or **Dismisses** it. Proposals are deduped by (bot, task), capped at 3
    per run, made only to bots that exist, and still at most two hops deep. Reason: on
    2026-09-25 the Engineer's report handed work to the Researcher, which started on its
    own and spent 30 turns and $2.64 that nobody asked for.

B2. **Ships vs keeps.** A bot has `ships` (true for Product & Engineering templates,
    false otherwise; seed bots follow their template). Approve on a shipping bot runs
    `gate_cmd` in the worktree (if set), then pushes and opens the PR → `shipped`.
    Approve on a non-shipping bot (sales, finance, support, …) → `kept`: no push, the
    worktree stays for the founder to use. A sales draft or an account-health report is
    not a PR to the product repo; pushing it would publish private notes.

B3. **Gate command.** `praxis bot ui --gate "<cmd>"` runs the founder's own check in the
    worktree before any push; a failure blocks Approve and shows its output. ADR-0030
    A3's refusals (unpushed base commits, `PUSHED_NO_PR:`) apply on top.

B4. **Money and parallelism are capped per day, not only per run.** `--daily-cap`
    (default $20): a run does not start when today's spend is at or over the cap (it
    fails with `daily_cap`, no `claude` process is started). `--max-concurrent`
    (default 2): further runs wait in the queue. `GET /api/spend` shows today's spend,
    per bot, against the cap. The per-run `--budget` is unchanged.

B5. **Cancel and statuses.** A queued or running run can be cancelled (the whole process
    tree is killed, ADR-0030 A6). Statuses: proposed, queued, running, review, done,
    failed, cancelled, interrupted, shipped, kept, discarded, dismissed. Discard is
    allowed from review, done, failed, cancelled, interrupted and kept, and says so when
    the worktree or branch could not be removed. Deleting a bot cancels its queued and
    proposed runs and removes its routines.

B6. **Runs persist.** The run list is written atomically to `<state_dir>/runs.json`
    (feed events trimmed to the last 200 per run). Runs that were queued or running when
    the daemon stopped load as `interrupted`; their worktrees stay for review or
    Discard.

B7. **Routines fire once, and back off.** Only `praxis bot ui` ticks routines (§5
    corrected). A routine is bumped *before* its run starts, so a failure to start never
    re-fires it every tick. A routine overdue by many periods fires once and is
    rescheduled from now, with no catch-up storm. A run that stops on the Claude usage
    limit retries the routine in 1 hour instead of a full period. Teach with *run now*
    validates everything before it saves the routine.

B8. **Stores do not lose memory.** Bot and routine files are written atomically (temp
    file + replace) under a lock. A corrupt file is moved aside to `<name>.corrupt` and
    reported, never read as empty; an empty read followed by a save would wipe every
    bot's memory. Two bot names that map to the same file are refused. A memory note can
    be forgotten (`POST /api/bots/<slug>/forget`), and learning reports only the notes
    it actually kept.

B9. **The local server only talks to the founder's own browser tab.** Every request
    needs a `Host` of exactly `127.0.0.1:<port>`, `localhost:<port>` or `[::1]:<port>`
    (DNS rebinding). A POST with an `Origin` must come from that same loopback origin,
    and still needs `X-Praxis: 1` (cross-site requests from any open web page).
    Responses forbid framing (`X-Frame-Options: DENY`, `frame-ancestors 'none'`), so the
    Approve button cannot be clickjacked. Bodies over 1 MB are refused. On Windows the
    server refuses to share its port and fails loudly if it is taken, so a second
    process cannot receive the founder's requests.

B10. **Teach-by-watching (§8) never learns from a bot, and never keeps a secret.**
     Sessions whose working directory is a teammate worktree (`/.claude/worktrees/praxis-`)
     are excluded, so a bot never distills another bot's run. Secrets in playbook steps
     are redacted with the connectors' `redact` before they can become a routine task,
     because a routine task goes into a brief, and a brief goes to Anthropic.

Enforcement: `tests/test_bots.py` (ships, slug collision, atomic and corrupt-file
handling, forget, routine bump/delay/no-storm/remove-for-bot), `tests/test_ui_server.py`
(host and origin guard, frame headers, body limit, proposals, start/dismiss/cancel,
ships vs kept, gate, `PUSHED_NO_PR:`, daily cap, concurrency, persisted and interrupted
runs, spend), `tests/test_watch.py` (cwd exclusion, redaction).
