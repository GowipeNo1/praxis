# Praxis — Product Demo Script (≤90s, 5 beats)

*Updated 2026-07-26. Shot list + narration for the YC demo video. Every command and
output below is reproducible — no staging, no fake data, nothing on screen that
isn't real. Target: 80s.*

> **Blocker before you record — read this.** The workspace currently served from the
> cloud gateway (`workspace_id=gowipeno1`) holds a **code-graph brain with no
> certified skills in it**. Verified 2026-07-26: `skills` returns `{"files": []}`,
> `governance_adrs` returns none, and `ask` answers structural code facts rather
> than governed rules. **Beat 3 cannot be recorded against it as-is.** Rebuild and
> push a workspace that contains a certified skill first:
> `praxis build --docs .` → `praxis skills draft --docs .` → `praxis skills approve
> <skill>` → `praxis build` → `praxis push`, then re-verify `skills` returns the
> file over the remote endpoint before you hit record.

---

## Setup before recording

- **Naming on screen:** the title card and close card carry **Eldrion** (the
  company). `praxis` appears only where it genuinely does — in the terminal, as the
  command you type. Don't add a second brand name to a 90-second video.
- A brain compiled from a corpus with **real conventions in it** — the ruff cache
  (`data/cache/ruff/`) or this repo's own docs. Not a pure code-graph build.
- At least one **certified** skill in it (`praxis skills approve` — you are the
  named certifier; do not skip this step, it is the product).
- `praxis push` completed, and `skills` verified over the remote endpoint.
- A browser tab with the source permalinks open for the click-through in Beat 3.
- Terminal font large enough to read on a phone. Nothing else on screen.

---

## Beat 1 — The problem (0:00–0:12)

**On screen:** title card → one line of problem statement.

> "Your team's real rules live in PR threads and in the heads of people who left.
> When an AI agent writes code for you, it's guessing what those rules are. Praxis
> compiles them — provably."

## Beat 2 — Cited claims (0:12–0:30)

**On screen:** the compile running, then scroll to a single claim showing its
verbatim assertion and its permalink.

> "From forty messy ruff threads — nine hundred and ninety-two comments — it pulls
> three hundred and forty-two claims. Every one is a verbatim quote from the
> source, linked to the exact comment. If it can't quote the source, it doesn't
> ship. That's enforced in CI, not hoped for."

## Beat 3 — Certification and execution (0:30–0:55) — WEIGHTED BEAT

**On screen:** split. Left: `praxis skills approve` refusing an uncited step, then
accepting the clean one. Right: an agent in Claude Code or Cursor calling the
`skills` tool over MCP against the **live cloud endpoint** and applying the
convention. Click one permalink → the real source comment opens.

> "A human approves it — and approval refuses anything that isn't cited. Then it's
> sealed and pushed, and an agent pulls it from the cloud and executes it. Every
> rule it applies clicks straight through to the source line.
>
> **Nothing executes without a human-approved, evidence-bound record.** That's the
> whole product."

*This beat gets the most time. If the video runs long, cut Beat 4.*

## Beat 4 — Why it matters (0:55–1:08)

**On screen:** the engineering-leader quote card (from `positioning.md`, once a real
attributed quote exists).

> "This matters because knowledge walks out the door on every departure. Praxis
> turns it into a certified asset that stays — and that an auditor can trust."

*Depends on ≥1 real, attributed engineering-leader quote. If none is collected by
record time, **cut this beat entirely** rather than using a placeholder.*

## Beat 5 — Close (1:08–1:20)

**On screen:** the seal — `served ⇔ certified ⇔ hashed` — then the close card.

> "Local compile, so your code never leaves your machine. Sealed artifact, so what's
> served is exactly what was approved. One brain per team."
>
> **"Your company, compiled."**

---

## Recording checklist

- [ ] Cloud workspace rebuilt **with a certified skill**; `skills` verified over the
      remote endpoint before recording (see the blocker at the top).
- [ ] Beat 3 runs against the **deployed** gateway, not localhost.
- [ ] Permalink click-through works live on camera.
- [ ] The "nothing executes without…" line is audible and unhurried.
- [ ] Beat 4 uses a real attributed quote, or is cut.
- [ ] No bearer token, session token, or API key visible in any frame — check the
      terminal scrollback and any config file you open.
- [ ] Under 90s. Exported as `docs/yc/demo.mp4`.
- [ ] No fabricated-benchmark references anywhere on screen (kernel invariant 3).
