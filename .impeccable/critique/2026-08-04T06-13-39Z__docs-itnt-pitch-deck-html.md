---
target: docs/itnt/pitch_deck.html
total_score: 28
p0_count: 0
p1_count: 3
timestamp: 2026-08-04T06-13-39Z
slug: docs-itnt-pitch-deck-html
---
Method: dual-agent (A: acffe87cdcd21ecf3 · B: a0088600c8bccc274)

Target: `docs/itnt/pitch_deck.html` — 11-slide static deck, 338×190mm pages, delivery path print-to-PDF, audience the iTNT PATHFINDER incubation panel.

## Design Health Score

| # | Heuristic (adapted for a static argument) | Score | Key issue |
|---|---|---|---|
| 1 | Visibility of status → *where am I in the argument* | 3 | Kickers are specific and good, but `.num` prints "06" with no "/11" and there is no agenda — a reader cannot gauge how much failure-register content remains |
| 2 | Match to the real world → *does the language fit the panel* | 3 | TRL/PATHFINDER/DPIIT and ICP/ARR are fluent, but "Merkle commitment", "inclusion proof", "low-base-rate corpora" arrive unglossed for the programme-manager half |
| 3 | User control and freedom → *can I navigate on my own terms* | 2 | No agenda, no contact route, and six inter-slide references mean no slide is self-contained if the panel splits the deck |
| 4 | Consistency and standards | 4 | Strongest axis. One card system, two hues applied identically across 11 slides, units always under figures, citations always mono. Blemish: "0.0" beside "0.750" in one column |
| 5 | Error prevention → *what stops me forming a false belief* | 3 | `UNTESTED` on every assumption, `derived` on computed rows, slide 11 entire. Two live misreads survive (see P1-1 and the 0.0 ink stub) |
| 6 | Recognition over recall | 2 | "answer slide 6 and slide 8", "slide 3's boundary", "Everything on slide 5". Slide 5's foot introduces "score 100, grade A" with no scale defined |
| 7 | Flexibility → *serves skimmer and deep reader* | 3 | Three real scan layers: kicker → assertion headline → bolded lead-ins. Slides 4 and 6 have no skim path |
| 8 | Aesthetic and minimalist design | 2 | Weakest axis. Nothing decorative, a great deal merely additional. Visually restrained, informationally maximal |
| 9 | Recognise / diagnose / recover → *does it surface its own weaknesses* | 4 | Best-in-class and deliberate: pre-registered gates, a kill criterion that fired, a volunteered non-qualification |
| 10 | Help and documentation → *provenance and where to look next* | 2 | File paths, test names, a DOI, corpus commits — excellent. But **zero URLs and zero email addresses in 11 slides** (verified) |

**Total: 28/40 — Good.** Upper end of the normal 20–32 band. Held back by navigability and density, not by craft.

**Cognitive load: HIGH — 6 of 8 checks fail** (single focus, grouping, visual hierarchy, one-thing-at-a-time, working memory, chunking). Passes: minimal choices, progressive disclosure. Practical consequence: at panel reading speed of 3–5 minutes per application, slides 4 and 6 will not be absorbed. The deck is built for a 12–15 minute read it will not get.

## Anti-Patterns Verdict

**Does this look AI-generated? No — and it survives the second-order test with one caveat.**

**LLM assessment.** The colour system is an argument rather than a palette: `--good` and `--accent` are deliberately the *same* value, so there is no neutral-good state to hide in. Zero gradient text, zero glassmorphism, zero `backdrop-filter`, no radial hero glow. The caveat is second-order: warm paper, hairline rules, mono citations, achromatic-plus-two-signal-hues *is* the 2026 convergence point for "serious deep-tech that refuses SaaS blue". A reviewer reading 60 applications will recognise the genre. It does not read as generated; it reads as well-executed inside a currently fashionable register. The escape would be proprietary visual evidence — an actual product screen — which the deck does not have.

**Deterministic scan.** `detect.mjs` exit 0, `[]`, zero findings. That is not a clean bill: the detector reads HTML source and this deck applies its uppercase via CSS, so the eyebrow rule is structurally invisible to it. Manual verification of every ban:

| Ban | Verdict |
|---|---|
| Eyebrow above every section | **PRESENT — 11 of 11**, `.kicker` at 11 line numbers |
| Side-stripe border >1px | Absent (removed in `c9f909f`) |
| Gradient text / `background-clip:text` | Absent |
| Glassmorphism / `backdrop-filter` | Absent |
| Identical card grids | Absent — `.grid` used once, `.g3` once |
| Arbitrary `z-index` (999/9999) | Absent — no `z-index` in the file |
| Token drift | 27+ raw hexes, all inside inline SVG attributes |

