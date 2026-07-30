# Praxis — Architecture Reference

*Compiled 2026-07-29, refreshed 2026-07-30 (S-X4/S-X1/S-X2 — attestation, Merkle seal, verifiable answers). Companion to `CLAUDE.md` (invariants) and `docs/adr/` (individual decisions) — this file is the connective tissue between them: the pipeline stage each ADR governs, and why the composition is one system rather than five independent rules.*

## The pipeline

```
Source (code, git history, PR/issue threads, Slack, docs)
        │
        ▼
[1] EXTRACT   — src/praxis/compiler/ (compiler.py, connectors/*)
        │  produces: Claims (assertion text + evidence_url)
        ▼
[2] JUDGE     — optional LLM precision-filter tier (PRAXIS_LLM_JUDGE=1)
        │  narrows claims; never authors them
        ▼
[3] DISTILL   — src/praxis/distiller/skill_distiller.py
        │  produces: draft SKILL.md (steps = claim text, cited or [uncited])
        ▼
[4] CERTIFY   — src/praxis/commands/skills.py → `praxis skills approve`
        │  draft → certified/; refuses [uncited]; stamps approver identity
        ▼
[5] SEAL+SERVE — src/praxis/brain/artifact.py, brain/mcp_server.py
        │  `praxis build` folds certified skills into one brain_hash,
        │  a Merkle root over per-file + per-claim leaves (ADR-0021/0022),
        │  and a compilation attestation (ADR-0020)
        │  `praxis mcp` re-checks both seals on every load; refuses on mismatch
        ▼
[6] VERIFY    — tools/verify_answer.py, `praxis verify --recompute`
        │  every served claim/skill carries {sealed, merkle_path, root,
        │  certifier}; the consumer checks it against a root pinned
        │  out-of-band, holding no artifact and importing no praxis
        ▼
Agent (Claude Code, Cursor, Codex, Gemini/Antigravity) executes over MCP
```

Step 6 is not a stage the data passes through — it is the check the *consumer*
runs on what step 5 hands them. Three verification depths, cheapest first:
`verify_answer.py` (one answer, root only) → `load_artifact(verify=True)` (whole
artifact, both seals) → `praxis verify --recompute` (re-run the compiler, needs
source access).

`src/praxis/cloud/gateway.py` sits in front of step 5 for the hosted deployment — it gates *who* can push/pull/serve which workspace; it does not change what gets served.

## Module map

| Module | Responsibility |
|---|---|
| `compiler/` | Ingestion pipeline (`compiler.py`, `registry.py`) |
| `connectors/` | Per-source ingestion: `github_threads.py` (template), `gitlab_threads.py`, `bitbucket_threads.py`, `code_archaeology.py`, `slack_export.py`, `local_docs.py`, `oauth_core.py` |
| `contracts/` | Typed schemas shared system-wide: `claim_contract.py`, `entity_contract.py`, `relationship_contract.py`, `brain_manifest_contract.py` |
| `distiller/` | `skill_distiller.py` — cluster → draft → critique → render, verbatim-cited |
| `brain/` | `artifact.py` (sealed/hashed packaging, `sealed_units`/`inclusion_proof_for`), `merkle.py` (RFC-6962 tree, stdlib `hashlib` only), `attestation.py` (ADR-0020 manifest), `hardware_signing.py` (ADR-0018), `mcp_server.py` (MCP serving + per-answer proofs), `governance.py`, `sessions.py`, `onboarding.py` |
| `cloud/` | `gateway.py` (ASGI hosted serving), `client.py`, `auth.py`, `store.py` (content-addressed blob store), `ratelimit.py` |
| `commands/` | CLI-adjacent entry points (`build.py`, `fetch.py`, `mcp.py`, `onboard.py`, `skills.py`, `update.py`), auto-mounted by `app.py` |
| `eval/`, `history/` | Eval harness (label model, agreement, token delta) and git-history mining |

`tools/verify_answer.py` sits outside the package on purpose: it is the artifact a consumer copies. Stdlib only, no praxis import, no network — a verifier that needed our code to run would be verifying us with us.

