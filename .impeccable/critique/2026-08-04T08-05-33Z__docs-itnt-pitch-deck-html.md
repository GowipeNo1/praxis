---
target: docs/itnt/pitch_deck.html
total_score: 29
p0_count: 0
p1_count: 2
timestamp: 2026-08-04T08-05-33Z
slug: docs-itnt-pitch-deck-html
---
Method: dual-agent (A: a5200a56d55d0f2bd · B: ad5f37d5b4c87b3b2)

Target: `docs/itnt/pitch_deck.html` — now 12 slides, 338×190mm, print-to-PDF, iTNT PATHFINDER panel. Second run; neither assessor was told what changed since the first.

## Design Health Score

| # | Heuristic (adapted for a static argument) | Score | Δ | Key issue |
|---|---|---|---|---|
| 1 | Reader knows where they are in the argument | 3 | = | Page marks on all 12, but "01" has no denominator and there is no contents |
| 2 | Match to the reader's world | 3 | = | **"MCP" appears on slides 4, 5, 10 and 12 and is never once expanded** |
| 3 | Reader control and freedom | 3 | **+1** | Every slide now carries its own conclusion headline; the ask no longer depends on slide numbers |
| 4 | Consistency and standards | 3 | −1 | One card, one metric, one tag — then 30 inline `font-size` overrides across 7 body sizes and 6 card paddings |
| 5 | Error prevention (stopping a wrong inference) | 3 | = | `UNTESTED` on both pricing inputs, a refused y-coordinate, "a single data point, not a medium-wide claim". Docked for the scatter mismatch below |
| 6 | Recognition rather than recall | 2 | = | Six cross-references still name a slide without restating its fact |
| 7 | Flexibility and efficiency | 3 | = | Three real reading speeds; no low-density page to let the skim breathe |
| 8 | Aesthetic and minimalist design | 2 | = | ~2,555 words. Every content slide is 208–252 words. Nothing is allowed to be quiet |
| 9 | Recognise, diagnose, recover from errors | 4 | = | Every failure carries its mode *and* its consequence. Genuinely excellent |
| 10 | Help and documentation | 3 | **+1** | Provenance everywhere and a reachable destination now. No date or version on the document itself |

**Total: 29/40 — Good** (was 28). Trend 28 → 29.

**Cognitive load: HIGH — 4 of 8 fail** (was 6 of 8). Chunking and grouping now pass. Still failing: single focus, visual hierarchy, one-thing-at-a-time, working memory.

## Last round's findings: verified closed

All independently re-measured by B, which was not told they had been worked on:

| Fix | Verification |
|---|---|
| P0 privacy overclaim | The sentence is gone; slide 4 now states what crosses |
| Scatter marker at zero | **Confirmed closed** — the unmeasured corpus is a dashed `<line>` tick with *no y-value at all*; B checked this explicitly and reported the design intent "holds up under direct DOM inspection" |
| SVG accessible names | 3 of 3 carry `role="img"` + `<title>` + a `<desc>` stating every value in words |
| Contact route | `eldrion.in` on title and ask |
| Overflow after adding a 12th slide | All 12 slides 0/0, measured with the brand face resolved **and** forced to system fallback |

## Anti-Patterns Verdict

**Still not AI slop, and the second-order verdict is unchanged:** warm paper + achromatic + mono captions + one accent is the current prestige anti-default for deep-tech. The deck lands there but commits past what a generator would — A cited the 68-codepoint font constraint invented from a real material limit and then obeyed, and the code comment explaining *why* the unmeasured corpus gets no y-coordinate.

**Detector:** exit 0, `[]`, zero findings — again not a clean bill, since it cannot see CSS. Manual check: eyebrow present on **12 of 12**; side-stripe, gradient text, glassmorphism, arbitrary `z-index` all absent; **34 hard-coded hexes duplicating tokens**, of which the in-file comment justifies 12 (chart value fills) and does not address 22 (box strokes, gridlines, zone labels).

**No overlay** — screenshot failed again with `the Browser pane is not displayed`. Mutation verified working, so all numbers are real CSSOM reads.

**A's exposure note worth keeping:** slide 4's numbered triptych and slide 5's 4-up metric grid sit back-to-back at the proof moment. Those are the two most template-shaped pages in the deck and they carry the strongest content.

## Priority Issues

**[P2 · NEW · verified] The scatter's y-coordinates do not decode to the printed numbers.**
On the chart's own scale (y=204 → 0, y=16 → 0.80), I re-derived every point:

| corpus | plotted at | decodes to | printed | correct cy |
|---|---|---|---|---|
| ruff | cy=35 | **0.719** | 0.750 | 28 |
| kubernetes/community | cy=86 | **0.502** | 0.525 | 81 |
| flask | cy=190 | 0.060 | 0.058 | 190 ✓ |
| express | cy=204 | 0.0 | 0.0 | 204 ✓ |