**Visual overlays:** not available. Screenshot failed with `the Browser pane is not displayed, so the page is not compositing frames`. DOM mutation *was* verified working, so all measurements below are real CSSOM reads, not inference.

**Measured evidence.** All 11 slides: 0 vertical and 0 horizontal overflow. Contrast: **no failures** — lowest real pair 4.71:1, and the SVG text was checked by actual bounding-box overlap against sibling `<rect>` fills rather than DOM ancestry. Line length 39.1–72ch, none over 78. All 11 `<img>` carry `alt`. Heading structure clean: one H1, ten H2, no skips, no headingless slide.

## Overall Impression

This is a genuinely unusual deck: the headlines are assertions rather than labels, so reading only the eleven headings gives you the complete argument in order. The craft is real and the honesty is a differentiator a competitor cannot copy.

The single biggest opportunity is not a design problem — it is **emotional arithmetic**. Slides 6 through 11 are six consecutive slides in a negative register with no capability reassertion after the slide 5 peak. Any one confession reads as confidence; six in a row reads as a company arguing itself down. The fix is not less honesty, it is interleaving.

## What's Working

**1. Headlines carry the argument alone.** *agents got write access before governance* → *we measured it is not retrieval* → *what is actually running* → *three failed, all four in the record* → *judge us on what we shipped*. Most decks title slides with nouns; this one spends its largest type on claims you can argue with. It is why the deck survives a 90-second skim despite failing a 5-minute one.

**2. The two-hue system is load-bearing semantics with zero exceptions.** A reader learns the code on slide 2 and reads slide 10's compliance table in under two seconds. This is what a design system is for and it is rare in decks.

**3. The production decisions anticipate the delivery path, not the authoring environment.** `print-color-adjust:exact` because Chrome ships background graphics off; fonts referenced not embedded so trial binaries are not redistributed; display faces restricted to headlines because the trial subset would fall back mid-word. Each is a bug already hit and closed.

## Priority Issues

**[P1] Slide 6 plots Eldrion's own corpus at precision zero.**
`<circle cx="87" cy="204">` sits on the axis baseline `y1="204"` — the exact pixel row as `express`, a genuine measured 0.0. The only differentiators are a dashed stroke and an 8px caption reading "(precision unmeasured)". **Verified in source.**
*Why it matters:* on the slide that defines the research boundary, the deck appears to show its own knowledge base scoring worst of everything measured, beside its two failures. A skimming reviewer will not read an 8px disclaimer. The most self-damaging possible misread, caused by geometry rather than copy.
*Fix:* an unmeasured value must not occupy a measured coordinate. Move it to a tick on the density axis below the baseline with no y-position, or drop it to a note under the chart.
*Command:* `/impeccable layout`

**[P1] Three SVGs carry content that exists nowhere else and have no accessible name.**
The four precision values 0.750 / 0.525 / 0.058 / 0.0 exist **only** as SVG `<text>` and are never stated in prose. Slide 4's pipeline order and trust-boundary position exist only as geometry. None has `role="img"`, `<title>` or `<desc>`.
*Why it matters:* in the exported PDF a screen-reader user gets word soup or silence for the deck's central empirical claim, and any text-extraction the programme runs to index applications gets the same. Content loss, not a nicety.
*Fix:* add `role="img"` + `<title>`/`<desc>` to all three, and restate slide 3's four numbers in one prose sentence. That sentence also hands skimming readers the data without decoding a chart, so it pays twice.
*Command:* `/impeccable audit`

**[P1] No contact route, no repository URL, no verification path in 11 slides.**
Verified: zero URLs, zero email addresses in the entire document.
*Why it matters:* two failures at once. A programme manager who wants to schedule a call has no address on the artifact. And the deck's whole thesis is third-party verifiability — "prove afterwards that it did, to someone who does not trust you" — while the reviewer who wants to check any of it has nowhere to go. **The document argues for verifiability and is itself unverifiable.**
*Fix:* one line on the slide 1 foot with both names, an email and a repo/demo URL, repeated on slide 10. Zero layout cost.
*Command:* `/impeccable clarify`

