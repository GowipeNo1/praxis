# Provisional patent technical disclosure — fail-closed verbatim-provenance knowledge compilation

**Status:** Draft for patent-attorney review. **Not filed. Nothing here is granted.**
**Date:** 2026-07-30 · **Sprint:** S-IN1 (`docs/SPRINTS.md`) · **Basis:** ADR-0019, and
the Tier-1 analysis in `docs/itnt/DEEPTECH_EXECUTION_PLAN.md`.
**Repository state described:** `GowipeNo1/praxis` at commit `a1523f2`, plus the client
repo `praxis-cli` at `0a74072` where explicitly labelled.

## 0. Honesty notice (binding on this document)

Every technical effect and every number below is traceable to a file or a test in this
repository, or is explicitly marked as a cross-repo citation to `praxis-cli`. No
third-party benchmark, no projected figure, and no unbuilt mechanism is described as
implemented. Numbers are labelled either **asserted** (a threshold the test suite fails
on if breached) or **observed** (a measurement recorded in the repository, not gated).
`tests/test_disclosure_traceability.py` mechanically enforces the citation half of this
notice: every file path cited here must exist, every named test must be collectable by
pytest, and unbuilt mechanisms may not appear before §9.

## 1. Field

Machine-assisted compilation of an organisation's dispersed written knowledge (source
code, review threads, design documents) into a sealed, integrity-verifiable artifact
from which machine agents are served governance rules, where each served rule carries a
verifiable chain back to the original evidence and to the named human who approved it.

## 2. Technical problem

A language model asked to summarise an organisation's conventions produces fluent text
whose relationship to the source is unverifiable: a reader cannot mechanically determine
whether a stated rule appears in the source at all. Downstream, an agent that acts on
such text acts on unattributable content, and an auditor who wants to check it must
re-run the whole extraction over the whole corpus. Three concrete deficiencies follow:

1. **No mechanical faithfulness test.** Generated prose has no substring relation to its
   evidence, so "is this rule actually in the source?" is a human judgement, not a check.
2. **Verification cost scales with corpus size.** Re-deriving trust in a knowledge base
   means re-running compilation; there is no cheap integrity operation.
3. **No accountability binding, and no invalidation.** Nothing ties a served rule to an
   identified approver, and nothing detects when later evidence contradicts a rule that
   was approved earlier.

## 3. The system as a whole (the intended independent claim)

The inventive step is not any single stage — substring matching, hashing, and clustering
are each old. It is a **chain in which each stage is mechanically constrained so that the
final artifact's integrity is decidable by a single hash comparison**:

```
 evidence  ──(A)──▶  claims          ──(B)──▶  draft skill  ──(C)──▶  certified skill
  chunk           object is a            steps are lifted        refused unless every
 (+ permalink)    verbatim substring     claims + permalinks     step carries a permalink
                  of the chunk           (never authored)        + named approver stamped
                                                                          │
                                                                         (D)
                                                                          ▼
                                       sha256 over every artifact file except the manifest
                                       ⇒ served ⇔ certified ⇔ hashed; any mismatch raises
```

The composite technical effect: **a tamper-evident knowledge artifact whose integrity is
established at load time by one hash comparison instead of by re-running compilation, and
whose every served statement is mechanically traceable to a source span and an approver.**
The seal is verified on the consumer side, so it holds across an untrusted network
(§5, and `tests/test_cloud_gateway.py`).

### 3.1 Element A — extraction constrained to select, never author

Candidate spans are produced only by splitting the evidence chunk's own text, so a claim's
`object` is a substring of that chunk by construction, not by later checking
(`src/praxis/compiler/providers/conversation.py`, `_extract_spans` / claim assembly). The
source permalink is carried in `metadata["evidence_url"]` alongside it.

Where a language model participates, it is confined to *selecting* among spans, and its
output is re-filtered against the chunk text before use — an unfaithful selection is
dropped rather than repaired (`src/praxis/compiler/providers/llm_extract.py`, three
independent fail-closed re-checks; the same filter is applied to the backup tier in
`conversation.py`). This is what makes the property model-independent: no prompt, model
version, or temperature can introduce a span that is not present in the source.

