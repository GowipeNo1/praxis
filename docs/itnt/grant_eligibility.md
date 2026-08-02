# India funding & incubation targets — verified eligibility checklist (S-IN4)

*Prepared 2026-08-01. **Nothing here has been applied to.** Every criterion below was
read from the program's own published page on 2026-08-01, not from the earlier internal
report — S-IN4's Gate specifically warns that report "may be stale or imprecise", and
**it is: three of the five targets are described wrongly in `docs/SPRINTS.md`**, and a
fourth could not be found to exist at all. Corrections are collected at the end.*

**Our real status**, which every verdict is measured against, and which is what the
earlier report assumed rather than checked:

| Fact | Source |
|---|---|
| **Not incorporated.** Chennai registration in progress | `docs/itnt/plan.md` Step 0 |
| **No DPIIT recognition.** Application drafted, not filed, not granted | `docs/itnt/dpiit_application.md` |
| **Deep-tech attribute (iv) does not hold** — no high capital or infrastructure requirement | `docs/itnt/dpiit_application.md` Part B |
| Pre-revenue, **zero paying customers and zero confirmed users** | `docs/itnt/registration_answers.md` |
| **Two co-founders** (one part-time); team size 2; bootstrapped | `docs/itnt/registration_answers.md` |
| **Working prototype / MVP, deployed and tested** — 597 tests pass, faithfulness invariant runs on real data | `tests/test_conversation_faithfulness.py` |
| Patent technical disclosure **drafted, not filed** | `docs/patent/PROVISIONAL_DISCLOSURE.md` |
| Software product; **not a manufacturing enterprise** | `docs/yc/positioning.md` |

**Summary**

| Target | Ceiling | Instrument | Verdict |
|---|---|---|---|
| iTNT PATHFINDER | incubation, 12–18 mo | **equity-based** | **Apply** — the only target whose published criteria are met today |
| iTNT iAccelerate | acceleration, 3–4 mo | program cost + success fee | **Apply** — post-MVP/pre-revenue is its exact stated bar |
| iTNT FOUNDATION Fund | ₹40 lakh | **CCPS / direct equity** | **Blocked** — no separate application exists |
| R2S Grant | *claimed* ₹25 lakh | unknown | **Unverified** — no such program located |
| StartupTN TANSEED | ₹10 lakh (our band) | **equity-linked, 3% stake** | **Blocked** — window closed 30 Jan 2026 |
| EDII-TN IVP | ₹3 lakh / ₹7 lakh | grant + co-finance | **Blocked** — three unresolved fit questions |
| IITMIC / TECHPIONEER | ₹50 lakh | grant, no equity | **Blocked** — closed, and growth-stage |

---

## iTNT PATHFINDER — incubation (the entry point for everything else at iTNT)

**Source:** `https://itnthub.tn.gov.in/pathfinder-details.html` (checked 2026-08-01)

**Verdict:** **Apply**. This is the one target on the list whose published criteria we meet
as of today, and it is a prerequisite for the FOUNDATION Fund below, so it is the first
action of the whole S-IN4 set.

| Published criterion (verbatim) | Our position |
|---|---|
| *"TRL 3 and above - idea validated tech startups"* | **Met.** The compile → certify → seal → serve pipeline is deployed and tested (`tests/test_conversation_faithfulness.py` runs the invariant against 992 real chunks, not fixtures) |
| *"working prototype / MVP / scalable product"* | **Met** — well past MVP |
| *"Deep-tech and emerging-tech ventures ready to scale"* | **Partially.** Deep/emerging tech, yes; *"ready to scale"* with zero confirmed users is a claim to make carefully |

What it provides, per the page: mentorship, product and market-strategy support, labs
and co-working, *"Funding opportunities and investor connections"*, and — the load-bearing
line — *"Opportunity to access iTNT Foundation Fund"*.

**Apply via:** the *Register Now* form linked from the page
(`https://forms.office.com/r/yqDVU3rQj1`). No cohort deadline is published. **Answers
drafted: `docs/itnt/itnt_eoi_answers.md`.**