**[P2] Six load-bearing cross-references; the *ask* is one of them.**
Slide 10's headline is "the 12-18 months **to answer slide 6 and slide 8**". Panels split decks and read out of order; a reviewer handed only slide 10 cannot evaluate the ask.
*Fix:* restate both questions in six words each — "does extraction generalise, and will anyone pay".
*Command:* `/impeccable clarify`

**[P2] `overflow:hidden` on fixed pages makes future clipping silent.**
Not a current defect — all 11 slides measure 0/0. But this failure mode **already materialised once today**: slide 9 was clipping 84px, hiding the entire "zero paying customers and zero confirmed users" admission, and it was invisible until measured. Any reflow re-triggers it with no symptom.
*Fix:* keep the measured overflow check in the loop on every copy edit rather than trusting the render.
*Command:* `/impeccable audit`

## Persona Red Flags

**Programme manager — non-technical, 60 applications, 3–5 min each.** Slides 4 and 6 are unreadable at that speed. The one thing they need — the eligibility checklist — is on the right half of slide 10 below a four-bullet list, with 7 ungrouped rows so the 3 MET rows do not separate from the 4 pending. The ask is phrased as two slide numbers. No contact details means the file cannot be routed without going back to the portal.

**Technical reviewer trying to falsify.** Cannot verify anything: test *names* are cited but there is no repo, commit or endpoint. Slide 3 generalises about corpora from n=4; slide 6 claims detector predictive validity from n=5, one unmeasured, with no fit or interval — and the deck's own standard is that a claim carries its evidence. Unanswered obvious question: if certified rules are verbatim quotes of internal ADRs, those quotes are in Eldrion's cloud; slide 4 draws the trust boundary and never says what the sealed artifact contains.

**Accessibility-dependent reader.** Three unlabelled SVGs (above). **Slide 6's scatter encodes pass/fail by hue alone** — teal fill vs rust fill, relative luminance 0.087 vs 0.119, near-identical; under deuteranopia the two marker classes collapse into indistinguishable dark dots, and unlike every other use of the two-hue system there is no redundant text encoding on the markers. Slides 3, 7 and 10 all pass this test because hue is redundant with text there; slide 6 is the sole exception. Body copy drops to 10.8pt on slide 9 with 8pt mono citations; printed to A4 landscape those become ≈9.5pt and ≈7pt.

## Minor Observations

- Decimal formatting inconsistent in the most-read chart: "0.750", "0.525", "0.058", then "0.0". Values left-aligned rather than decimal-aligned.
- A zero value is drawn as visible ink — express's 0.0 gets a 3px grey stub.
- "Most people **here** think this is a retrieval problem" — "here" has no referent in a document that will be read, not presented.
- **"One engineer. Three months. Nothing to a deployed system"** is missing "From". Verified; appears identically in the .pptx, so it is a copy bug in both artifacts.
- "38" carries two meanings on slide 5: "38 of 38" tests and "38 topics".
- "403" as a hero figure reads as a count before resolving as an HTTP status.
- "Real-Time Detection of DDoS Detection and Mitigation" contains "Detection of… Detection" directly beside a sentence claiming titles are quoted exactly as published. Add `[sic]`.
- Slide 10's table has 7 ungrouped rows; a 2mm gap after row 3 separates MET from PENDING at zero cost.
- **HTML and .pptx have drifted structurally**: slide 4's pipeline is 8 stages in HTML vs 7 in the pptx, and both SVG diagrams exist only in the HTML. If the panel can receive either file, they are two different arguments.
- Three paragraphs measure 39.1ch, just under the 40ch floor — the `.g3` mechanism columns on slide 4.
- 114 text elements compute below the 9pt print-legibility floor (chart labels, citations, tags, table headers). Deliberate and consistent, but it is the whole citation layer.

## Questions to Consider

1. **Where is the product doing the thing a customer buys?** Eleven slides establish that you measure honestly and that you build. Not one shows an agent about to violate a rule and the rule stopping it. A two-panel before/after would be the most persuasive object in the deck and it is the only thing missing.
2. **Would you keep six of these eleven headlines if you had ten paying customers?** Honesty is the differentiator — but is it a genuine editorial position, or the most defensible available substitute for traction? The answer changes what slide 11 should be.
3. **Does n=4 carry the claim?** By the deck's own standard, do slides 3 and 6 pass — and if a reviewer asks aloud, is there a better answer than "that is why we want incubation time"?
4. **If the sealed artifact contains verbatim quotes of a customer's ADRs, what exactly is in your cloud?** A CTO closes that loop in five seconds. Its absence is the largest unforced hole in an otherwise rigorous document.
