# Incorporation brief — what the CA/CS needs for Eldrion (Chennai, Pvt Ltd)

*Prepared 2026-08-03. Hand this to whoever is filing SPICe+. **Values marked verified are
from this repository; everything else is [TODO — founder] and must not be guessed.***

> **I am not a CA, CS or lawyer.** This is a preparation checklist, not advice. Your
> filing professional is the authority on every item below, and Indian company law
> changes. Confirm each point with them rather than relying on this document.

---

## Part 1 — the standard SPICe+ inputs

| Item | Value | Status |
|---|---|---|
| Proposed company name (2 options, in order) | **1. Eldrion Labs Private Limited**<br>**2. Eldrion Tech Private Limited** | Founder choice, 2026-08-04. Both end in "Private Limited" as s.4(1)(a) requires. **[TODO — founder]:** confirm whether these have already been checked against the MCA name database and a trademark search (classes 9 and 42), or whether the CA still needs to run both |
| Entity type | **Private Limited Company** | Founder decision, already the intent |
| Registered office (Chennai) | **[TODO — founder]** | Needs proof: utility bill ≤ 2 months old, rent agreement, and NOC from the owner |
| Authorised / paid-up capital | **[TODO — founder]** | Keep paid-up small; authorised capital drives stamp duty |
| Main objects clause | **draft below** | Must cover what you actually do, including hosted serving and IP licensing |
| NIC code | likely **62011** (computer programming) or **5820** (software publishing) | **[Confirm with CA]** — the code affects later classifications |
| Number of directors | **2** — Prabhakaran S., Athithya S A | Meets the Pvt Ltd minimum of 2 exactly. There is no slack: if one cannot be a director, the filing stalls |
| Number of shareholders | **2** | Minimum 2, maximum 200 |
| Financial year end | **31 March** | Standard |

**Name rules, checked against MCA's own documents** (*Instruction Kit for webform SPICe+
Part A* and *Advisory for Stakeholders for Name Reservation and Incorporation of Company
and LLP*), not from memory:

- **Write "Private Limited" in full.** The instruction kit is explicit: *"No abbreviation
  'PVT', 'PVT.' or '(P)' shall be allowed after the name of the company. No abbreviation
  'LTD', 'LTD.' 'ltd' shall be allowed."* So the field takes **Eldrion Labs Private
  Limited** — **"Eldrion Labs Pvt Ltd" would be rejected as typed.**
- **"Inc." is banned twice over.** Beyond s.4(1)(a) requiring the "Private Limited"
  ending, the advisory lists **Inc.** by name among words a proposed name must not
  include, under **Rule 8A(1)(j)** — alongside LLP, GmbH, PLC, PTE, Sdn, AG. This is why
  "Eldrion Inc" was dropped.
- **Two names may be proposed; at least one is mandatory.** Max 75 characters.
- **A corrected note on the Labs/Tech pair.** An earlier draft of this brief said the two
  would "fail together" because Rule 8A treats added generic words as non-distinguishing.
  **That was overstated.** Rule 8(2)'s prohibition list covers plural/singular, tense,
  word order, Hindi/English translation and adding a place name — **it does not ban
  adding a differentiating word.** Advisory item 18 goes further and allows it: an
  appended word *"may be treated as distinguishable, provided that such word denotes a
  separate object, activity, or field"*, with the worked example
  *Kalpvriksha Institute Private Limited* → *Kalpvriksha **Education** Institute Private
  Limited* → **approved**. So if an "Eldrion" already exists, Labs/Tech are **a
  discretionary call by the CRC, not an automatic rejection** — weaker as a fallback than
  two unrelated names, but not the dead end previously stated. `Praxeon` and `Veldrion`
  remain the shortlisted third names.
- **Trademark check is narrower than expected.** Only a **Registered Word Mark** counts
  for Rule 8A(1)(b) — Device and Label marks do not, and need no NOC. Match your **NIC
  code to the trademark class** and search `tmsearch.ipindia.gov.in`. If a registered
  word mark exists in the same class with similar objects, you need an NOC from its
  holder, bearing their DSC and quoting the class and application number.
- **NIC codes: up to three, and the first one matters permanently.** The advisory states
  the first NIC *"will be treated as the main object of the company and will also form
  part of the CIN"*. **NIC and the objects clause must be consistent with each other** —
  an objects clause that does not match the NIC is a rejection ground in its own right.

**The clock, once the name is approved:** reserved for **20 days**; the SPICe+ Part A fee
is **₹1,000**; the **SRN is cancelled if the fee is unpaid within 7 days** of generation;
and a resubmission must happen within **T+15 days** of being marked "Resubmission
Required", using **the same user ID** that filed it. Extensions cost ₹1,000 (20→40 days),
₹2,000 (40→60) or ₹3,000 (20→60). Part A is processed in **Non-STP mode** — a human at
the CRC reviews it, so turnaround is not instant.

