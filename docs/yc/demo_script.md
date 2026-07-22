# Praxis — Demo Script (60–90s, 5 beats)

*This is the shot list + narration for the YC demo video. Every on-screen command
and output is reproducible from `docs/spike/S3-execution.md` — recording is a
straight screen capture, no staging, no fake data. Total target: 75s.*

**Setup before recording:** `praxis build` on the ruff corpus so the sealed brain
exists; a terminal ready to run `praxis mcp`; the certified skill
`implement-autoformat-capabilities.md` present. Keep the ruff GitHub permalinks
open in a browser tab for the click-through in Beat 3.

---

## Beat 1 — RFS hook (0:00–0:12)

**On screen:** title card → the problem in one line.
**Narration:**
> "Your team's real rules live in PR threads and the heads of people who left. When
> an AI agent writes code for you, it's guessing what those rules are. Praxis
> compiles them — provably."

## Beat 2 — Cited claims (0:12–0:30)

**On screen:** `praxis` output over the ruff corpus — 342 evidence-cited claims;
scroll to one claim showing its verbatim assertion + permalink.
**Narration:**
> "From 40 messy ruff threads — 992 comments — it extracts 342 claims. Every single
> one is a *verbatim* quote from the source, linked to the exact comment. If it
> can't quote the source, it doesn't ship. That's enforced, not hoped for."

## Beat 3 — Certified skill executes, clickable URLs (0:30–0:52) — WEIGHTED BEAT

**On screen:** split — left: `praxis mcp` serving; right: an agent calling
`tools/call skills` and applying the two certified conventions. Click one
`https://github.com/astral-sh/ruff/...` permalink → it opens the real comment.
**On-screen skill (verbatim, from S3):**
- *"If you put a comma at the end of the parameters list, it stays in multiple lines
  and never unwraps."* → ruff#1904 (comment 1671334186)
- *"the pre-commit repo is automatically tagged on each release of Ruff..."* →
  ruff#1904 (comment 1778432895)
**Narration (the line that matters most):**
> "A human certified this skill. Now an agent executes it — and every rule it
> applies clicks straight through to the source. **Nothing executes without a
> human-approved, evidence-bound record.** That's the whole product."

## Beat 4 — The turnover "why" (0:52–1:05)

**On screen:** the engineering-leader quote (from `positioning.md`, once collected)
on a clean card.
**Narration:**
> "This matters because knowledge walks out the door on every departure. Praxis
> turns it into a certified asset that stays — and that an auditor can trust."

*Depends on ≥1 real, attributed eng-leader quote — see `positioning.md` and
SHARED_TASK_NOTES Blocked.*

## Beat 5 — Coding beat + close (1:05–1:15)

**On screen:** the praxis repo itself — an agent using the served brain
(`get_context` / `search`) while making a change, citations flowing.
**Narration + close card:**
> "It runs on its own codebase too. One brain per team."
> **"Your company, compiled."**

---

## Recording checklist

- [ ] `praxis build` done; sealed brain at `get_brain_dir()` (`~/.praxis/brain`).
- [ ] `praxis mcp` serving; JSON-RPC exchange matches `docs/spike/S3-execution.md`.
- [ ] Permalink click-through works live (ruff#1904 comments load).
- [ ] Beat 3 gets the most time; the "nothing executes without..." line is clear.
- [ ] Beat 4 quote is real + attributed (not the placeholder).
- [ ] Under 90s. Export as `docs/yc/demo.mp4`.
- [ ] No fabricated-benchmark references anywhere on screen (honesty gate — kernel invariant 3).