`praxis-cli` (`F:\Desktop\praxis-cli\surfaces\cli\`) is the downstream client: `commands/` (one file per verb — `login`, `init`, `build`, `push`, `pull`, `connect`, `ask`, `doctor`, `members`, `mcp`, `skills`, …), `runtime/` (local compile-time engine), `core/`/`contracts/`/`services/`/`github_app/` (shared plumbing). It depends on `praxis-core` (this repo) as its one real runtime dependency and owns the console script (`praxis = surfaces.cli.main:run`).

## The invariant chain — why these ADRs are one mechanism

Each ADR closes a specific way the *previous* stage's guarantee could be laundered. Read together, they form one fail-closed gate from raw source to agent execution:

| ADR | Stage | Closes |
|---|---|---|
| **[ADR-0001](adr/ADR-0001-faithfulness-select-not-generate.md)** | Extract | Paraphrase-as-quote. A claim's text must be a verbatim substring of its source chunk (`claim.object in chunk.text`), checked mechanically, enforced *after* the model so it holds regardless of which LLM (or none) did the extracting. Any failure → no claim, never a weaker one. |
| **[ADR-0002](adr/ADR-0002-distiller-verbatim-cited-skills.md)** | Distill | Authored-prose-as-citation. The distiller clusters and quotes; it never writes normative text. Every step is a real claim's verbatim text + permalink, or explicitly `[uncited]`. Certification refuses any draft containing `[uncited]`. |
| **[ADR-0009](adr/ADR-0009-certified-skills-record-approver.md)** | Certify | Anonymous-approval-as-certification. `approved_by` (name/email/GitHub handle), `approved_at`, `device_id` get stamped into the skill's frontmatter *before* it enters the hash. Approving with no local identity fails loudly. Honest ceiling: this is *attributable local identity*, not cryptographic non-repudiation — a determined operator could edit their own profile before approving; that's a deliberate local-first trade, not an oversight. |
| **[ADR-0003](adr/ADR-0003-served-skills-sealed-in-brain-hash.md)** | Seal+serve | Post-hoc-edit-as-untouched. A skill is served only by being folded into `brain_hash` at build time — no code path reads certified skills from anywhere else. `load_artifact(verify=True)` re-hashes on every load; any post-build edit changes the hash and the load fails closed. `served ⇔ certified ⇔ hashed`. |
| **[ADR-0021](adr/ADR-0021-merkle-sealed-brain.md)** | Seal+serve | Verification-requires-the-whole-artifact. `brainHash` is all-or-nothing and needs every byte to check, so a fileless consumer had to trust the server. A Merkle root sealed *alongside* it (never replacing it) lets one served unit be checked from a log-size proof. Construction calls that are load-bearing, not taste: odd nodes promoted rather than duplicated (CVE-2012-2459), leaf/node domain separation (RFC 6962), and the path bound into the leaf so real bytes cannot be replayed under a more privileged name. |
| **[ADR-0022](adr/ADR-0022-verifiable-answers.md)** | Verify | Trust-the-gateway. The artifact was checkable; the *answer* was not. Every served claim now carries its sealed leaf bytes, its `merkle_path`, the `root`, and the `certifier`, and the standalone verifier cross-checks the displayed fields against the sealed record — so a gateway can neither alter what it shows nor prove one claim while printing another. Honest ceiling: the root must be pinned **out-of-band**; a consumer taking the root from the same gateway has gained nothing (that is S-X3, the transparency log). |
| **[ADR-0020](adr/ADR-0020-reproducible-compilation-attestation.md)** | Verify | Trust-the-compiler. The manifest records every input digest, the toolchain, the config, and the resulting hash, so a party *with source access* re-runs the deterministic compiler and byte-compares (`praxis verify --recompute`). Schema: `docs/attestation-schema.md`. |
| **[ADR-0007](adr/ADR-0007-per-user-github-auth.md)** | Network boundary | Shared-secret-as-identity. `praxis login` runs GitHub Device Flow; the gateway mints a signed session token; every push/pull/serve request is authorized against workspace ownership (cross-tenant access tested to return 403). This is what makes "named human" in ADR-0009 mean something outside one laptop. |

The patentable claim (see `docs/STRATEGY_5Y.md` Year 2) is this **composition** — a fail-closed gate at every stage, terminating in one hash a serving mechanism mechanically re-checks — not any single technique (substring matching, hashing, metadata stamping) in isolation, each of which is individually well-known.

## Full ADR index

| ADR | Decision |
|---|---|
| 0001 | Faithfulness — verbatim-span extraction, CI gate |
| 0002 | Distiller composes/cites; never LLM-authors normative prose |
| 0003 | A served skill is sealed inside the brain hash |
| 0004 | Hosted SaaS baseline (amended by 0006) |
| 0005 | Local-first for the first design partner; hosted cloud deferred post-YC |
| 0006 | Compile stays client-side/deterministic; cloud serves only the sealed artifact, no inference |
| 0007 | Per-user GitHub auth + workspace ownership on the gateway |
| 0008 | Local-only telemetry, one authoritative opt-out |
| 0009 | Certified skills record who approved them |
| 0010 | `ask` answers from the compiled brain — no model required |
| 0011 | Provider-agnostic OAuth client for connectors |
| 0012 | Single contact email |
| 0013 | One shared core: praxis-cli depends on praxis (`praxis-core` on PyPI) |
| 0014 | Session state lives outside the seal |
| 0015 | zkVM-backed compilation — a bounded probe, not a rewrite |
| 0016 | zk-MCP security gateway — probe the threat model before the cryptography |
| 0017 | Neuro-symbolic AST validation — one structural rule class, not a general engine |
| 0018 | Hardware-key certification signing |
| 0019 | India deep-tech-first: incorporate, file provisional, deep tech precedes YC this year |
| 0020 | Reproducible-compilation attestation — the rung below the zkVM |
| 0021 | Merkle-sealed brain — partial verification without the whole artifact |
| 0022 | Verifiable answers — every served claim carries its inclusion proof |

## Frozen invariants (from `CLAUDE.md` — never violated)

1. Faithfulness (ADR-0001) is the CI gate (`/faithcheck`), hook-enforced on `git commit`, never bypassed or mocked.
2. The moat is certification + accountability + the accumulated certified-skill corpus — not extraction quality.
3. Honesty gate — only real, measured numbers cited; no fabricated benchmarks.
4. Proprietary, always — no LICENSE file, no OSS language.
5. Reuse ladder — ported engine → stdlib → already-installed dependency → vetted permissive OSS.
6. Compilation is local/client-side and deterministic by default; serving is the hosted cloud by default (ADR-0006). Zero outbound LLM calls on partner data during compile; the cloud receives only the sealed artifact and runs no inference.

## What is deliberately out of scope

Per `docs/STRATEGY_5Y.md` and the 2026-07-29 discussion: no model in the claim path that *generates* rather than *selects* — that trades the one mechanical guarantee the product has for a capability every competitor already has. Concretely ruled out as roadmap items (not because they're bad ideas in the abstract, but because they compete on an axis the product's own thesis says doesn't have a moat): a Claude-only wrapper, a competing coding agent/IDE, and a multi-model routing/billing layer.

**Amended 2026-07-30 by ADR-0019.** The cryptographic items this section previously listed alongside those are no longer a flat "out of scope" — they are **gated probes**, each with a documented cheaper rung tried first: zkVM compilation proofs (ADR-0015, whose cheaper rung — attestation, ADR-0020 — shipped and scoped precisely what the zkVM must add: verification *without* source access), the zk-MCP gateway (ADR-0016, Phase 0 tests whether a deterministic filter clears the bar before any cryptography), neuro-symbolic AST validation (ADR-0017, one rule class evaluated in-sample and held-out, not a general engine), and hardware-key signing (ADR-0018 — implemented in `brain/hardware_signing.py`; an unsigned certified skill reports `UNSIGNED` rather than failing, so workspaces that don't opt in are unaffected). None of these may be *claimed* anywhere until its own gate passes.