**Corrected 2026-08-02 from the EOI form's own program descriptions**, which are more
specific than this page: **(1) PATHFINDER incubation is *"an equity-based program"***,
so the instrument row above said "—" wrongly and **three** iTNT/StartupTN routes are
dilutive, not two. **(2) iAccelerate was never assessed here** — it is a 3–4 month
acceleration program with a **program cost and success fee** (not equity) whose stated
bar, *"Post MVP stage or advanced product stage and Pre-revenue stage with scalability
potential"*, matches our actual stage more exactly than PATHFINDER's does. Both route to
the FOUNDATION Fund. **(3) The EOI accepts "Individual Innovator"** where no entity
exists yet, so **incorporation is not a prerequisite for this application** — which is
what makes it the one actionable target.

**Two things the page does not say, so do not assume either:** it states no entity-type
requirement and no DPIIT requirement. But the separate iTNT **Innovation Portal**
registration form does carry a `DPIIT Number` field and a Proof-of-Registration upload
(`docs/itnt/registration_answers.md`), so confirm which of the two flows PATHFINDER
actually routes through before assuming incorporation is not needed yet.

## iTNT FOUNDATION Fund — up to ₹40 lakh, and it is equity

**Source:** `https://itnthub.tn.gov.in/foundation_fund.html` (checked 2026-08-01)

**Verdict:** **Blocked**, on two independent things.

**First, and this is the correction that matters most: it is not a grant.** The page
names the instruments as **Compulsory Convertible Preference Shares (CCPS) or direct
equity**, valuation case-by-case. `docs/SPRINTS.md` files every S-IN4 target as capital
that does not dilute; that framing is wrong for this one and for TANSEED below.

**Second: there is no way to apply for it directly.** *"Applications would be received
in conjunction with the PATHFINDER incubation & iAccelerate acceleration programs of
iTNT Hub. No separate application would be entertained."* So this is downstream of
PATHFINDER, not a parallel track.

| Published criterion (verbatim) | Our position |
|---|---|
| *"registered in Tamil Nadu and registered as a Private Limited Company (under Companies Act 2013)"*; 30 days given to convert | **Blocked on incorporation** |
| *"work towards innovation, development or improvement of products or processes with a high potential of employment generation or wealth creation"* | **Met** — same limb as G.S.R. 108(E) para 1(a)(iv), already answered in `docs/itnt/dpiit_application.md` |
| *"should not have been formed by splitting up, reconstruction of a business already in existence or as a Subsidiary/Joint Venture/Associate of another Company"* | **Believed met** — [TODO — founder confirm], no predecessor entity |
| *"Applicant must be an Indian startup"*; Indian promoters ≥ 51% shareholding | **Met, and it does not depend on the second co-founder.** Agreed split (2026-08-02): **Prabhakaran S. 70%, Athithya S A 20%, ESOP pool 10%.** Prabhakaran alone is an Indian promoter holding **70% ≥ 51%**, so the limb clears on his holding regardless of Athithya S A's citizenship. *Two caveats for whoever fills the form: the split is **agreed, not executed** — nothing is issued until incorporation — and if the **10% ESOP pool is unissued** at the time of filing, the issued cap table is 70/20, i.e. **77.8% / 22.2%**, which clears the limb by a wider margin, not a narrower one.* |

## R2S Grant — could not be verified to exist

**Source:** searched `https://itnthub.tn.gov.in/` and the open web on 2026-08-01;
**no page found.** (checked 2026-08-01)

**Verdict:** **Unverified**. `docs/SPRINTS.md` lists an "R2S Grant (up to ₹25L, needs a
research/spin-out angle)". Two targeted searches — one scoped to the iTNT site, one
general, including the expansion *"Research to Startup"* — located **no such scheme, no
published criteria, and no ₹25 lakh ceiling** anywhere. This is exactly the failure the
S-IN4 Gate anticipated, so the number is **not** carried forward.

What does verifiably exist at iTNT in that neighbourhood, none of which is "R2S": the
**Technology Product Design Scheme**, the **Tamil Nadu Technology Transfer Facilitation
Centre (TNTTFC)**, and a *"Government as Early Adopter Programme"* with a **₹25 crore**
annual allocation for pilots and proof-of-concept deployments. The last is a plausible
origin for the report's figure — ₹25 crore misread as ₹25 lakh — but that is a guess and
is recorded as one.