The invariant is enforced as a test over real corpora, not only over fixtures:
`test_invariant_holds_on_real_ruff_data` asserts it across 992 real messy discussion
turns from an unrelated open-source project's threads, and
`test_invariant_holds_on_second_repo` re-asserts it on a second project with zero
project-specific tuning (`tests/test_conversation_faithfulness.py`). The same assertion
covers the document path (`tests/test_local_docs_faithfulness.py`). A repository hook
blocks any commit while this suite is red (`.claude/commands/faithcheck.md` describes the
gate; `docs/adr/ADR-0001-faithfulness-select-not-generate.md` is the decision record).

### 3.2 Element B — distillation that composes and cites, never generates

Claims are clustered deterministically and rendered into a candidate skill in which each
step **is** a claim's verbatim object plus that claim's permalink; the renderer has no
path by which to author normative text (`src/praxis/distiller/skill_distiller.py`, the
`SkillStep` type and `draft_skill`/`render`). A step whose permalink is empty renders as
an explicit `[uncited]` marker rather than as ordinary prose — the absence of evidence is
made structurally visible instead of being silently indistinguishable from evidence.

### 3.3 Element C — certification that refuses uncited steps and binds a named human

Promotion from draft to certified fails, loudly and non-zero, if any step is uncited
(`src/praxis/commands/skills.py`, `approve_skill`, gated on `is_certifiable`;
`docs/adr/ADR-0002-distiller-verbatim-cited-skills.md`). So an artifact that certifies at
all is one in which every normative step has a source permalink — this is a property of
the pipeline, not of reviewer diligence. Tests:
`test_uncited_step_blocks_certification`, `test_approve_promotes_clean_and_refuses_uncited`
(`tests/test_skill_distiller.py`), and `test_docs_distill_to_a_certifiable_skill`
(`tests/test_local_docs_faithfulness.py`).

The approver identity — approver name/email, approval timestamp, and a device identifier —
is injected into the certified artifact's frontmatter by the client half of the system
(**cross-repo:** `praxis-cli` at `0a74072`, `surfaces/cli/commands/skills.py:103-107`;
decision record `docs/adr/ADR-0009-certified-skills-record-approver.md`). Because the
stamp is inside the artifact, element D's seal covers the accountability record
automatically: the approval trail cannot be edited without changing the hash. ADR-0009
states the honest ceiling in its own text — this is *attributable local identity*, not
cryptographic non-repudiation. **The stamping code is in the client repository, not in
this one**; this document does not attribute it to any file here.

### 3.4 Element D — the seal: served ⇔ certified ⇔ hashed, fail-closed

`src/praxis/brain/artifact.py` computes a sha256 over sorted `(relative path, bytes)`
pairs across every file in the artifact directory except the manifest itself (which embeds
the hash) and version-control internals. The covered set includes the claims, the
knowledge graph, and **every certified skill and decision record**, so a skill that is
served is provably the one a human certified — nothing can be added to a sealed artifact
after the fact (`src/praxis/commands/build.py` folds the certified skills in before
sealing).

Verification is a single re-hash-and-compare and it fails closed: a mismatch raises
`BrainError` naming both hashes, and the loader verifies by default rather than on request
(`load_artifact(brain_dir, *, verify: bool = True)`). Tests:
`test_tampered_claims_file_fails_verification` (a single mutated field inside otherwise
valid JSON is caught), `test_hash_independent_of_input_order`,
`test_stale_files_removed_on_rebuild` (`tests/test_brain_artifact.py`).

Two properties are load-bearing for the claim and separately tested:

- **Determinism.** Records are serialised with sorted keys and fixed separators and sorted
  by identifier, and wall-clock timing is deliberately excluded from the hashed set — so
  two compilations of the same input yield a byte-identical artifact and the same hash
  (`tests/test_brain_artifact.py`, and `tests/test_build_timing.py` asserts specifically
  that timing has not leaked into the hash).
- **The seal survives transport.** A round trip through the network layer reproduces a
  byte-identical artifact, and content tampering anywhere in transit or storage fails the
  consumer-side load: `test_round_trip_hash_verify_and_tamper_fails_closed`,
  `test_verified_round_trip_reproduces_byte_identical_artifact`
  (`tests/test_cloud_gateway.py`).

## 4. Second aspect — anti-retention artifact lifecycle

A second, separately claimable configuration of the same system
(`docs/adr/ADR-0006-cloud-serving-local-compile.md`): compilation runs on the machine that
holds the source; only the sealed artifact is transmitted; the local copy is then removed;
consumers are served statelessly and never materialise the artifact on their own machines.

Mechanisms, all implemented:

