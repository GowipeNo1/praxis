# iTNT Innovation Portal — Startup Registration (live form answers)

*Form: `https://itnthub.tn.gov.in/innovation-portal/registrations/startup/`*
*Prepared 2026-07-28, fields captured directly from the live portal. Same rule as
`docs/yc/application_form_2026_fall.md`: every value is either verified in-repo or
flagged **[TODO — founder input]**. Nothing here has been submitted — this is the
source-of-truth draft to paste into the form yourself.*

---

## Section 1 — Startup Details

| Field | Value | Note |
|---|---|---|
| Name of the Legal Entity | **[TODO — blocked on incorporation]**; applied for as **Eldrion Labs Private Limited** (fallback **Eldrion Tech Private Limited**) | Paste the name **exactly as issued on the Certificate of Incorporation**, not the one applied for — if MCA approves the fallback, or the CA amends either, this field must follow the certificate. A mismatch with the registration document is the one field that has to be exact. Name choice recorded 2026-08-04; see `docs/itnt/incorporation_brief.md`. |
| Type of Legal Entity | **[TODO — founder decision]**, likely *Private Limited Company* | Standard for a VC-fundable Indian startup; confirm with whoever is handling the Chennai registration. |
| Co-Founders Count | **2** | Prabhakaran S. (technical, full-time) and Athithya S A (CBO, holds equity), recorded 2026-08-02. If the form counts co-founders *excluding* the primary founder, this is **1** — check the field's intent before submitting. Agreed split (2026-08-02): **Prabhakaran S. 70%, Athithya S A 20%, ESOP pool 10%** — **agreed, not executed**; nothing is issued until incorporation. Legal name confirmed 2026-08-03: **Athithya S A** (matches the IEEE author record). Citizenship is no longer blocking for the iTNT FOUNDATION Fund's *"Indian promoters ≥51%"* line — Prabhakaran's 70% clears it alone — but a form asking for each promoter's details will still want it. |
| Team size | **2** | Two co-founders. **Athithya S A works part-time, alongside other work** — if the form asks for full-time-equivalent headcount rather than people, that is **1**, and the difference is worth reading the field for rather than guessing. |
| Funding request amount (USD) | **[TODO — founder decision]** | Anchor to the R&D grant ceiling if this feeds the TNDTSP track: ₹10 lakh/yr (≈$12,000) lab reimbursement + up to ₹15 lakh (≈$18,000) product-dev subsidy ≈ **$25,000–30,000** combined first-year ask. This is a suggested anchor, not a number to paste blindly — decide based on what you're actually asking iTNT for at this stage. |
| Year of establishment | **2026** | Earliest git history in the praxis/eldrion-os repos is 2026-07-13; three months full-time since May 2026 per the YC application. |
| DPIIT Number | **[TODO — blocking]** | Get DPIIT Recognised Startup status first (fast track, weeks not months — see `docs/itnt/plan.md`). |
| Legal Entity Identification Number | **[TODO — founder input]** | Issued with company registration. |
| Proof of Registration | **[TODO — upload]** | Certificate of Incorporation once issued. |
| Description | See below | |
| State | **Tamil Nadu** | |
| District | **Chennai** | |
| Address of the Legal Entity | **[TODO — founder input]** | Registered office address. |
| Area of interest | **AI / ML** | Primary. If multi-select is supported, add **SaaS** and **IT & ITES** — Praxis is an AI/ML compiler product delivered as SaaS, and "Enterprise Applications" (the TNDTSP policy's own sector list) maps closest to these two portal categories, since the portal's list doesn't have an exact "Enterprise Applications" option. |
| Preferred Investment Stage | **Pre-Seed** | Per YC application: bootstrapped, no funding raised. |
| Funds Raised | **Bootstrap** | Same. |
| Primary Business model | **B2B** | Per-seat SaaS aimed at tech leads/architects; per `docs/yc/application_form_2026_fall.md`. |
| Incubator Associated | *(leave blank, or note "applying to iTNT PATHFINDER")* | No prior incubator. |
| Educational Institution Associated with Incubation | *(leave blank)* | Not applicable unless there's a university tie you want noted. |
| What are the Support Received from Incubator | *(leave unchecked — no incubator yet)* | |
| Client & Customer size | **0** | Zero paying customers today, and **zero confirmed users**. Praxis was sent to a prospective design partner (Kenesis) on 2026-07-28, but installation and usage have never been verified — `docs/SPRINTS.md` still records that onboarding as open. "0" is the only defensible answer; do not upgrade it to "less than 5" on the strength of a delivery. |
| Revenue Stage | **Pre-Revenue** | No revenue. |
| Development Stage | **"Validating an Investable Market"** | Not "Idea Validation" — the product is built, tested, and deployed (see achievements below), which undersells at "Idea Validation." Not "Moving Beyond Early Adopters" either — that overclaims, since there are zero paying customers yet. "Validating an Investable Market" is the honest middle: a working product, first design partner starting, market fit not yet proven. |
| Notable Achievements and Outcomes | See below | |
| Verification Document for Development Stage | **[TODO — upload]** | Could be a screenshot of the deployed gateway `/health` check, or the faithfulness suite CI badge/log — something that substantiates "built and deployed," not just described. |

---

## Description field (free text)

> Eldrion is a company brain — one your AI agents obey, not one your people query.
> It compiles a team's fragmented knowledge — code, PR threads, docs, decisions —
> into evidence-cited claims, then into certified skills that AI agents execute.
> Every claim's assertion is a verbatim substring of its source (mechanically
> checked, fail-closed), and every certified skill carries the name of the human
> who approved it. Not search, not a chatbot — a compiler with a certification gate.