**Action:** ask iTNT directly what R2S refers to, or drop it. **Do not draft an
application against a program whose criteria nobody has read.**

## StartupTN TANSEED — window closed, and it takes 3%

**Source:** `https://startuptn.in/` programme listings and the published TANSEED
guidelines at `https://villgro.startuptn.in/assets/pdf/TANSEED-Challenge-Guidelines.pdf`
(checked 2026-08-01)

**Verdict:** **Blocked**. **TANSEED 8.0's application window closed 30 January 2026** and no
successor cohort is announced. Repeat cohorts are the norm, so this is a watch item, not
a dead one.

**Amount, corrected:** up to **₹10 lakh** for most sectors, up to **₹15 lakh** only for
**Green Tech, Rural Impact and Women-led** startups. Praxis is none of those three, so
the honest ceiling here is **₹10 lakh**, not the "₹10–15L" band `docs/SPRINTS.md` quotes
as if both applied.

**Instrument, corrected:** an **equity-linked grant with a 3% support stake to
StartupTN** — dilutive, like the FOUNDATION Fund.

| Published criterion | Our position |
|---|---|
| Proof of Concept or MVP | **Met** |
| Registered with StartupTN **and Startup India** | **Blocked** — Startup India registration is DPIIT recognition, which we do not hold (`docs/itnt/dpiit_application.md`) |
| Private Limited or LLP (conversion plan accepted) registered in Tamil Nadu | **Blocked on incorporation** |
| Applicant an Indian citizen | **Met** |
| Innovation / commercialisation with employment, social-impact or wealth-creation potential | **Met** |

**This confirms the sequencing already recorded in `SHARED_TASK_NOTES.md`:** DPIIT
recognition is upstream of TANSEED, not parallel to it.

## EDII-TN Innovation Voucher Programme — ₹3 lakh and ₹7 lakh, not ₹5 lakh

**Source:** `https://www.editn.in/Web-IVP` (checked 2026-08-01)

**Verdict:** **Blocked** — on incorporation, and on three fit questions that one email to
EDII-TN would settle. It is **not** a flat no: *"Deep technology"* appears in the
programme's own focus-sector list.

**Amounts, corrected.** Two vouchers: **Voucher A up to ₹3 lakh** (idea → working
prototype) and **Voucher B up to ₹7 lakh** (commercialisation of a validated
innovation). `docs/SPRINTS.md`'s "up to ₹5L" matches neither.

**The patent-filing claim is unsupported.** `docs/SPRINTS.md` says the IVP is
"R&D/prototyping/patent-filing cost support — this one may fund S-IN1's attorney review
directly". **EDII-TN's own page says nothing about patent or IP filing costs**; it
describes prototype development and commercialisation. Until EDII confirms otherwise,
**do not plan the provisional-patent attorney spend against this programme.**

| Published criterion (verbatim) | Our position |
|---|---|
| *"a manufacturing MSME/ Startups"* | **Unresolved question 1** — we are a software startup, not a manufacturer; whether the "/Startups" limb is independent of "manufacturing" is not stated |
| *"registered and located in Tamil Nadu"* | **Blocked on incorporation** |
| *"Willing to co finance the innovation investment as per IVP norms"* | **Unresolved question 2** — the co-finance percentage is not published |
| *"CIBIL score of 750 or more (if applicable)"* | **[TODO — founder]** |
| *"Should not have any prior contract with Knowledge Partner"* | **Met** — no such contract exists |
| Knowledge Partner supports *"pre-development and product or process development activities"* | **Unresolved question 3** — the page does not say whether engaging one is mandatory; if it is, a partner institution must be lined up first |

## IIT Madras Incubation Cell + TECHPIONEER — two different things, one closed

**Source:** `https://rtbi.in/incubationiitm/incubation/apply.html` for incubation, and
the TECHPIONEER listing at
`https://www.startupgrantsindia.com/techpioneer-grant-program-at-iit-madras-incubation-cell-317`
(checked 2026-08-01)

