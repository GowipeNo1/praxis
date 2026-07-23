# ADR-0006: Cloud serves the sealed brain; compilation stays client-side (raw data never reaches us)

## Status

Accepted (2026-07-23) — amends ADR-0004 (data boundary) and reactivates the cloud path
ADR-0005 deferred, as a **serving/storage layer only**. Amends kernel invariant 6's
residency framing (founder directive, on record here).

## Context

ADR-0004 committed praxis to a hosted SaaS where brains are stored + served from our
cloud, with compilation running on **our** self-hosted Ollama in-cloud. ADR-0005 then
cut cloud entirely for the first partner (fully local). The founder now wants the cloud
backend back — with the CLI as a thin linker, the way eldrion-cli worked — but not at
the cost of ADR-0005's privacy guarantee.

The decisive fact: **a claim's `object` is a verbatim substring of its source
(ADR-0001), so the compiled brain contains snippets of the partner's private code.**
"Upload only the brain, not the repo" therefore still ships partner source to our
cloud. There is no cloud-backend design that leaves invariant 6 untouched — it must be
amended explicitly. Two boundaries were on the table:

- ADR-0004's: raw repo → our cloud → compile on our Ollama → serve. Raw data crosses.
- This ADR's: compile **client-side** (local Ollama / deterministic) → push only the
  hash-sealed brain artifact → our cloud stores + serves it. Raw repo never crosses;
  only the derived, sealed artifact does.

## Decision

**Compilation runs entirely on the client (praxis-cli on the user's machine); the cloud
receives only the deterministic, hash-sealed brain artifact and serves it over a hosted
MCP endpoint. Our cloud runs no model inference and never sees the raw repo. The local
brain is transient: on a confirmed push it is deleted from the compiler's machine, and
consuming employees never materialize it — they read from the cloud endpoint only.**

Architecture (lean, single-tenant first — multi-tenant/billing stay post-YC per ADR-0004):

1. **Transport contract = the sealed artifact.** `package_artifact_in_memory`
   (`brain/artifact.py`) already emits a deterministic `.tar.gz`; `brain_hash` (sha256
   over every file) is computed pre-package. Push = upload that blob. The server runs
   `load_artifact(verify=True)` on load, so the ADR-0003 seal (served ⇔ certified ⇔
   hashed) now holds **across the network**: what's served is provably what was sealed
   locally and certified by a named human.
2. **Content-addressed storage keyed on `brain_hash`.** Blobs stored as
   `<brain_hash>.tar.gz` (immutable, dedup-by-construction). A tiny ref map
   (`workspace_id → brain_hash`) is the only mutable state → instant rollback (repoint
   the ref) and cheap versioning. No relational DB for the artifact store; filesystem
   or S3-compatible object store (via `boto3`, Apache-2.0 — the bucket is a service,
   not vendored copyleft code).
3. **Stateless serving gateway.** An ASGI app (FastAPI/Uvicorn) whose MCP route reuses
   the **existing** `BrainMCPServer.handle_request` (`brain/mcp_server.py`) verbatim —
   HTTP/SSE is a transport wrapper, not a re-implementation. All state is the immutable
   blob + ref, so the gateway scales horizontally with no session store.
4. **CLI as linker.** `praxis push` (compile locally → package → auth → PUT blob →
   update ref → **on confirmed upload, securely delete `~/.praxis/brain/`**), `praxis
   pull` (GET blob → verify hash → write local brain dir — an explicit opt-in for
   offline/inspection, not the default consumption path), `praxis connect --remote`
   (already scaffolded in `connect_service.py`: writes the hosted MCP entry instead of
   local stdio, and **materializes no local brain dir** — the employee machine never
   holds the artifact). Auth = a bearer workspace-API-key in the CLI config
   (`~/.praxis`, never in-repo); server-issued, pasted once. No password
   handling in the CLI.
5. **Max-privacy escape hatch.** The gateway is self-hostable — a partner who won't put
   even sealed source spans in our cloud runs the same gateway on their own infra. Same
   binary, same seal; only the host changes.
6. **Transient local brain — delete is safe because compile is deterministic.** The
   brain is a reproducible derivative of the repo (byte-identical rebuild from the same
   commit — `artifact.py` guarantees it), so deleting it after a confirmed push loses no
   precious state: `praxis build` regenerates it on demand. This makes the compiler's
   machine hold the artifact only transiently, and consuming employees never hold it at
   all (`connect --remote` writes no brain dir). The asset lives in one place — the
   cloud (or self-hosted) endpoint — behind auth/subscription.

## Consequences

- **Positive — stronger trust than ADR-0004:** raw data never reaches us and we run no
  inference at all. The guarantee upgrades from "your raw data never touches an outside
  model" to **"your code is compiled on your machine; we only ever hold the sealed,
  certified artifact you chose to push."** Auditable: the push payload is inspectable
  and contains only the artifact.
- **Positive — cheaper, thinner cloud than eldrion:** no in-cloud Ollama, no compile
  infra, no session DB. Storage + a stateless serve process. Content-addressing gives
  free dedup and rollback. Eldrion served from mutable DB state; we serve an immutable,
  hash-verified blob.
- **Positive — maximal reuse:** the served tool logic is the existing `BrainMCPServer`;
  the wire artifact is the existing `package_artifact_in_memory` output. The build is a
  transport + storage + auth shell around code that already exists and is tested.
- **Cost / obligation:** we now hold sealed artifacts (containing verbatim source spans)
  in our cloud — a real security boundary (bearer tokens in a managed secret store,
  per-workspace blob isolation, TLS). Recorded so the single-tenant cut is not mistaken
  for the finished trust surface. Multi-tenant auth/isolation = post-YC.
- **Honest limit — anti-retention, not DRM.** Delete-after-push + fileless remote-serve
  ensure *employees don't own the asset* — no one but the endpoint holds the brain file,
  and access is gated by auth/subscription. This is deliberately **not** an
  unbreakable-DRM claim: to be useful, served content (claims, certified skills) still
  reaches the employee's IDE, where a determined user could capture what they're shown.
  The design defends against casual retention and asset-walkaway, not against a
  motivated exfiltrator with a live session. Recorded as a chosen trade, not an
  oversight — the value is "the compiled brain is a subscription you consume, not a file
  you keep," which holds even though rendered output is necessarily visible.
- **Invariant 6 amendment (on record):** the product LLM path stays local/self-hosted —
  *unchanged and now stricter* (client-side, never our cloud). What changes is
  **residency**: the sealed brain may live in our cloud (opt-in push), or the partner
  self-hosts the gateway. Kernel invariant 6 wording updated to match.
- **Reconciles the chain:** ADR-0004's business model (hosted serving, structural
  margin) stands; its *compile-in-our-cloud* boundary is superseded by client-side
  compile. ADR-0005's local-first default stands for privacy-max partners; cloud is the
  opt-in push path, not a reversal. Does not touch ADR-0001/0002/0003 — the artifact
  served is the same sealed, verify-on-load object; this is a transport + location
  change only.

## Build

Eval-first, no cloud code until the evals exist. Sprint **S-F** in `docs/SPRINTS.md`.
