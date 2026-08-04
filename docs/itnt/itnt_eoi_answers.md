# iTNT Hub EOI — Bootcamp / Incubation / Acceleration (live form answers)

*Form captured 2026-08-02. **Nothing has been submitted.** Same rule as
`docs/itnt/registration_answers.md`: every value is either verified in this repo or
flagged **[TODO — founder input]**. Paste these yourself.*

**The deck blocker is cleared (2026-08-03).** `docs/itnt/pitch_deck.html` (print to PDF)
and `docs/itnt/pitch_deck.pptx` are built — 12 slides, every figure traceable.
**Nothing now blocks submission except the founder's own contact fields.**

**Good news that changes the sequence:** Q1 explicitly accepts **"Individual Innovator"**
if you are not registered yet, and Q5 asks *whether* you are a private limited rather
than assuming it. **So this EOI does not require incorporation** — which confirms the
S-IN4 verdict that this is the one target actionable before the Chennai registration
lands.

---

## Q12 first, because it changes nothing else but matters most

**Recommendation: PATHFINDER — Incubation.** If the field is multi-select, tick
**PATHFINDER and iAccelerate** and let iTNT route you; if it is single-select, PATHFINDER.

| Option | Stated bar | Fit |
|---|---|---|
| **BEACON — Bootcamp** | *"define, validate, and refine the participants business concepts"*, nominal fee | **No.** This is for a concept still being defined. The pipeline is built, deployed and tested (610 tests, `tests/test_conversation_faithfulness.py`). Applying here would undersell badly |
| **PATHFINDER — Incubation** | 12–18 months; commercialisation of developed technology, *"assistance to incubatees in finance, clearances and legal help"*, prototype development, scaling. **Equity-based** | **Best fit.** Matches the separately published bar of *"TRL 3 and above"* with a *"working prototype / MVP"*, and its legal/clearances help lands exactly on what is pending — incorporation, DPIIT recognition, the provisional filing |
| **iAccelerate — Acceleration** | 3–4 months; *"Post MVP stage or advanced product stage and Pre-revenue stage with scalability potential"*; refine the business model and the **investment proposition**. Program cost + success fee | **Closest on paper, wrong on timing.** Post-MVP and pre-revenue describes us exactly, and it takes no equity. But its output is investor-readiness, and with **zero confirmed users** the honest gap is a first user, not a sharper pitch |

**The trade, stated plainly:** PATHFINDER costs equity and 12–18 months; iAccelerate
costs cash and 3–4 months. I am recommending the dilutive one because the non-dilutive
one produces an artifact (an investment proposition) that we are not yet ready to use,
while PATHFINDER produces the regulatory and commercialisation help we need right now.
**Both route to the same money** — the iTNT FOUNDATION Fund takes *"no separate
application"* and is reached only *"in conjunction with the PATHFINDER incubation &
iAccelerate acceleration programs"* — so this choice does not gate the ₹40 lakh.

**This is a founder call with a dilution consequence.** An EOI is an expression of
interest, not a term sheet, so it is reversible — but decide it deliberately.

**Re-checked 2026-08-04 against `docs/BUSINESS_PLAN.md`, and the answer holds — with one
uncomfortable point worth stating.** The plan concludes our real weakness is *commercial*,
not technical: no validated ICP, no tested price, zero users. **That is
concept-validation-shaped, which is literally what BEACON is for** — *"define, validate,
and refine the participants business concepts."* So the bootcamp is aimed at our actual
gap, and dismissing it as "for people without a product" is too glib.

**It is still the wrong vehicle, for three concrete reasons:** (1) a workshop series
pitched at pre-product founders would spend most of its time on material we are past,
(2) it does **not** route to the iTNT FOUNDATION Fund — only PATHFINDER and iAccelerate
do, and (3) PATHFINDER covers the same ground more deeply and for 12–18 months instead of
a few weeks, since its own description includes *"help in preparing a business plan,
mentoring and consultancy"* and *"link innovators with … managerial experts."*

**And the decisive point against iAccelerate, restated with the plan's numbers:** its
output is an investment proposition, but `docs/BUSINESS_PLAN.md` §6 puts "1 paying
customer and a repeatable demo" at roughly **day 120** — *after* a 3–4 month accelerator
would have finished. Running it now produces a polished pitch for a hypothesis. **The
12–18 month PATHFINDER window spans Phase 0, Phase 1 and into Phase 2**, and its
"finance, clearances and legal help" lands precisely on incorporation, DPIIT recognition
and the provisional filing — all three of which are on the critical path today.

---

## Answers

**1. Name of the Registered entity**

> Individual Innovator

*Not yet incorporated — Chennai private-limited registration in progress
(`docs/itnt/plan.md` Step 0). The form's own instruction covers this case exactly. Do
**not** put a prospective company name here; it will not match anything.*

**2. What is the product or idea that your startup is working on?**