- **Content-addressed storage keyed on the artifact hash**, with a mutable per-workspace
  reference pointing at the current hash — deduplication and rollback fall out of the
  addressing scheme (`src/praxis/cloud/store.py`).
- **Deletion only after confirmed persistence.** The local artifact is removed only after
  the returned hash is checked to be the one built *and* the artifact is read back from the
  server and re-passes the seal. A response body is not treated as confirmation, because
  the local copy is the only other copy (`src/praxis/cloud/client.py`). Tests:
  `test_push_deletes_local_brain_dir`, and the two negative cases
  `test_push_keeps_local_brain_when_returned_hash_is_not_ours` and
  `test_push_keeps_local_brain_when_readback_fails` (`tests/test_cloud_gateway.py`).
- **A bounded transmission payload.** The transmitted archive contains only artifact files
  under known prefixes, with relative POSIX member names — asserted, not assumed, by
  `test_push_payload_contains_only_artifact_files`, which rejects absolute paths, parent
  traversal, and version-control internals.
- **Fileless consumption.** `test_remote_serve_is_fileless` returns a certified skill from
  the server while asserting the consumer's artifact directory does not exist.
- **Fail-closed unpacking on both sides.** Archive extraction uses the restricted
  extraction filter, and refuses to run at all on an interpreter that lacks it rather than
  silently dropping the guard; the server additionally enforces member-count and
  decompressed-size caps mid-stream (`src/praxis/cloud/client.py`,
  `src/praxis/cloud/store.py`). The serving layer refuses to boot with no authentication
  configured, and rejects unauthorised access with a constant-time token comparison
  (`src/praxis/cloud/gateway.py`; `tests/test_gateway_auth.py`).

**Technical effect:** data-residency and retention limits enforced by construction rather
than by policy — raw source never crosses the network boundary; only selected spans inside
a sealed artifact do; and integrity is re-established by the consumer, so no trust is
placed in the transport or the storage host.

**Honest ceiling, recorded in ADR-0006 and repeated here:** this is anti-retention (the
consumer does not come to own the asset), *not* unbreakable rights management. Served
content necessarily reaches the consuming agent in order to be useful, so a determined
user of a live session can capture what they are shown. This is a chosen trade-off.

## 5. Third aspect — mechanical invalidation of a certified rule by contradicting evidence

A dependent aspect: a certified rule is mechanically marked stale when a later claim
contradicts it, so the accountability artifact does not silently outlive its evidence
(`src/praxis/distiller/skill_distiller.py`, `detect_drift` / `parse_skill_steps`; served
to agents through `src/praxis/brain/governance.py` and advertised as a tool in
`src/praxis/brain/mcp_server.py`).

Two contradiction shapes are detected deterministically, with no model in the loop:

1. **Polarity flip** — the same rule core with opposite negation.
2. **Value swap** — the same rule core with a mutually exclusive value, restricted to
   *functional* attributes (attributes taking exactly one value, such as indent style or a
   numeric line-length limit). The restriction is the false-positive guard: two
   simultaneously-true values of a non-functional attribute must not be reported as a
   contradiction.

Tests: `test_polarity_flip_flags_skill_stale`, `test_value_swap_numeric_flags_stale`,
`test_non_functional_multivalue_does_not_flag`, `test_served_governance_skill_drift_flags_stale`
(`tests/test_skill_drift.py`). The ceiling is stated in the code and asserted as a test
rather than hidden: open-paraphrase antonyms outside the closed vocabularies are not
detected (`test_open_paraphrase_value_swap_is_the_ceiling`).

## 6. Measured technical effects

Labelled **asserted** (the suite fails if breached) or **observed** (recorded measurement).
Sources are files in this repository.

