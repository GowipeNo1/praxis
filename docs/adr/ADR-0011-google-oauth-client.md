# ADR-0011 — Google OAuth client for connector auth (local-only, PKCE)

**Status:** Accepted (2026-07-27) — design approved; implementation is S-K2,
not yet started (deliberately not built in the same session as S-K1, per
ADR-0007's own closing rule against hot-coding auth into an unrelated
session). The eval-first gates below are the baseline S-K2 must clear, and a
security-reviewer pass is still required before merge.
**Amends:** nothing. Sits alongside ADR-0007 (per-user GitHub auth to *our*
gateway) as a distinct concern: authenticating *this tool* to fetch a user's
*Google* data (Drive/Gmail/etc.), entirely locally.

## Context

The Company-Brain competitive scan (2026-07-27, see session notes) found a
comparable project shipping four OAuth connectors (Drive, Gmail, Slack,
Notion) with incremental sync. Praxis's connector layer today
(`src/praxis/connectors/`) covers GitHub/GitLab/Bitbucket threads (PAT via env
var, no OAuth dance at all — `fetch.py`) and local docs. Google services don't
support long-lived PATs for arbitrary user data; a real 3-legged OAuth2 flow
is required. This is a new capability class for the connector layer, not
"one more forge" like Bitbucket was.

## Decision

**1. Public client, PKCE, no client secret (RFC 8252).** Praxis ships as a
distributed CLI — it cannot keep a client secret confidential, so it doesn't
try to. Register one public OAuth client ID with Google (installed-app type);
every user's `praxis google login` uses the same client ID with a
per-run PKCE `code_verifier`/`code_challenge` pair (`hashlib.sha256`,
`base64.urlsafe_b64encode`, stdlib `secrets` for the verifier). No secret to
protect, no secret to leak.

**2. Local loopback redirect, same shape as `gh`/`gcloud`.** `praxis google
login` starts a stdlib `http.server` on `127.0.0.1:<ephemeral port>`, opens
the system browser to Google's consent screen with that redirect URI, and the
loopback server captures the authorization code from the single incoming
request. No hosted callback, no involvement from the cloud gateway. This
follows the reuse ladder (rung 4: native platform / already-used pattern —
`cloud/auth.py`'s own device-flow-adjacent local-config precedent) rather than
adding a web framework.

**3. Reuse ladder over new dependencies — same discipline as `cloud/auth.py`.**
That file's docstring: *"stdlib `hmac`/`hashlib`, no PyJWT — reuse ladder rung
3."* This ADR applies the identical standard: no `google-auth-oauthlib`, no
`requests`. The token exchange (`POST
https://oauth2.googleapis.com/token`) and refresh call are plain
`urllib.request`; response parsing is stdlib `json`. The only genuinely new
surface is the loopback HTTP listener, which is stdlib `http.server` — already
a recorded pattern for this project (the serving gateway itself).

**4. Token storage: local file, mode 600, plaintext — matching the existing
`~/.praxis/cloud.json` precedent, not a new encryption dependency.**
`~/.praxis/google.json`, `0o600`, same posture ADR-0007 already accepted for
the cloud session token. Adding `cryptography`/Fernet for at-rest encryption
here would be new-dependency-for-a-marginal-gain against an already-accepted
local-file-permissions model — flag as a deliberate v0 cut, not an oversight:
`# ponytail: plaintext token file at 0600, OS-keychain (`keyring`) upgrade if
a security review calls file-permission-only insufficient`.

**5. Stays inside ADR-0006.** The OAuth dance and every subsequent Drive/Gmail
fetch happen entirely on the user's machine. Google's raw content is cached
locally (`data/cache/google/...`, mirroring `data/cache/fetched`) and compiled
locally, same as every other connector. The cloud gateway never sees a Google
token, a Google API response, or Google content — nothing about this ADR
touches the served-artifact boundary.

**6. Scope of this ADR: the OAuth *client* only.** Auth URL, PKCE, loopback
capture, token exchange, refresh, local storage, `praxis google login` /
`praxis google logout` / `praxis google whoami`. It does **not** include a
Drive or Gmail *connector* (parsing, chunking, `ingest()`, a
`connectors/google_drive.py` `fetch_threads`-equivalent) — that's a separate,
larger follow-on once this client exists, scoped and eval-gated on its own.

## Security considerations (security-reviewer MUST pass before merge)

- **PKCE is mandatory, not optional** — a public client without it is
  vulnerable to authorization-code interception. `code_challenge_method=S256`
  only; reject a flow that can't verify.
- **State parameter, CSRF-bound.** A random `state` (stdlib `secrets.token_urlsafe`)
  generated per login attempt, checked on the loopback callback before
  accepting the code. Mismatch → abort, no token exchange.
- **Loopback binds to `127.0.0.1` only**, never `0.0.0.0` — a local process on
  the same machine could otherwise race the redirect.
- **Narrowest scopes requested per product** (e.g. `drive.readonly`, not
  `drive`) — decided per-connector when that connector is built, not
  requested speculatively here.
- **Token file never logged**, never included in `praxis onboard`/`get_context`
  output, `.gitignore`d if it ever lands inside a project dir (it shouldn't —
  it belongs in `~/.praxis/`, not the repo).
- **Refresh-token revocation path**: `praxis google logout` must call Google's
  token revocation endpoint, not just delete the local file.

## Eval-first gate (baseline RED before any code)

1. PKCE challenge/verifier round-trips correctly against Google's token
   endpoint in a real (test-account) flow.
2. A tampered or missing `state` on the loopback callback aborts before token
   exchange.
3. Loopback server refuses any request not on `127.0.0.1` / rejects a second
   callback after the first valid one (replay).
4. `google.json` is written `0o600`; a world-readable mode fails the test.
5. `praxis google logout` invalidates the refresh token at Google (verified
   via a subsequent refresh attempt returning invalid_grant), not just a local
   file delete.
6. No Google token or Google API response appears in any payload the cloud
   gateway receives (grep the push path — same style of check as ADR-0006's
   privacy-boundary payload test).

## Consequences

- Closes the connector-maturity gap the competitive scan surfaced, without
  adding a web framework, an OAuth SDK, or a crypto dependency — consistent
  with the project's existing "dependency-light" claim (and this time, an
  accurate one).
- This is new scope, not yet in `docs/SPRINTS.md` — needs a sprint id and its
  own eval-first session before implementation starts. Not authorized to build
  from this ADR alone, same rule ADR-0007 states for itself.
- Follow-on (separate ADR/sprint): the actual Drive/Gmail connector that
  *uses* this client to fetch and parse content.
