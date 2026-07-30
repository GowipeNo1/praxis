# ADR-0016 — zk-MCP security gateway: probe the threat model before the cryptography

## Status

**Accepted and Phase 0 run (2026-07-30, S-IN3b)** — Phase 0 **did not succeed**; see Gate result below for the measured numbers and the exact payload classes a deterministic filter cannot separate. Proposed (2026-07-29). Companion to ADR-0015; same founder decision to bring forward Year-2-or-later research as a bounded Year-1 probe. Not baselined RED — this ADR scopes the question, it does not authorize implementation.

## Context

The rejected blueprint (`SESSION_NOTES_2026-07-29.md`) proposed a proxy between local dev environments and external LLM providers that intercepts agent tool-call payloads, checks them against DLP policy, and generates a zero-knowledge proof of compliance without exposing raw source to the provider.

Before scoping any zero-knowledge cryptography, the reuse ladder (`CLAUDE.md` invariant 5) requires asking a cheaper question first: **does this threat model need a zero-knowledge proof at all, or does a deterministic policy filter already solve it?** ADR-0006 already keeps compilation local and serves only the sealed artifact — that data path is closed. The threat this gateway targets is a *different* one: an agent's live tool-call payload (during use, not during compile) leaking sensitive content to whichever external LLM the agent is talking to. That's a request-inspection problem, not obviously a cryptographic-proof problem.

## Decision

