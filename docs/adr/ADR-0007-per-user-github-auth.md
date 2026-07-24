# ADR-0007 — Per-user GitHub auth + workspace ownership on the gateway (S8 team-layer)

**Status:** Accepted (2026-07-24) — implemented as S8, eval-first (6 gates GREEN), security-reviewer pass applied (2 CRITICALs fixed: server-side push-hash verification + DoS guards). Locked scope = per-user auth + workspace ownership + isolation; the cross-user `members` sharing list stays deferred (see Consequences).
**Amends:** ADR-0006 (the gateway stops being single-shared-token + fully stateless; it gains a scoped identity/authz store).

## Context

ADR-0006 shipped a stateless serving gateway guarded by **one shared bearer token**. That is correct for a single operator, but it cannot onboard partners/employees: everyone shares one secret, there is no per-user workspace, no ownership, no revocation. The desired UX (eldrion-cli's): `praxis login` once via GitHub → name a workspace → it's provisioned and owned by that GitHub identity → `push`/`connect` just work forever after, and *other* people can't touch your workspace.

That is a **multi-tenant authentication system** — security-critical. Per kernel rules it needs an ADR before code, evals baselined first, and a security-reviewer pass. This ADR is the design; it does not authorize hot-coding auth into an unrelated session.

## Decision

**1. Identity proof (reuse the existing device flow).** The CLI runs GitHub Device Flow (already in praxis-cli `github_auth.py`), obtains a GitHub user-access token, and calls the gateway `POST /auth/github` with it. The gateway verifies by calling `GET https://api.github.com/user` with that token — a valid response proves the caller controls that GitHub account. The gateway never stores the GitHub token; it uses it once to resolve `{login, id}`.

**2. Session issuance.** The gateway mints a **praxis session token** — a signed value (HMAC-SHA256 over `{sub: github_id, login, iat, exp}` using a server secret in env, `PRAXIS_SESSION_SECRET`), so validation is **stateless per-request** (verify signature + expiry, no store lookup on the hot path). Returned to the CLI, persisted in `~/.praxis/cloud.json` (mode 600). Rotation = new secret invalidates all; per-user revocation = a small deny-list (see state).

**3. Workspace provisioning + ownership (provision-on-setup).** `POST /workspace {name}` (authenticated) normalizes the name (reuse the login-flow normalizer), namespaces it as `<github_login>/<name>` (or bare `<login>` for the personal default), creates the empty ref, and records ownership `owner_github_id → [workspace_id]`. Idempotent: re-running returns the existing workspace. This is the only place a workspace is created; first `push` no longer implicitly creates one.

**4. Per-request authorization.** `push`/`pull`/`mcp` now require the session token (not the shared token). The gateway: verify signature → resolve `github_id` → check the requested `workspace_id` is owned by (or shared with) that id → else `403`. `/health` stays open.

**5. State (the deliberate ADR-0006 amendment).** The gateway gains a tiny authz store: `owners.json` (`workspace_id → owner_github_id`, plus a future `members` list) and `revoked.json` (revoked session `jti`s). Stored **in the same GCS bucket** as the blobs — no new database, the gateway stays "serverless with object state." Reads are cached in-process, invalidated on write. This is a bounded amendment to ADR-0006's "no session DB," scoped to identity/ownership only.

## What stays from ADR-0006

Compile-local / push-sealed / stateless-serve, the ADR-0003 seal across the network, the content-addressed blob store, `handle_request` reused verbatim, SSE framing, transient-local `push --delete`. Auth is layered *in front of* the existing routes; the serving path is unchanged.

## Security considerations (security-reviewer MUST pass before merge)

- **Token in config** `~/.praxis/cloud.json` mode 600; session token is bearer — TLS-only (Cloud Run provides it). Never logged, never in the repo.
- **Signature + expiry** on every request; short-ish exp (e.g. 30d) + refresh via re-login; `revoked.json` deny-list for immediate kill.
- **Server secret** `PRAXIS_SESSION_SECRET` in env / Secret Manager, never in image or repo; rotating it logs everyone out (acceptable).
- **GitHub token** used once for verification, never persisted server-side.
- **Authz on the resource, not just authn** — owning workspace A must not grant access to workspace B (the classic IDOR; an eval asserts it).
- No account creation / no secrets entered by the agent — the human completes the GitHub device flow.

## Eval-first gate (baseline RED before any code)

1. Valid GitHub token → `/auth/github` issues a verifiable session token; tampered/expired token → 401.
2. `POST /workspace` provisions + records ownership; idempotent re-run returns the same workspace.
3. **IDOR:** user A's token on user B's workspace `push`/`pull`/`mcp` → 403; own workspace → served.
4. Revoked session `jti` → 401 even with a valid signature.
5. Backward-serving-parity: an authorized `mcp` call returns byte-identical results to ADR-0006 (auth is a front door, not a serving change).
6. Secret rotation invalidates all existing sessions.

## Consequences

- Real onboarding: `praxis login` → name workspace → provisioned + owned; `push`/`connect` need no re-entry (config persisted). Multiple users, isolated.
- The gateway is no longer single-secret or fully stateless — a scoped, deliberate cost recorded here.
- Bigger blast radius than ADR-0006 → the eval list + a security-reviewer pass are mandatory gates, not optional.
- This is **S8**. Build it eval-first in its own session; do not fold it into unrelated work.