**Verdict:** **Blocked** for the TECHPIONEER grant; the incubation route beneath it is open
on a rolling basis and is the realistic near-term action once the entity exists.

**TECHPIONEER**, run with the School of Innovation & Entrepreneurship and supported by
HDFC Bank Parivartan: **up to ₹50 lakh**, with structured IITMIC incubation support and
**no equity taken for the grant (subject to terms)** — the only genuinely non-dilutive
instrument on this whole list, and worth noting for that reason alone. It is **listed as
Closed** as of 2026-08-01, and it targets **growth-stage** deep-tech startups. With zero
revenue and zero confirmed users we are not growth-stage, so **the stage bar, not just
the window, is the blocker.**

**IITMIC incubation itself** takes a rolling e-application and business plan to
`office@incubation.iitm.ac.in`, covering seven stated components: the problem solved,
value proposition, differentiating technology or business-model innovation, revenue
model and pricing, sales and marketing strategy, management team and advisors, and
financial projections including cashflow, funding needs and break-even. Most of that is
already written and verified — reuse `docs/yc/positioning.md` and the progress narrative
in `docs/yc/application_form_2026_fall.md` rather than drafting fresh.

**Correction:** `docs/SPRINTS.md` says the IITMIC application is "gated on DPIIT
recognition existing first". **No published IITMIC criterion says that** — the page
states no entity type, no stage bar, no DPIIT requirement, no equity or fee terms at
all. DPIIT recognition is genuinely upstream of TANSEED and of the iTNT portal
registration; it has not been shown to be upstream of IITMIC.

---

## Corrections this checklist makes to `docs/SPRINTS.md`'s S-IN4 section

Recorded explicitly because the Gate asked for criteria "not [from] this session's
report", and four of the five entries did not survive that check:

1. **"non-dilutive capital"** — wrong for two of the five. The iTNT FOUNDATION Fund is
   **CCPS or direct equity**; TANSEED is an **equity-linked grant taking a 3% stake**.
   Only TECHPIONEER and the EDII vouchers are non-dilutive.
2. **"R2S Grant (up to ₹25L)"** — **no such program could be located.** Unverified.
3. **"EDII Innovation Voucher Programme (up to ₹5L … may fund S-IN1's attorney review
   directly)"** — the amounts are **₹3 lakh and ₹7 lakh**, and **patent-filing support is
   not mentioned anywhere on EDII-TN's page.**
4. **"TANSEED (₹10–15L early-stage)"** — ₹15 lakh applies only to Green Tech, Rural
   Impact and Women-led startups. Our band is **₹10 lakh**.
5. **"IITMIC … gated on DPIIT recognition existing first"** — **not supported** by any
   published IITMIC criterion.
6. **Confirmed as written:** the iTNT FOUNDATION Fund does require iTNT incubation
   first — in fact more strictly than the report suggested, since *no separate
   application is entertained at all.*

## Sequence this produces

1. **Now, unblocked:** apply to **iTNT PATHFINDER** — the only target we already
   qualify for on its published criteria, and the gate to the FOUNDATION Fund.
2. **On incorporation:** file DPIIT ordinary recognition
   (`docs/itnt/dpiit_application.md` Part A). It unblocks TANSEED and the iTNT
   Innovation Portal registration, and it qualifies the patent startup fee schedule.
3. **One email each, before any drafting:** EDII-TN (the three IVP fit questions), and
   iTNT (what R2S is, if anything).
4. **Watch, do not draft:** TANSEED's next cohort; TECHPIONEER's next window — and
   revisit TECHPIONEER's growth-stage bar only when there are real users to point at.
5. **Not yet:** the TNDTSP Deep Tech R&D Grant. Its own blocker is unchanged and is
   recorded in `docs/itnt/plan.md` and `docs/itnt/dpiit_application.md` — the deep-tech
   capital-and-infrastructure limb does not hold, and the honest fix is a held-out
   ranker result, not a better application.

**Standing rule for every application drafted from this file:** no status is claimed
before the authority grants it, no user or customer count above zero, and no probe is
described as a shipped feature (`CLAUDE.md` invariant 3;
`docs/itnt/dpiit_application.md` §B5 carries the full list).
