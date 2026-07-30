# ADR-0011 — OAuth client for connector auth (local-only, PKCE, provider-agnostic)

**Status:** Accepted (2026-07-27); **implemented and generalized in S-K2
(2026-07-27)** — see the *Generalization* section at the end, which is the
normative record of what actually shipped. The title said "Google" because
Google was the motivating provider; the code is provider-agnostic
(`connectors/oauth_core.py`) and Google is now one `Provider` constant among
others. The eval-first gates below all run, twice, once per provider profile.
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

## Generalization (S-K2, 2026-07-27) — what actually shipped

`src/praxis/connectors/oauth_core.py`. Everything above holds; the changes are
scope and shape, recorded here rather than in a new ADR because the decision is
unchanged — only its parameterization is.

1. **Provider is data, not code.** A frozen `Provider` dataclass (`name`,
   `client_id`, `authorize_url`, `token_url`, `revoke_url`, `scopes`,
   `extra_authorize_params`). Nothing else in the module knows which provider it
   is talking to. `GOOGLE` and `ATLASSIAN` (Confluence, for S-K3) ship as
   endpoint constants. Every gate eval runs against **both** profiles — a
   Google-shaped implementation with extra parameters fails the suite.
2. **Scopes are not in the constants.** §security requires narrowest-scope-per-
   product decided when a connector is built; a constant carrying standing
   scopes would request them speculatively. `GOOGLE.with_scopes(...)` at the
   connector's call site, and a test asserts the constants ship `scopes == ()`.
3. **`client_id` ships empty.** A public client id is not a secret, but it is
   also not something to invent in source. `login()` refuses a provider with no
   registered client id.
4. **Atlassian publishes no OAuth 2.0 (3LO) revocation endpoint.**
   `revoke_url=None` records that as a fact about the provider, and `logout()`
   returns `revoked_at_provider: False` rather than letting a local delete look
   like a revocation. This is a real limit on §security's revocation
   requirement for that provider, not an implementation gap.
5. **Known ceiling — Windows file mode.** §4's `0o600` is POSIX. On Windows
   `chmod` only toggles the read-only bit; the actual protection is the
   per-user ACL on `%USERPROFILE%`. The mode assertion is POSIX-only and
   labelled as such; a second, always-running test asserts the write path
   re-asserts `0o600` rather than inheriting an existing file's mode, so the
   Windows gap is a stated limit rather than an untested assumption.
6. **CLI surface deferred.** §6 scoped `praxis <provider> login/logout/whoami`.
   S-K2 shipped the reusable core (`login()`/`logout()` orchestrators) only;
   the CLI commands land with S-K3, the first connector that needs them. Note
   for that sprint: `login()` returns the raw token dict — the CLI layer must
   never print, log, or export it (§security).

### Security-reviewer pass (required before merge — done, S-K2)

Findings addressed in the same sprint, each with a regression test:

- **HIGH — `logout()` left the token on disk when revocation failed.** The
  revoke call could raise (offline, provider down, endpoint moved) before the
  local `unlink`, so the one command whose purpose is removing a live
  credential from this machine failed to do it. The local delete is now
  unconditional and a failed revocation is reported in `revoke_error`.
- **MEDIUM — the loopback handler answered any path.** A favicon probe, a
  browser prefetch, or a co-resident port scanner could trip the single-use
  guard and silently block the real redirect. Non-`/callback` requests now get
  404 without consuming the flow. (Denial of the login, never a hijack — PKCE
  holds regardless.)
- **MEDIUM — token write was not symlink-safe and `~/.praxis` had no explicit
  mode.** The temp path is deterministic and therefore plantable. Now
  `mkdir(mode=0o700)`, stale temp cleared, then `O_CREAT|O_EXCL` — a re-planted
  symlink fails the open instead of redirecting the token write (and its
  `chmod 0600`) onto an attacker-chosen file.
- **LOW — state compared with `!=`.** Now `hmac.compare_digest`.
- **LOW — `logout()` reported `local_token_removed: True` with no file to
  remove.** Now reports what actually happened (honesty gate).

### CLI surface, as shipped in S-K3 (closes §6's deferral)

`praxis auth login|whoami|logout --provider <name>` — `src/praxis/commands/auth.py`,
covered by `tests/test_auth_commands.py`. Three points worth recording:

1. **One command group parameterized by provider, not `praxis <provider> login`.**
   §6 and the Generalization above wrote the surface as `praxis google login` /
   `praxis atlassian login`. What shipped is `praxis auth login --provider
   atlassian`. The reason is this ADR's own design: providers are already pure
   data in `oauth_core`, so a command module per provider would reintroduce the
   copy-per-provider duplication S-K2 exists to prevent — the CLI would have
   grown the shape the core deliberately does not have. A registry test
   (`test_every_oauth_provider_is_reachable_from_the_auth_cli`, in
   `tests/test_connector_surface.py`) fails if `oauth_core` ships a `Provider`
   the CLI cannot reach, which is what the per-provider-command form was
   protecting.
2. **The raw token dict is never printed** (§security). `login` echoes the token
   *path* only; `whoami` reports scope, expiry, and whether a refresh token
   exists — facts about the grant, never the credential. Two tests assert the
   stored secret values appear nowhere in command output.
3. **`logout` says when a provider cannot be revoked.** For Atlassian
   (`revoke_url=None`, Generalization §4) it prints that the local credential is
   gone *and* that any refresh token issued remains valid at the provider,
   rather than letting a local delete read as a revocation.

**Still open, carried from S-K2 and unchanged by S-K3:** no live consent screen
has ever been run. `ATLASSIAN.client_id` ships empty, so `praxis auth login
--provider atlassian` currently exits with "no client_id registered" by design.
Registering a public Atlassian OAuth (3LO) app and completing one real consent
flow is a founder action; until it happens, no material may say Confluence ingest
is *exercised* — only that the client and connector are implemented and tested
against local fakes speaking the documented payload shapes.
