# Hyperframes Composition Brief: Eldrion

## Objective
Create a short, cinematic launch-style brag video for **Eldrion** — an organizational digital
twin whose compiler (`praxis`) turns a repository into a Company Brain of evidence-cited,
certified skills, delivered through `praxis-cli`. The brag: a genuinely novel system, built
in two months.

## Output
- Composition directory: `brag-output-2026-07-25-131155/composition/`
- Rendered video: `brag-output-2026-07-25-131155/brag.mp4`
- Format: landscape — 1920x1080
- Duration: ~20s (must stay 15–25s)

## Source Material
- Project roots: `F:\Desktop\praxis` (compiler), `F:\Desktop\praxis-cli` (CLI),
  `F:\Desktop\Eldrion` (website)
- Primary files read: `F:\Desktop\Eldrion\index.html` (brand tokens + all landing copy),
  `F:\Desktop\praxis\README.md`, `F:\Desktop\praxis\CLAUDE.md`,
  `F:\Desktop\praxis\docs\adr\ADR-0001-faithfulness-select-not-generate.md`
- Product name: **Eldrion** (startup). Compiler: **praxis**. CLI: **praxis-cli**.
- Tagline / strongest claim (verbatim from the live site):
  *"Turn your repository into an Organizational Digital Twin."*
- Key UI/visual moments to recreate (all from the real site):
  1. The **rotated-diamond mark** — the site's actual custom cursor: a 10px square,
     `border: 1px solid #5B7C99`, `transform: rotate(45deg)`. Use as a recurring motif.
  2. The **node-graph** — the real `MakeChoice` SVG: thin `rgba(91,124,153,.22)` lines from a
     central core out to ~8 scattered nodes (`rgba(237,238,240,.45)` dots, r=2–2.5), central
     node `#5B7C99` r=5 with a faint r=12 ring at 0.3 opacity. This is the compile payoff.
  3. A **terminal / mono block** for `praxis` commands in Geist Mono.
- Copy that must appear verbatim:
  - "Every repo remembers everything." / "and explains nothing."
  - "Repository → Evidence → Claims"
  - "A claim's `object` MUST be a verbatim substring of its evidence chunk"
  - "Every claim cited to a real line."
  - "Runs on your machine. Your code never leaves."
  - "Atlas" · "Echo" · "CLI / Studio"
  - "An operating system for AI agents. Built in two months."
  - "eldrion.in — Compile Your Organization"

## HONESTY CONSTRAINT (hard requirement — do not violate)
This project has a frozen honesty invariant: **only real numbers and real evidence on screen.**
- Do **not** invent metrics, percentages, benchmarks, user counts, latencies, or star counts.
- The **only** claim+permalink shown is real and verbatim:
  - Claim text: `A claim's object MUST be a verbatim substring of its evidence chunk`
  - Real source: `F:\Desktop\praxis\docs\adr\ADR-0001-faithfulness-select-not-generate.md` **line 15**
  - On-screen permalink (ellipsis truncation for fit is fine): `docs/adr/ADR-0001-faithfulness…md#L15`
- If you need filler, use the site's real copy (above) — never a fabricated statistic.

## Creative Direction
- Tone preset: **cinematic**
- Creative direction: quiet, premium product film — a compiler booting a company brain
- Interpretation: big restrained type, generous holds, purposeful motion
  (scatter → graph → wordmark). The brand's own rule is **"restraint over expression"** and
  **no gradients** — honor it. No glow-spam, no particle soup, no strobing.
- Angle: Not another AI wrapper — a *compiler for a company*. Every repository already
  remembers everything and explains nothing; Eldrion compiles that memory into a Company
  Brain where every claim is cited to a real line of source. The brag is velocity + depth.
- Hook: void + drifting disconnected knowledge fragments → "Every repo remembers everything."
  → dim "and explains nothing." → the steel-blue diamond pulses.
- Outro / punchline: everything collapses inward into the **ELDRION** wordmark →
  "An operating system for AI agents. Built in two months." → CTA.
- Avoid: generic SaaS language, abstract filler visuals, gradients, unrelated redesign,
  fabricated numbers.

## Visual Identity (exact tokens from the live site's `:root`)
- Background: `#0E0F11`
- Text: `#EDEEF0` · dim `#9A9FA6` · faint `rgba(154,159,166,0.45)`
- Accent (steel-blue): `#5B7C99` · Accent-data (teal): `#3E8577`
- Borders: `#26282C` (default) / `#3A3D42` (emphasis)
- Display font: **Geist** 600 (headlines; wordmark uppercase + `letter-spacing: 0.08em`)
- Body font: **Geist** · Mono: **Geist Mono** (commands, permalinks, labels)
- Fonts load from Google Fonts in the real site; if network-restricted at render, fall back to
  a clean geometric sans/mono and note it.
- Visual references: rotated-diamond cursor mark; the MakeChoice node-graph; thin 0.75–1px
  strokes; uppercase 11–12px letter-spaced labels in accent color.