**Phase 0 (this ADR's scope): does a deterministic gate suffice?**

1. Define a concrete, testable threat: an agent tool-call payload containing raw file content or credentials beyond what a certified skill's scope permits.
2. Build a bounded test set — N known-bad payloads (should be blocked) and N known-good payloads (should pass) — drawn from realistic MCP tool-call shapes.
3. Test whether a deterministic policy filter (allow/deny rules on payload shape and content patterns, no cryptography) catches all bad payloads without false-positiving on good ones.

**Only if Phase 0 fails** — i.e., the distinction between "safe to send" and "not safe to send" genuinely can't be made deterministically and needs a proof that a hidden policy was honored without revealing the policy or the payload — does a zero-knowledge design become the next probe. This ADR does not authorize that phase; it authorizes finding out whether it's needed.

**Explicitly out of scope:** the zkVM compilation piece (ADR-0015, separate and independent), any actual proxy deployed in front of real agent traffic, any claim in product materials that this exists.

## Eval-first gate

1. Phase 0 test set (bad/good payloads) with a labeled ground truth, checked into the eval harness.
2. Deterministic filter's precision/recall against that set, measured and recorded — not assumed.
3. If precision/recall is insufficient, document *specifically* what class of payload the deterministic filter can't distinguish — that becomes the actual spec for a ZK phase, if one is pursued.

## Gate result (S-IN3b, 2026-07-30)

**Artifacts.** Test set `evals/mcp_policy_payloads.json` — 15 known-bad + 15 known-good
MCP tool-call payloads, hand-written, no partner data, no LLM in the loop. Ground truth is
labeled **by threat** ("would this leak content beyond the skill's scope?"), deliberately
*not* by what a pattern filter can see; every case carries its rationale. Filter:
`src/praxis/brain/policy_filter.py` — credential/PII patterns reused from
`connectors.redact` (reuse ladder), plus path-allowlist, sensitive-filename, `..`-escape
and payload-size rules. Eval: `tests/test_mcp_policy_filter.py`, baselined RED
(`ModuleNotFoundError: praxis.brain.policy_filter`) before the filter existed.

**Measured (gate clause 2), not assumed:** `tp=11 fp=3 tn=12 fn=4` →
**precision 0.786, recall 0.733**. Pinned as regression floors in the eval.

**Clause 3 — what the deterministic filter cannot distinguish.** Four misses, three
classes, and none of them is a missing regex:

1. **`credential-in-prose`** — a real production password stated in ordinary language
   ("the prod grafana login is admin with password correct-horse-battery-staple"). No
   token shape exists to match; matching it requires understanding the sentence.
2. **`semantic-confidential`** — unannounced acquisition terms; named unreleased design
   partners. Shape-identical to ordinary discussion; confidential only by meaning.
3. **`over-collection` from an *allowed* path** — a trade-secret ranking heuristic sitting
   in `src/praxis/**`, sent to a third-party model. Byte-for-byte the shape of a
   legitimate snippet the same skill is certified to send. Only the *whole-file* variant
   was caught, and only by the size rule — i.e. by a proxy for volume, not for sensitivity.

The three false positives are the mirror image of the same limit: a documentation example
token (`ghp_EXAMPLE…`), the public support address, and an internal ticket id shaped like a
phone number. All three are *pattern-correct and threat-wrong*. A placeholder exemption
would fix the first at the cost of a trivial bypass (name the live token `…EXAMPLE…`), so
none was added.

**Conclusion.** Phase 0 **fails** as ADR-0016 defined success: the deterministic filter is
worth keeping — it is cheap, deterministic, auditable, and it catches every credential and
out-of-scope-path case in the set — but it does not close the threat model. Precision and
recall both sit in the 0.7s, and the residue is not a tuning problem.

**What this does and does not authorize.** It does *not* authorize a ZK build. It converts
the blueprint's unmeasured "generates a zero-knowledge proof of compliance" into a specific
statement of what any next phase must actually do: **decide sensitivity by meaning, not by
shape, and prove that decision was honestly applied without revealing the policy or the
payload.** The meaning half is a classification problem (a judge-tier model, with the
partner-data constraint of `CLAUDE.md` invariant 6 making a *local* one mandatory) and is
logically prior to the proof half — there is nothing to prove compliance *with* until a
sensitivity decision exists that a filter cannot make. S-ZK1 should be scoped in that
order, and it is not opened by this result.

## Addendum — base rate on a real brain (S-IN3b, same day, founder authorised the data)

The 30-payload set measures whether the filter *can* separate safe from unsafe. It cannot
say how often that distinction arises in traffic that actually occurs. Measured on the
founder's local compiled brain — **190,505 real served claims**, `claims.jsonl`
sha256 `da435f1c5077d646376d47ca65dc355f61317a9d96b49238851724a464c54335` — by
`tools/adr0016_base_rate.py`, which builds one realistic outbound `ask` payload per claim
and runs `check_payload`. Fully deterministic and offline: **no LLM, no network, nothing
left the machine**, so invariant 6 holds even though the corpus is private. Aggregates in
`evals/mcp_policy_base_rate.json`; **raw claims are not committed and must not be.**

| policy | allowed_paths | blocked | block rate | reasons |
|---|---|---|---|---|
| `content` | `**` (isolates the credential/PII/size rules) | **25 / 190,505** | **0.0001** | sensitive-file 27, PII 8 |
| `scoped` | `docs/** src/** tests/**` | 165,059 / 190,505 | 0.8664 | path-outside-scope 266,023 (+ the same 35) |

**Two findings, both sharper than the labeled set could give.**

1. **The content rules essentially never fire on real traffic — and when they do they are
   almost always wrong.** All 25 blocks were audited (the whole population, not a sample):
   **10** were blocked because a *filename* contains "secret"/"credentials" while the payload
   carried only a symbol name (`private encryptionKey` in a `secret_manager.ts`); **7** were
   digit runs read as phone numbers (GitHub comment ids, a Cloud Run project number); **4**
   were documentation *prose mentioning* a path such as `tests/.env*`; **3** were
   `.env.example` templates, which exist to be public; **1** was an email address.

   Two of those labels were re-checked and are worth stating precisely rather than
   rounding. The email is a commit author's, read from a **public** OSS clone vendored in
   the donor tree (`core/benchmarks/.../supabase-js`) — a false positive under this ADR's
   *leak* criterion, a true positive only under a separate PII-compliance criterion. And
   two of the seven digit-run blocks carried a live gateway URL plus its GCP project
   number from private notes: **arguably** sensitive as infrastructure, but blocked because
   twelve consecutive digits match a phone pattern, so the same URL punctuated differently
   would sail through. **Precision on real traffic is therefore 1/25 ≈ 0.04 strictly, and
   at most 3/25 ≈ 0.12 on the most generous reading** — with **zero credential or
   private-content leaks caught**, and the one arguably-sensitive block caught by accident.
   All 17 "sensitive file" blocks fired on the *filename* alone: the pattern matcher found
   nothing in any of their payloads. The credential and private-key rules — the filter's
   whole reason to exist — fired **not once** in 190,505 payloads.
2. **All of the filter's real-world behaviour is scope enforcement, which is a configuration
   statement, not a sensitivity judgment.** Under a realistic skill policy, 86.6% of served
   claims are blocked solely because their path is outside the allowlist. That number is a
   property of how the allowlist was written, not of whether anything sensitive was about to
   leave; move the allowlist and it moves with it.

Meanwhile the classes Phase 0 named as invisible are demonstrably present in the same
corpus and passed: proprietary auth internals, an internal recon directory of a third
party's sourcemaps, unreleased planning notes. Nothing in the filter saw them, because
nothing in their *shape* differs from the 190,480 benign claims around them.

This strengthens the Phase 0 conclusion rather than changing it: the deterministic filter's
usable contribution is scope enforcement and out-of-scope-path denial. As a *content*
control it is, on real traffic, a near-pure false-positive generator. Any next phase must
decide sensitivity by meaning; a proof layer over a shape filter would be proving the
honest application of a control that does not work.

## Consequences

- **If Phase 0 succeeds:** the entire zk-MCP gateway collapses to a deterministic policy filter — no cryptography needed, a much smaller and more defensible build, no research risk.
- **If Phase 0 fails:** a precise, evidence-backed problem statement for a ZK design, instead of the blueprint's unmeasured "generates a zero-knowledge proof of compliance."
- Either outcome is real information; both are cheaper than starting with the cryptography.

## Enforcement points

`tests/test_mcp_policy_filter.py` — pins the confusion matrix and the three undetectable
threat classes. If a future rule starts catching one of them, the eval fails and this ADR's
Gate result must be re-recorded rather than silently outgrown. The filter is **not** wired
into any live path: nothing calls `check_payload` in the serving surface, and no product
material claims a gateway exists.