| Effect | Figure | Kind | Where |
|---|---|---|---|
| Faithfulness invariant on real third-party discussion corpora | holds on 992 real turns; re-holds on a second project untuned | asserted | `tests/test_conversation_faithfulness.py` |
| Integrity verification cost | one sha256 re-hash + compare vs. re-running compilation | asserted (behaviour) | `src/praxis/brain/artifact.py`, `tests/test_brain_artifact.py` |
| Tamper detection | single mutated field inside valid JSON raises `BrainError` | asserted | `test_tampered_claims_file_fails_verification` |
| Seal across an untrusted network | round trip byte-identical; tampered blob fails consumer-side load | asserted | `tests/test_cloud_gateway.py` |
| Deterministic compilation | same input ⇒ byte-identical artifact and identical hash; timing excluded from the hash | asserted | `tests/test_brain_artifact.py`, `tests/test_build_timing.py` |
| Extraction precision, tuned corpus | floor 0.70 asserted; 0.750 achieved (4 kept of 24 candidates, 3 real) | asserted + observed | `tests/test_conversation_precision.py` |
| Extraction recall, tuned corpus | 1.0 — the deterministic filter must drop no true positive | asserted | `test_model_free_precision_and_recall_gate` |
| Candidate base rate before filtering | 0.125 (3 real in an unbiased 24-span sample of 342 candidates), pinned as a regression guard | asserted | `tests/test_conversation_precision.py` |
| Cross-project precision ceiling | 0.058 on one untuned project, 0.0 on another (recall 0.2) — pinned so it cannot be quietly claimed away | asserted | `tests/test_conversation_precision.py` |
| Labelled holdout corpus | 109 rows across three projects; fixed 20% holdout split | asserted | `evals/`, `tests/test_conversation_precision.py` |
| Test suite | 363 collected, 358 passing, 5 skipped (each skip a stated platform or credential ceiling) | observed 2026-07-30 | `tests/` |
| Implementation size | ~8,880 lines under `src/praxis`, ~5,330 lines of tests | observed 2026-07-30 | repository |

**Deliberately absent, and why.** No time-to-first-certified-skill figure and no token
reduction figure are claimed. The build path measures and prints a wall-clock delta but
asserts no number (`tests/test_build_timing.py`), and the context-size harness is labelled
in its own source as a bytes-served proxy and never asserts that the compiled path is
smaller (`src/praxis/eval/token_delta.py`, `tests/test_token_delta.py`). A single observed
0.4s compile-step measurement exists in `docs/yc/metrics.md` under an explicit caveat that
it is the compile step only; it is not offered here as a system-level figure.

## 7. Known limitations (stated for the attorney, not hidden)

1. **Extraction precision does not transfer across corpus genres.** On casually-worded
   discussion corpora the deterministic filter's precision collapses (0.058 and 0.0 above).
   A correlation-aware weak-supervision estimator was built and evaluated and is
   *confidently wrong* at those base rates (`src/praxis/eval/label_model.py`,
   `tests/test_label_model_repos.py`). This is a documented negative research result, and
   the faithfulness invariant is unaffected by it — a low-precision claim is still verbatim
   and still cited; it is merely less likely to be a real convention.

   **1a. The single-medium limitation is now measured, and it is LIFTED rather than
   merely acknowledged (S-R12, 2026-08-03).** Until this measurement, all three labelled
   corpora (0.750 / 0.058 / 0.0) were GitHub issue and pull-request threads, and extraction
   precision on a document corpus had never been measured. It has now: on
   `kubernetes/community` at commit `e6d1cbd`, a public repository of contributor guides and
   development conventions **never tuned against**, the same extractor and the same labelling
   rubric measure **precision 0.525** (63 real conventions among 120 kept claims;
   `evals/document_precision_k8s_holdout.json`, `tests/test_document_precision.py`). That is
   roughly **nine times the weakest thread corpus** and about **seven-tenths of the tuned-on corpus**, so
   the document medium is neither equivalent to threads nor the failure case that could not
   previously be excluded. Labels are agent-assigned in one pass with a reason code per row,
   the same standing as the ADR-0016 and ADR-0017 label sets. This matters to
   scope: the corpus-genre limitation above is stated in terms of *register* (normative
   rationale vs casual discussion), and S-ICP1 measured that register alone is not the whole
   variable. The medium co-determines how the register appears on the surface — a thread
   states a rule and its reason in one sentence, a structured document separates them across
   sections by design — so a detector calibrated on one medium does not carry to the other.
   ADR-0025 was amended on 2026-08-01 to state the boundary as a (register, medium) pair.
   Nothing in the claimed invention depends on this; it is disclosed because an attorney
   assessing the breadth of any corpus-shape language needs the evidence base named honestly.
