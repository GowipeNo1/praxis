# Praxis — Product Demo Script (≤90s, 5 beats)

*Updated 2026-07-26. Shot list + narration for the YC demo video. Every command and
output below is reproducible — no staging, no fake data, nothing on screen that
isn't real. Target: 80s.*

> **RECORDED 2026-07-26 — blocker cleared.** `docs/yc/demo.mp4` (111s, 1.1 MB, 1080p)
> captures the full loop on the praxis repo: compile → cited rules → the founder's
> approval stamp → an agent reading the certified skill over real JSON-RPC → the
> byte-exact proof → `praxis push` to the deployed gateway. The cloud workspace now
> holds a certified skill (`adr-0001-faithfulness-select-not-generate-md.md`),
> verified served into Claude Desktop from the deployed endpoint.
>
> **Closing beat included:** Claude Code reading the certified rule from the cloud —
> see "The Claude beat" at the bottom of this file.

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

---

## The Claude beat — RECORDED

Filmed 2026-07-26 using **Claude Code in a terminal** rather than the Desktop app,
which avoided colliding with a live Claude session and needed no config change at
all (`praxis-company-brain` is already in `~/.claude.json` globally).

The beat runs one command and shows the answer:

```
claude -p "Use the praxis-company-brain skills tool to read our certified
faithfulness skill. Quote the rule about verbatim spans and give its exact
source citation."
```

The agent returns the rule from `adr-0001-faithfulness-select-not-generate-md.md`,
names the approver (`GowipeNo1, 2026-07-26`), quotes *"Extraction selects verbatim
spans; it never authors prose."*, and cites
`ADR-0001-faithfulness-select-not-generate.md#L13`. The brain is served from the
cloud; nothing is stored on that machine.

**Never run `praxis connect claude` to set this up** — the existing Desktop entry
is an `mcp-remote` bridge to the deployed gateway with a bearer token, and
`connect` would overwrite it with a local stdio entry, breaking the remote path.

---

## Voiceover

`docs/yc/demo.mp4` carries a generated narration — 12 lines timed to the on-screen
beats. Produced with **microsoft/VibeVoice-1.5B** (MIT, ungated) locally on the
RTX 5060 Ti; `scripts/tts/narration.json` is the script and `scripts/tts/gen_vo.py`
regenerates the audio.

Reproducing it needs a separate venv — do **not** add these to the project env:

```
python -m venv tts
tts/Scripts/pip install torch --index-url https://download.pytorch.org/whl/cu128
tts/Scripts/pip install transformers accelerate soundfile vibevoice
```

Two gotchas that cost time, recorded so they don't again:

- **transformers does not recognise the `vibevoice` architecture.** `AutoConfig`
  fails; you must load through the `vibevoice` package's
  `VibeVoiceForConditionalGenerationInference`.
- **transformers 5.x renamed `torch_dtype` to `dtype`**, but VibeVoice's signature
  predates that — pass `torch_dtype`, and cast with `.to()` afterwards.
- Blackwell GPUs (sm_120) need a **cu128** torch build; older CUDA wheels won't run.

The voice is a reference sample (`en-Carter_man`) from the VibeVoice demo set —
it is a synthetic narrator, not the founder. If you'd rather narrate it yourself,
record over the silent cut and I'll re-mux.
