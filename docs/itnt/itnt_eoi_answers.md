# iTNT Hub EOI — Bootcamp / Incubation / Acceleration (live form answers)

*Form captured 2026-08-02. **Nothing has been submitted.** Same rule as
`docs/itnt/registration_answers.md`: every value is either verified in this repo or
flagged **[TODO — founder input]**. Paste these yourself.*

**The one blocker: Q11 wants a pitch deck and no deck exists.** Only an outline does
(`docs/itnt/plan.md`, "Pitch deck outline", 8–10 slides ordered for a deep-tech reader).
Everything else below is answerable today. **Do not submit until the deck is built** —
Q11 is the only field with an upload that cannot be faked or deferred.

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
| **BEACON — Bootcamp** | *"define, validate, and refine the participants business concepts"*, nominal fee | **No.** This is for a concept still being defined. The pipeline is built, deployed and tested (596 tests, `tests/test_conversation_faithfulness.py`). Applying here would undersell badly |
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

---

## Answers

**1. Name of the Registered entity**

> Individual Innovator

*Not yet incorporated — Chennai private-limited registration in progress
(`docs/itnt/plan.md` Step 0). The form's own instruction covers this case exactly. Do
**not** put a prospective company name here; it will not match anything.*

**2. What is the product or idea that your startup is working on?**

> Praxis compiles a team's fragmented engineering knowledge — source code, pull-request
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

**3. Website or LinkedIn profile link**

> **[TODO — founder input]**

*No marketing website exists. The deployed gateway is infrastructure, not a company
page, and linking it invites questions about a health endpoint rather than the product.
**Your personal LinkedIn is the honest answer here** unless you want to stand up a
one-page site first.*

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
says so. **"Co-Founder", not "Founder", since 2026-08-02:** Athithya joined as CBO and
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

> **[TODO — BLOCKING].** No deck exists.

*The outline is in `docs/itnt/plan.md` (8–10 slides: problem → what we built → evidence
→ the open research question → team → ask). Two things must be right in it before it
goes to a deep-tech panel, and both are already settled in this repo:*

- *Slide 3 (evidence) carries only measured numbers — ruff precision 1.000 / recall
  0.778, 596 tests, the deployed gateway — and no user or customer count above zero
  (`docs/itnt/dpiit_application.md` §B5).*
- *Slide 4 (the open research question) is the deep-tech section and is stronger for
  being honest: the extraction ceiling on low-base-rate repositories (flask 0.058) that
  weak supervision did not close, and the fact that every labelled corpus we hold is a
  single medium (`docs/adr/ADR-0025-icp-structured-governance-prose.md`).*

*Say the word and I will build the deck from that outline.*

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
