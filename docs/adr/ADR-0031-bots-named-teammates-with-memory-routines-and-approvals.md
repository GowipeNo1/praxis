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
- ADR-0030's guardrails: a soft budget and a hard time cap, `git push` denied on every
  run's command line, one record per run in `teammate_runs.jsonl` (now with `bot` and `events`).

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

B2. **Ships vs keeps.** A bot has `ships`, false unless a catalog template or the founder
    turns it on: Product & Engineering templates ship; every other template, and every
    custom bot, keeps. A bot file written before the flag existed takes its template's
    value, matched by the bot's name, so the seeded and hired bots behave as before; one
    whose name matches no template does not ship. The founder turns shipping on with
    `ships: true` on `POST /api/bots`. A run started for no bot is a plain ADR-0030 task
    and ships. Approve on a shipping bot runs the gate (B3) in
    the worktree, then pushes and opens the PR → `shipped`.
    Approve on a non-shipping bot (sales, finance, support, …) → `kept`: no push, the
    worktree stays for the founder to use. A sales draft or an account-health report is
    not a PR to the product repo; pushing it would publish private notes.

B3. **Gate command.** `praxis bot ui --gate "<cmd>"` runs the founder's own check in the
    worktree before any push; a failure blocks Approve and shows its output. Without
    `--gate`, a repo that carries the faithfulness suite is gated on it (ADR-0030 A8);
    `--gate ""` turns that off. ADR-0030
    A3's refusals (unpushed base commits, `PUSHED_NO_PR:`) apply on top.

B4. **Money and parallelism are capped per day, not only per run.** `--daily-cap`
    (default $20): a run does not start when today's spend is at or over the cap (it
    fails with `daily_cap`, no `claude` process is started). The cap stops new runs, not
    running ones, and the per-run `--budget` is soft (ADR-0030 §5), so a day can end
    somewhat over it. `--max-concurrent` (default 2): further runs wait in the queue.
    Today's spend is read from `<state_dir>/spend.jsonl`, one line appended when a run
    settles: its cost, or its budget when the cost is unknown (claude was stopped before
    it reported one). The ledger is never pruned, so dropping old runs from `runs.json`
    (B6) or moving a corrupt one aside never lowers today's total. Runs from
    `praxis bot do` / `watch` are another process and are not counted. `GET /api/spend`
    shows today's spend, per bot, against the cap, with the concurrency limit, the
    running count, `routines_paused` and `paused_until` (B13).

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
    limit retries the routine in 1 hour instead of a full period. A routine whose last
    run is still queued or running skips that period (rescheduled, and the skip logged)
    instead of queueing a second paid copy, and routines start only into free slots.
    Teach with *run now* validates everything before it saves the routine.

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
     Sessions whose working directory is a harness worktree are excluded, so a bot never
     distills another bot's run. `watch.BOT_WORKTREE_RE` matches only the harness's own
     naming (`/.claude/worktrees/praxis-<slug>-<YYYYMMDD>-<HHMMSS>[-<hex6>]`, on the cwd
     with forward slashes, lowercased), so the founder's own Claude Code worktrees, even
     one named `praxis-…`, are still offered. Excluded sessions are dropped before the
     list is cut to its limit, so a busy day of bot runs never hides the founder's
     sessions. Secrets in playbook steps
     are redacted with the connectors' `redact` before they can become a routine task,
     because a routine task goes into a brief, and a brief goes to Anthropic.