> Eldrion builds Praxis, which compiles a team's fragmented engineering knowledge — source code, pull-request
> threads, design documents and decision records — into evidence-cited claims, and those
> claims into certified skills that AI coding agents execute. The mechanism is what is
> novel: every claim's assertion is enforced to be a verbatim substring of the source it
> was drawn from, checked mechanically on every build and failing closed when it does
> not hold, so an agent cannot be handed a fabricated team convention. Every certified
> skill carries the name of the human who approved it and a hash-chained record of that
> approval, making the output an auditable governance artifact rather than a model
> output. Compilation runs on the customer's own machine with no outbound calls to any
> third-party model provider; only a sealed, tamper-evident artifact reaches hosted
> serving. Built, tested and deployed — not a concept.

*Trimmed from the description in `docs/itnt/registration_answers.md`; same facts.*

***Naming, corrected 2026-08-04.*** *The form previously opened "Praxis compiles…" while
Q3 links **eldrion.in** and the uploaded deck brands everything **Eldrion**. A reviewer
clicking between the three would have met three names for one thing. Eldrion is the company,
Praxis is the product — so the answer now says both, once, in that order.*

**3. Website or LinkedIn profile link**

> **https://www.eldrion.in/**

*Verified live 2026-08-03 (HTTP 200). `docs/itnt/registration_answers.md` already
carried this domain but flagged it unconfirmed — it resolves. **Founder: confirm it
actually describes the product**, not a placeholder landing page, before you link it;
a panel that clicks through to a coming-soon page is worse off than one that clicks a
LinkedIn profile.*

**4. Sector**

> **AI / ML**

*Primary and correct. If the field turns out to be multi-select, add **SaaS** — the
product is an AI/ML compiler delivered as B2B SaaS. Do not pick "Other".*

**5. Registered as a private limited? CIN?**

> No — not yet incorporated. Chennai private-limited registration is in progress; no CIN
> has been issued.

*Consistent with Q1. Answering "yes" or supplying a placeholder CIN is the one error on
this form that would be unrecoverable.*

**6. Name of the contact person** → **[TODO — founder input]** (Prabhakaran S.)

**7. Designation of the contact person**

> Co-Founder

*Not "CEO" or "Director" — there is no company to be a director of yet, and Q5 already
says so. **"Co-Founder", not "Founder", since 2026-08-02:** Athithya S A joined as CBO and
co-founder holding equity, working part-time alongside other work. The form has only one
contact field, so name Prabhakaran (technical, full-time) and mention the second
co-founder in the pitch deck's team slide rather than trying to squeeze two people into
one field. `docs/itnt/registration_answers.md` carries the counts —
**Co-Founders Count 2, team size 2** — for the forms that ask.*

**8. Phone number** → **[TODO — founder input]**

**9. Email** → **[TODO — founder input]**

**10. District of the Startup**

> Chennai

**11. Pitch deck upload**

> **READY.** Upload `docs/itnt/pitch_deck.html` printed to PDF (landscape, margins
> None, background graphics on), or `docs/itnt/pitch_deck.pptx` exported to PDF.

*12 slides, compiled 2026-08-04. Three things a deep-tech panel reads hardest:*

- *Slide 5 (evidence) carries only measured numbers — ruff precision 1.000 / recall 0.778,
  610 tests in the compiler and 1,217 in the client, the deployed gateway — and no user or
  customer count above zero (`docs/itnt/dpiit_application.md` §B5).*
- *Slide 6 (the open research question) is the deep-tech section and is stronger for being
  honest: the extraction ceiling on low-base-rate repositories (flask 0.058) that weak
  supervision did not close, and the fact that every labelled corpus we hold is a single
  medium (`docs/adr/ADR-0025-icp-structured-governance-prose.md`).*
- *Slide 12 lists what is not done, and every item on it now carries how it gets answered —
  the difference between a list of doubts and a list of work.*

**To produce the PDF:** open `docs/itnt/pitch_deck.html` in Chrome → Print → Destination "Save
as PDF" → Layout **Landscape** → Margins **None** → **Background graphics ON**. The deck now
forces `print-color-adjust:exact`, so the two dark slides survive even if that box is missed,
but tick it anyway.

**12. How do you want to engage** → **PATHFINDER — Incubation** (see the analysis above)

**13. Preferred hub** → **Chennai (HQ)**

---

## What this form corrects in `docs/itnt/grant_eligibility.md`

Both found in the EOI's own program descriptions, which are more specific than the
PATHFINDER page read on 2026-08-01:

1. **PATHFINDER incubation is equity-based** — *"This is an equity-based program."* The
   S-IN4 checklist recorded its instrument as "—" (incubation, no cash). Corrected there.
   That makes **three** of the iTNT/StartupTN routes dilutive, not two.
2. **iAccelerate has a program cost and a success fee**, and its published stage bar —
   *"Post MVP stage or advanced product stage and Pre-revenue stage"* — is a closer match
   to our actual stage than PATHFINDER's. It was not assessed in S-IN4 at all, because
   the FOUNDATION Fund page named it only in passing.

**Unchanged and re-confirmed:** the FOUNDATION Fund is reachable only through these
programs, so this EOI is the entry point to the whole iTNT stack.