The x-axis is exact to three decimals (kubernetes `cx=103` → 0.0165 against a stated 0.0164), so **density was computed and precision was eyeballed.** Slide 1 promises every figure is measured with its source printed beside it; this is the one chart inviting a reviewer to decode a value, and it is where they find a mismatch. Mitigating: both errors *understate* our own results.
*Fix:* `cy = 204 − (p ÷ 0.80) × 188`. Two attribute values.

**[P2 · NEW · verified] A chart label physically collides with a bar.**
On slide 3, the text "documents, held out" overlaps the teal precision bar by **10.2 × 11 px** — the final glyph sits on the teal at **1.01:1** contrast. B caught this only by resolving SVG backgrounds via bounding-box overlap; DOM-ancestry checking reports a false ≈5:1 pass.
*Fix:* shorten the label or move the bar track's left edge right by ~12px.

**[P1] The deck still ends on a list of what does not work.**
Slide 12 is seven deficiencies; the mitigating card is buried as the second item in the right column. Peak-end predicts the panel encodes "38 of 38 tests" plus "no user has been confirmed."
*Fix:* keep every word — retitle as an annex, mark it `12 · annex`, and promote the "why this slide exists" card to a full-width closing band. The argument then ends on the ask.

**[P1] Four consecutive slides in limitation register (6, 7, 8, 9).**
The new slide 10 was supposed to be the counterweight but sits *after* the drain. A's fix is one block move with zero content change: **put it at position 8**, between the probes and the market.

**[P2] "403" sits in the hero grid as if it were a count.** Three quantities and one HTTP status in the same 26pt slot. Fix: make the metric **0** — "cross-tenant reads permitted, IDOR-tested" — same fact, honest number, uniform grid.

**[P2] The most consequential disclosure is the smallest type in the deck.** Slide 9's status paragraph at 10.8pt carries part-time co-founder, not incorporated, no DPIIT, no patent, zero customers. For a deck whose stance is radical honesty, the quietest typography landing exactly on the disclosures inverts its own thesis.

**[P3] Seven inline body sizes, six card paddings, thirty overrides.** Nothing breaks — A measured every slide in both font states — but 11.5pt means four different things across slides 6, 8, 9, 10, so size has stopped signalling importance.

## Persona Red Flags

**Programme manager (~90s, deciding eligibility):** "MCP" never expanded; TRL used as a bare number on slides 6 and 11 with no scale. Their actual decision hinges on slide 11's eligibility table — excellent and scannable — but they must cross slides 4, 6 and 7 to reach it.

**Technical reviewer:** the scatter mismatch above. Also the slide-3 bar chart has **no stated scale** — the 520px track's maximum is never given, so bars are readable only because values are printed beside them. And "1.000 precision" is 38pt while "24-span holdout" is 11pt below it: the size relationship argues the opposite of what the caveat says.

**Accessibility — genuinely handled now, with three gaps.** All three SVGs carry real `<desc>`s stating every value in words; colour never carries meaning alone; contrast recomputed and clearing 4.5:1. Remaining: (1) `.src` 8pt and `.foot` 8.5pt mono carry the provenance — the evidence layer — at the smallest size in the deck; (2) slide 4's `<desc>` describes the pipeline but **omits the two annotation blocks**, so a screen-reader user gets the mechanism and loses the privacy argument; (3) **in greyscale the semantic system collapses** — teal luminance 0.0875 vs rust 0.1186 is a 1.23:1 ratio, visually identical in mono print, and panels photocopy. Text labels survive so no fact is lost, but the scan layer is. Fix: a structural mark on `.card.w` — a top rule or dashed border — so the semantic survives monochrome.

## Minor Observations

- **No date or version on the document.** Slide 5 says suites were re-run 2026-08-04; the deck itself is undated. On a rolling intake a reviewer cannot tell how fresh the numbers are.
- Page marks have no denominator — "01/12" costs nothing to someone holding loose printed pages.
- **"Incorporation in progress" appears three times** (slides 1, 9, 11) — the honesty register spending itself.
- **The .pptx has drifted further:** the generator states density figures explicitly where the HTML replaced that sentence with the scatter, and the hard-wrap sentence differs in tense. Same argument, different evidence.
- The top-right band is empty on all 12 slides; no headline comes within 65.7mm of the right edge. A running date or slide-of-total would fit naturally.
- Three `<p>` measure 39.1ch, just under the 40ch floor — the slide 4 triptych.
- 86 elements compute below 9pt, nearly all chart labels declared in px.

## Questions to Consider

1. **Slide 3 says you stopped selling extraction and started selling enforcement — so why does extraction own more slide area than enforcement?** Slides 3, 6 and 12 all argue extraction precision, and slide 6's kicker calls it "the deep-tech core" and the thing incubation is for. A panel will take that literally and fund the ranker — the research the deck itself says is not the business.
2. **Which sentence do you want a reviewer to repeat to the rest of the panel?** "Judge us on what we shipped" or "no user has been confirmed"? The current order chooses the second for you.
3. **Every content slide is 208–252 words. That is not a style; it is the absence of a decision about which slide matters most.** If you could keep only three, which three?
4. **The deck argues a claim is worthless without its evidence attached — and sets all its evidence at 8pt.** If the provenance layer is the moat, why is it the whisper?