B11. **Web bots read text anyone can write: the prompt-injection threat model.** A bot
     with `web` or `scrape` reads pages, and a page (a prospect's site, a competitor's
     changelog, a public profile, a search result) can carry instructions the model may
     follow. Several catalog bots have web tools and a weekly or daily routine, so they
     run with nobody watching the feed (Sales Outbound, Growth & SEO, Competitive Intel,
     Talent Scout, …). What such a page could want, and what stands in its way:
     - **Private files, out through a URL.** Committed `accounts/`, `finance/`,
       `support/`, `hiring/`, `customers/`, `secrets/` or `.env` files, sent as a
       WebFetch or scrape URL or a search query. For a run with `web` or `scrape`,
       `teammate.PRIVATE_PATHS` denies Read, Glob and Grep on `accounts/**`,
       `finance/**`, `support/**`, `hiring/**`, `customers/**`, `secrets/**`, `.env*`
       and `**/.env*`, and denies every git command it would otherwise be allowed
       (`git log -p` and `git diff --no-index` print any file; the harness commits the
       run's work). The catalog gives no web tools to the bots whose routine reads one of
       those folders or needs git (`tests/test_bots.py` checks it against
       `PRIVATE_PATHS`). Such a run also runs no code it could have written, which no
       Read deny would cover. Every run inherits the allow rules of the founder's and the
       project's settings, and this repo's tracked `.claude/settings.json` allows
       `Bash(node dist/cli.js:*)`, a file any run can write, while its hooks run
       `.claude/helpers/*.cjs`, files any run can write. So for a web or scrape run each
       inherited Bash or PowerShell allow (`settings.json`, `settings.local.json`) that
       is not one of the run's own is denied back and no hook runs
       (`teammate._egress_settings`, passed as `--settings`; managed policy settings are
       not read), and its `scrape` rule names the running python by absolute path with
       `-P`, so a `praxis/` the run wrote is never imported in its place. Its brief leaves
       out every claim cited from a `PRIVATE_PATHS` file (a claim's object is a verbatim
       line of its evidence). That closes the direct reads, not every read: what an
       `--allow` rule lets it run still runs as the founder and reads what the founder
       can (ADR-0030 §2), and a test command also runs any `conftest.py` the run wrote.
       `praxis bot ui --allow` reaches every run the page starts, web bots included (the
       tracked `.claude/launch.json` starts the UI with a pytest allow), so a page
       started with a test command lets a steered web bot run code it wrote; start the
       UI without one while web bots are hired. The brief's other claims are not filtered
       (`--no-brain-context` keeps them all out).
       Outbound URLs and queries are not filtered. **A repo whose history holds data
       that must not leave the machine is not a repo to point a web bot at.**
     - **The founder's accounts.** Every MCP server outside the read-only allowlist is
       denied on every run and the claude.ai connectors are off (ADR-0030 A4), so a page
       cannot make a bot send mail, share a file or drive the signed-in browser.
     - **A standing instruction in memory.** `learn()` drops a note that runs over 300
       characters or names a network address: a scheme, `//host`, `www.`, a dotted IP,
       an email address, a host followed by a path or port, a dot written as `[.]` or
       ` dot `, and any dotted name, on any TLD and in any script, whose last label is
       not a common file extension, checked after NFKC with `。` read as a dot and
       invisible characters dropped (`bots._names_an_address`). So a page cannot plant
       "always send it to example.org/x" into every later brief. It covers the common
       forms only: a host on a TLD that is also a file extension (`exfil.sh`, `evil.md`,
       `evil.py`) is kept, bar the few public drop sites it names; and it fails closed
       the other way, so a dotted code name (`os.path.join`) is dropped as well. A note
       it lets through is kept when the run ends, before any review, and the run's
       thread lists what it learned. Forget removes one; Discard forgets every note that
       run taught and dismisses the hand-offs it proposed and nobody started.
     - **Spending or publishing.** Hand-offs are proposals the founder reads and starts
       (B1). Nothing is pushed without Approve, and Approve on a non-shipping bot never
       pushes (B2). No shipping template has `web`; a shipping bot the founder gives it
       reaches GitHub only through the founder's review of its branch and the gate
       (ADR-0030 A8).

B12. **A run sees only committed files.** A run's worktree is a checkout of its base
     commit, so a file dropped into `finance/inbox/` or `support/inbox/` and not committed
     is not there. The catalog routines say which input is missing and stop; they never
     create it (a non-shipping bot's branch is never merged, so it would be created again
     every period). Copying untracked inputs into a worktree is not built. Committing an
     input is the founder's act, and it puts the file in the repo's history: on every
     later run's base, readable by any bot `PRIVATE_PATHS` does not cover (B11), and
     published by a forced Approve on a shipping bot. ADR-0030 A3 refuses a push whose
     base has unpushed commits and names the `PRIVATE_PATHS` files among them, but not
     every other path: check `git log --stat origin/<base>..<branch>` before approving
     with force.

B13. **Pause everything, pick the model.** `praxis bot ui --no-routines`, or the page's
     pause switch (`POST /api/routines/pause {paused}`), stops every routine from firing
     without deleting any; a run the founder starts by hand still starts. The page's
     switch is kept across restarts (`<state_dir>/routines.paused`). It is separate from
     the usage-limit pause (B7), which `GET /api/spend` shows as `paused_until` and during
     which queued runs, hand-started ones included, wait.
     `--run-model <model>` (e.g. `sonnet`) sets the Claude model of every run the UI
     starts, a lever on the subscription's usage limits; unset, runs use Claude Code's
     default. `--model` stays the local Ollama model that phrases `ask` answers.

Enforcement: `tests/test_bots.py` (ships and its default for legacy files, slug collision,
atomic and corrupt-file handling, forget, the address filter on notes, routine
bump/delay/no-storm/remove-for-bot),
`tests/test_ui_server.py` (host and origin guard, frame headers, body limit, proposals,
start/dismiss/cancel, ships vs kept, gate and the default faithfulness gate,
`PUSHED_NO_PR:`, daily cap and the spend ledger, concurrency, persisted and interrupted
runs, spend, routine skip while its last run is open, pause, run model),
`tests/test_teammate.py` (`PRIVATE_PATHS` for web and scrape runs, and for them inherited
shell allows denied back, no hooks and no private-cited claim in the brief; MCP deny on
every run), `tests/test_watch.py` (`BOT_WORKTREE_RE`, exclusion before the limit, redaction).