2. **Approver binding is attributable local identity**, not cryptographic
   non-repudiation (ADR-0009's own wording), and its implementation is in the client
   repository, not this one.
3. **Anti-retention is not rights management** (§4).
4. **Drift detection covers two closed contradiction shapes**, not open paraphrase (§5).
5. **Platform ceilings** are recorded as skipped tests with stated reasons rather than
   silently passing (POSIX permission bits and symlink creation on Windows, per
   `docs/adr/ADR-0011-google-oauth-client.md`).

## 8. Prior-art posture (for the attorney's search, not a legal conclusion)

Each primitive is old: substring containment, sha256, content-addressed storage,
deterministic serialisation, clustering, antonym/numeric-mismatch contradiction heuristics.
The disclosure's position is that the **combination** is what produces the technical
effect: constraining every generative stage to selection-and-citation is precisely what
makes a single hash comparison sufficient to establish that what is served equals what a
named human certified equals what the evidence says. Searches worth running: retrieval-
augmented generation with span attribution; provenance-preserving summarisation;
content-addressed artifact signing and software supply-chain attestation (the seal is
structurally adjacent to build attestation, applied to knowledge rather than binaries);
policy-as-code certification workflows.

## 8a. Section 3(k) posture — why this is not a computer program *per se*

Stated for the attorney as technical input, not as a legal conclusion; the drafting
judgement is theirs. Section 3(k) of the Patents Act, 1970 excludes "a computer programme
*per se*". The distinction that matters is whether the claim recites a program that
produces an ordinary informational output, or a mechanism whose operation produces a
technical effect on the working of the system itself.

**The technical problem** (§2, restated in these terms): a machine-generated instruction
reaching an executing agent cannot be distinguished, at the point of execution, from an
instruction that was fabricated. The failure is not that a human dislikes the output — it
is that the executing system has no mechanical means of refusing an unfounded instruction,
and the defect is undetectable downstream.

**The technical solution is an interlock, not a program's output.** Three mechanisms are
chained so that each one's failure is fail-closed at the next:

1. **A boolean containment gate constrains generation to selection.** Every emitted
   assertion must be a verbatim substring of a stored evidence unit; a non-substring
   output yields no assertion at all (`src/praxis/compiler/providers/conversation.py`,
   asserted by `tests/test_conversation_faithfulness.py`). This is a mechanical property of
   the artifact, decided without reference to the model that produced it.
2. **A single hash binds the certified bytes, the approver identity and the served
   payload** (`src/praxis/brain/artifact.py`). Because stage 1 guarantees every unit is a
   selection from stored evidence, one hash comparison is sufficient to establish that what
   is served equals what a named human certified equals what the evidence contains — a
   sufficiency that does *not* hold for a system whose stages may generate.
3. **The consuming node recomputes the hash on load and refuses to serve on mismatch**
   (`load_artifact(verify=True)`), so the check runs at the point of execution rather than
   at the point of authorship.

**Why the effect is technical rather than informational.** The claimed advance is not that
better text is produced. It is that an executing system acquires the capability to
*mechanically refuse* an instruction lacking provenance, and that this capability survives
transmission to a node holding no source material. The effect is on the operation of the
system — a state that previously could not be decided at execution time becomes decidable
by a fixed comparison, independent of the model, the prompt, and the operator. The
measured consequences are recorded in §6 and the limits in §7.

**The claim's boundary.** The independent claim should be drawn to the interlock of the
three mechanisms above and the anti-retention lifecycle of §4, all of which are shipped and
measured. It must not be drawn to any mechanism in §9 — three of those four probes failed
their gates, and a claim resting on them would be unsupported by the specification.

## 9. Work not disclosed here

The following are **research probes that are not claimed as this system's mechanism**.
All four ran between 2026-07-30 and 2026-07-31 — after this document was first drafted —
and each left code in the repository. **Three of the four failed their own pre-registered
gates.** They are recorded here so the attorney knows precisely what exists, what it
measured, and what may be folded into a complete specification inside the 12-month window.
None of them is a pending result, and none may be described as working.

> **Correction, 2026-07-31 (S-IN1b).** An earlier revision of this section denied that any
> of these probes had left code in either repository. That was true when written and false
> within twenty-four hours. `tests/test_disclosure_traceability.py` now fails if this
> section denies code that exists, or omits a probe's measured outcome.

- **Hardware-attested certification signing** over the certification event —
  `docs/adr/ADR-0018-hardware-key-signing-probe.md`, implemented at
  `src/praxis/brain/hardware_signing.py`. The cryptography is implemented and tested; the
  gate's remaining leg is open because **no physical key existed on the build machine**, so
  the device path has never executed. Verified against a software authenticator only —
  never describe it as exercised.
- **Verifiable-compilation receipts** — `docs/adr/ADR-0015-zkvm-compilation-probe.md`,
  implemented at `tools/zkvm_batch.py` and `tools/zkvm_probe`. All three gate clauses were
  met on a real receipt, and **the ADR's own kill criterion then fired on cost: ≈5.7 s of
  proving and ≈11 KB of receipt per claim**, which does not integrate at this system's real
  claim volume. A second limit is structural: the receipt binds a digest of evidence the
  verifier never sees, so it proves the check ran, not that the digest is the true source.
  Wired into nothing.
- **A pre-transmission policy gate** on outbound agent payloads —
  `docs/adr/ADR-0016-zk-mcp-gateway-probe.md`, implemented at
  `src/praxis/brain/policy_filter.py`. **Phase 0 did not succeed: precision 0.786 /
  recall 0.733** on a 30-payload labeled set, and 0.04–0.12 precision across 190,505 real
  served claims. Three payload classes are structurally invisible to it. Wired into no
  live path — **no gateway of this kind exists and none may be claimed**.
- **Structural (AST-level) convention verification** —
  `docs/adr/ADR-0017-neuro-symbolic-ast-probe.md`, implemented at
  `src/praxis/compiler/ast_rule.py`. **Held-out precision 0.700 against a 1.000 bar** — the
  probe failed its third clause, and the recorded cause is that no threshold satisfies both
  evaluated repositories. Wired into no pipeline, command or skill.
- **Corpus-shape pre-checking at onboarding** — `docs/adr/ADR-0025-icp-structured-governance-prose.md`,
  implemented at `src/praxis/eval/corpus_shape.py` and `src/praxis/commands/precheck.py`. A
  deterministic signal (rule-and-reason coupling within a sentence) scores a corpus before
  extraction runs and **warns rather than refuses**. It ranks the tuned corpus above both
  untuned ones, on a signal registered before it was computed. **Its measured limit is the
  disclosable part: the signal inverts across media.** This project's own ADR corpus — the
  most on-target normative prose available — scores **0.0119**, below both casual-discussion
  corpora (0.0345 and 0.0533), because a structured document separates a rule from its reason
  across sections while a thread joins them in one sentence. It is therefore scoped to the
  single medium it was validated on and reports "not calibrated" elsewhere. Three labelled
  corpora are the entire evidence base, so this is a hypothesis about corpus shape and **no
  separation figure is an accuracy**. It gates nothing, seals nothing, and is not part of the
  claimed interlock.
- **Regulatory-compliance orchestration and the routing-mesh concept** are excluded from
  the claim set entirely, per `docs/itnt/DEEPTECH_EXECUTION_PLAN.md`: the former reads as a
  business method, the latter has no implementation and rests on prior art. Neither has a
  Phase 0 result of any kind.

## 10. Citation index

Implementation: `src/praxis/compiler/providers/conversation.py`,
`src/praxis/compiler/providers/llm_extract.py`, `src/praxis/distiller/skill_distiller.py`,
`src/praxis/commands/skills.py`, `src/praxis/commands/build.py`,
`src/praxis/brain/artifact.py`, `src/praxis/brain/governance.py`,
`src/praxis/brain/mcp_server.py`, `src/praxis/cloud/client.py`,
`src/praxis/cloud/store.py`, `src/praxis/cloud/gateway.py`,
`src/praxis/eval/label_model.py`, `src/praxis/eval/token_delta.py`.

Evidence: `tests/test_conversation_faithfulness.py`, `tests/test_local_docs_faithfulness.py`,
`tests/test_conversation_precision.py`, `tests/test_brain_artifact.py`,
`tests/test_build_timing.py`, `tests/test_skill_distiller.py`, `tests/test_skill_drift.py`,
`tests/test_cloud_gateway.py`, `tests/test_gateway_auth.py`,
`tests/test_label_model_repos.py`, `tests/test_token_delta.py`,
`tests/test_disclosure_traceability.py`.

Decisions: `docs/adr/ADR-0001-faithfulness-select-not-generate.md`,
`docs/adr/ADR-0002-distiller-verbatim-cited-skills.md`,
`docs/adr/ADR-0003-served-skills-sealed-in-brain-hash.md`,
`docs/adr/ADR-0006-cloud-serving-local-compile.md`,
`docs/adr/ADR-0009-certified-skills-record-approver.md`,
`docs/adr/ADR-0019-india-deep-tech-first-pivot.md`.

---

**Next step, outside agent scope:** patent-attorney review, then Form 1 + Form 2 filing by
the founder after incorporation. Section 3(k) drafting is exactly where the attorney's
judgement is required; nothing in this document should be filed unchanged.