*(Trimmed from the YC "what is your company going to make" answer in
`docs/yc/application_form_2026_fall.md` — same facts, shorter for a form field.)*

---

## Notable Achievements and Outcomes field (free text)

> Full extract → judge → distill → certify → seal → serve loop built, tested, and
> deployed. Proven on messy public data: 40 `astral-sh/ruff` GitHub threads / 992
> turns → 342 evidence-cited claims across 38 topics, every claim a verbatim
> substring of its source with a permalink; precision 1.000 / recall 0.778 on a
> 24-span hand-labeled holdout. Hosted serving gateway live on Google Cloud Run
> with per-user GitHub auth (cross-tenant access verified to return 403). 597 tests
> passing in the kernel repo (verified 2026-08-02) and 1,217 in the client repo
> (2026-08-02); faithfulness suite 38/38 with the real-data invariant
> running, not skipped. Self-audited: a 69-agent adversarial review of the demo path
> found 46 defects, all 46 independently re-verified as closed and published in-repo.
> Praxis was sent to a prospective design partner (Kenesis) on 2026-07-28;
> **installation and usage are not confirmed, so no design partner may be described
> as onboarded or active.**

*(Verbatim facts from `docs/yc/application_form_2026_fall.md`'s "How far along are
you?" section — trimmed to the achievements, not the full narrative.)*

---

## Section 2 — Give us more information about your startup

| Field | Value | Note |
|---|---|---|
| Founder Name | **Prabhakaran S.** | |
| Email | **[founder's own — already known to the founder]** | |
| LinkedIn Profile Link | **[TODO — founder input]** | |
| Mobile | **[TODO — founder input]** | |
| Gender | **[founder's own choice]** | Not for me to fill in. |
| Website Link | **eldrion.in** | Per YC application notes — confirm this is a live product page, not just a landing page, before submitting (the YC doc flagged the same ambiguity). |
| Company LinkedIn | **[TODO — founder input]** | |
| Video link | **[TODO]** | Could reuse the founder video once recorded for YC (`docs/yc/founder_video_script.md`) if the content is generic enough, or the same blocking item applies here too. |
| Pitch deck (PDF) | **[TODO — build]** | Outline in `docs/itnt/plan.md`. |
| Company logo (PNG) | **[TODO — upload existing asset if one exists]** | |

---

## Before you submit

1. DPIIT number and legal entity name are the two fields most likely to block
   submission or force a resubmission if guessed — don't fill either until
   they're real.
2. Development Stage: I recommended "Validating an Investable Market" over "Idea
   Validation" because the latter meaningfully undersells verified work — but this
   is the one field where a wrong choice in either direction (under- or
   over-claiming) costs credibility with a technical reviewer. Sanity-check it
   yourself against the dropdown's full list in `docs/itnt/plan.md`'s source
   capture.
3. Nothing in this file has been entered into the live form — paste it yourself
   once the TODOs are resolved.