## Storyboard
Use `brag-output-2026-07-25-131155/brag-plan.md` as the creative contract (full scene detail,
sequencing, and audio-coupled moments are specified there).

Scene summary:
1. **The Problem** — 3.5s — ~14 dim mono fragments drift disconnected; "Every repo remembers
   everything." holds, then dim "and explains nothing."; diamond pulses.
2. **The Compiler** — 4.5s — `praxis compile .` types with key-ticks; lines pull the fragments
   into the real node-graph around a glowing core; **SNAPS** on a strong cue;
   "Repository → Evidence → Claims" resolves.
3. **Cited Claims** — 4s — the real claim card resolves; real permalink in mono below; teal
   check pops last; "Every claim cited to a real line."
4. **The Surface** — 4s — `$ pip install praxis-cli`, `$ praxis connect claude`; three
   diamonds light one-by-one → **Atlas · Echo · CLI / Studio**; "Runs on your machine. Your
   code never leaves."
5. **Wordmark** — 4s — collapse inward to **ELDRION** + emblem diamond; "An operating system
   for AI agents. Built in two months."; CTA "eldrion.in — Compile Your Organization"; fade.

## Audio
- Audio role: **cinematic support** — low bed, one swell into the wordmark
- Audio arc: cold low open over the problem → carries the typed command and the graph snap →
  calm through claim + surfaces → single swell landing on the wordmark → clean fade to silence
- Music: choose the most restrained/deep track from
  `C:\Users\Prabh\.claude\plugins\cache\brag\brag\0.2.2\skills\brag\assets\music\`
  (the bundled set is upbeat "business moves" — pick the least bouncy, start it at a low-energy
  section if needed, and keep volume conservative so it reads as a bed, not a pop track).
  Copy the chosen file into `composition/assets/music/`.
- Music treatment: enter low (~0.25–0.35), hold under all reads, allow one lift into the
  outro wordmark, fade cleanly to silence over the final diamond pulse.
- Music cue guidance: bundled cue presets live in the same `music/cues/` dir — read the JSON
  for the chosen track. Lock **2–3 strong cues** only: (a) the graph **SNAP** at the end of
  Scene 2, (b) the three-surface reveal in Scene 4, (c) the **wordmark resolve** in Scene 5.
  Mark each `// beat-locked`. For the three surface diamonds use consecutive `beats[]` but
  **snap to every other beat** (~0.8s hold each) so the labels stay readable — mark
  `// beat-grid`.
- Audio-reactive treatment: **subtle** — the central core node of the graph may breathe with
  bass RMS, and the wordmark may take a faint presence lift on the swell. Nothing else. No
  waveform bars, no equalizers, no musical-note graphics.
- Audio-coupled moments:
  - Scene 2 typed `praxis compile .` — keyboard key-ticks, one per character (low HF-risk file)
  - Scene 2 graph lock — one low impact/"snap" on the strong cue
  - Scene 3 teal check — one soft interface tick
  - Scene 4 three diamonds — three soft ticks, firing at the same timestamps as the visuals
  - Scene 5 wordmark resolve — one dry low hit, allowed to ring over the fade
- SFX selection guidance: sparse and motion-matched. Source from
  `...\brag\assets\sfx\` (`keyboard`, `interface`, `ui`, `impact`). Consult
  `sfx-analysis.md` / `.json` and prefer **low high-frequency-risk** files for the repeated
  key-ticks and the three diamond ticks.
- Exact SFX choice: yours — pick filenames, timestamps, density, and volume after the visual
  animation exists.
- Audio files: copy chosen music + all selected SFX into `composition/assets/`.

## Hyperframes Instructions
Load the composition-building Hyperframes domain skills — `hyperframes-core` (composition
contract + `data-*` timing), `hyperframes-animation` (motion), `hyperframes-creative` (design
spec, beats, audio-reactive), `hyperframes-keyframes` (seek-safe keyframes), and
`hyperframes-cli` (lint/check/render). **This is the `/brag` workflow — do NOT enter the
`hyperframes` entry-point intent interview and do NOT route into its generic promo /
launch-video workflow.** Prefer native Hyperframes conventions over anything in `/brag`.

Requirements:
- Show at least one real UI/copy/visual element from the source project (the node-graph, the
  diamond mark, and the verbatim site copy all qualify — use them).
- Keep all text readable: short label ≥0.8s settled; a sentence ≥0.3s/word (min ~1.2s). The
  hook line gets the most. Fast-in then HOLD — never fast-in then gone.
- Total duration 15–25s.
- Include the music + SFX layer described above.
- Treat the audio notes as guidance, not a fixed cue sheet — choose SFX after the animation exists.
- Treat cue metadata as optional timing hints; ignore any cue that hurts readability or pacing.
- Use only 1–3 strong-cue locks. Major reveals may shift ≤0.15s to a strong cue; smaller
  entrances ≤0.10s to a beat.
- Wire at least one visual element to audio data (subtle), or document extraction failure.
- Use local assets; no remote runtime dependencies if avoidable.
- Run `npx hyperframes check` and get **zero errors** before render — it is brag's single gate.