**Per director / shareholder, for both of you:** DIN (applied within SPICe+ if not held),
DSC (mandatory, get this first — it gates everything), PAN, Aadhaar, passport-size photo,
identity proof, address proof ≤ 2 months old, email, mobile, date and place of birth,
nationality, occupation, educational qualification, and a declaration of directorships in
any other company.

**One thing to raise explicitly:** Athithya S A is a **final-year student at SRM Institute
of Science & Technology**. A student can ordinarily be a director and shareholder — the
bar is 18+ and not disqualified — but **say it to the CA up front** rather than have it
surface later, and check whether his college has any rule about holding a directorship
while enrolled.

## Part 2 — the three things that are easy to get wrong here

These are specific to Eldrion, and each is much cheaper to fix now than after
incorporation.

### 1. The ESOP pool is not a shareholder — do not file it as one

The agreed split is **Prabhakaran S. 70% / Athithya S A 20% / ESOP pool 10%**. An ESOP
pool is **not** a person and cannot hold shares at incorporation. In practice the company
is incorporated with the two founders holding **100% between them** — on a 70:20 ratio
that is **77.78% / 22.22%** — and the 10% pool is created afterwards by board and
shareholder resolution, diluting both founders pro rata back to roughly 70/20.

**Ask the CA to confirm which structure they will file and get it in writing**, because a
cap table filed as "70/20 with 10% unissued" and one filed as "77.78/22.22" are different
documents, and the difference matters the first time an investor runs diligence.

### 2. Assign the IP to the company at incorporation — this is the big one

**Every line of production code was written before the company existed**, by
Prabhakaran S. as an individual. On incorporation the company does **not** automatically
own it. Without a written **IP assignment deed** from each founder to the company:

- the company owns nothing it is built on;
- **the DPIIT deep-tech limb "owns or is in the process of creating significant novel IP"
  becomes false for the company** (`docs/itnt/dpiit_application.md` Part B, attribute iii);
- the provisional patent application would be filed by the wrong applicant, or need a
  later assignment recorded — avoidable cost and an avoidable gap in the chain of title;
- it is the single most common finding in early-stage diligence.

**Ask for founder IP assignment deeds to be executed at, or immediately after,
incorporation**, covering all pre-incorporation work. Also confirm the correct applicant
for the provisional patent: the company, once it exists.

### 3. Founders' agreement with vesting, before shares are issued

The split is **agreed, not executed**. Nothing is issued yet, which makes this the
cheapest moment in the company's life to attach **vesting** — the standard shape is 4
years with a 1-year cliff. Doing it now is a clause in a founders' agreement; doing it
later is a share transfer against a real valuation, with tax and paperwork attached.

Given one co-founder is part-time and finishing a degree, consider tying a portion to
going full-time after graduation. This protects both of you, and it is normal.

## Part 3 — objects clause, draft wording to give the CA

> To design, develop, license and provide software and software-as-a-service products
> that compile an organisation's technical documentation, source code, and development
> records into structured, evidence-linked knowledge artifacts; to develop and license
> associated tooling, machine-learning models and hosted services; to carry on research
> and development in software engineering, information retrieval and artificial
> intelligence; and to acquire, hold, protect, license and commercialise intellectual
> property arising from the foregoing.

*Adapted from the verified business description in `docs/itnt/registration_answers.md`.
Ask the CA to widen it if anything reads too narrowly — a narrow objects clause is
annoying to amend later.*

## Part 4 — sequence after the CIN is issued

Recorded because doing these in the wrong order wastes money:

1. **Incorporation** → CIN, PAN, TAN, bank account.
2. **Founder IP assignment deeds** + founders' agreement with vesting (Part 2).
3. **DPIIT recognition** — ordinary. Draft ready at `docs/itnt/dpiit_application.md`
   Part A; filed on the National Single Window System. Needs the Certificate of
   Incorporation.
4. **Provisional patent** — disclosure drafted at `docs/patent/PROVISIONAL_DISCLOSURE.md`,
   **not filed**. File *after* DPIIT recognition: recognition is what qualifies the
   startup fee schedule on Form 28. Filing first is money spent for nothing.
5. **iTNT Innovation Portal registration** — needs the DPIIT number.

**The iTNT PATHFINDER EOI does not wait for any of this** — it accepts "Individual
Innovator" (`docs/itnt/itnt_eoi_answers.md`). Submit it now; incorporation only gates the
FOUNDATION Fund downstream of it.

## Part 5 — facts about the business, if the CA asks

All verified in this repository as of 2026-08-03:

- **Stage:** pre-revenue, bootstrapped, **zero paying customers and zero confirmed users**.
- **Funding raised:** none.
- **Team:** 2 (both co-founders; one part-time).
- **Product:** built, tested and deployed — 610 tests pass in the compiler repository and
  1,217 in the client; a hosted gateway runs on Google Cloud Run with per-user
  authentication.
- **Prior entity:** none. The company is **not** formed by splitting up or reconstruction
  of an existing business — confirm this on the form; it is an eligibility condition for
  both DPIIT recognition and the iTNT FOUNDATION Fund.
- **Existing IP registrations:** none granted, none filed.
