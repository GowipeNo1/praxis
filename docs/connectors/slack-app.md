# Slack connector — install, consent, and data handling (S-K4)

The Slack connector has two inputs and **one** compile path:

| Input | How you get it | Command |
|---|---|---|
| Workspace export ZIP | A workspace owner exports it from Slack | `praxis build --slack export.zip` |
| Live workspace | The praxis Slack app, installed by a workspace owner | `praxis slack fetch --out slack.zip` then the same `build` |

`praxis slack fetch` writes the **documented export layout**, so the live path and
the export path compile through identical code. That is not a convenience — it is
the S-K4 gate (`tests/test_slack_live.py::test_live_ingest_matches_export_ingest_field_for_field`).

## Consent flow

Slack workspace data is a company's private data. Access is granted by a **workspace
owner or admin**, per install, and is visible and revocable by them at any time.

1. A workspace owner creates a Slack app (https://api.slack.com/apps → *From scratch*)
   in **their own** workspace. Praxis does not operate a shared multi-workspace app,
   so no praxis-controlled credential ever has access to a partner's Slack.
2. Under **OAuth & Permissions**, add the bot token scopes in the table below —
   and nothing else. Slack shows the requested scopes on the install screen; that
   screen is the consent record.
3. **Install to Workspace.** Slack asks the owner to approve the listed scopes.
4. Slack issues a bot token (`xoxb-…`). Invite the bot to each channel to be
   compiled (`/invite @praxis`) — a channel it is not in returns `not_in_channel`
   and is fetched from no other route.
5. Provide the token to praxis **through the environment only**:
   `export SLACK_TOKEN=xoxb-…`. It is never written to a praxis config file, never
   passed as a CLI flag (shells log those), and never leaves the machine except to
   `slack.com`.

### Scopes requested, and why each one

| Scope | Why it is needed | Refused without it |
|---|---|---|
| `channels:read` | list public channels and their ids | nothing to fetch |
| `channels:history` | read messages in channels the bot was invited to | no message content |
| `users:read` | resolve `U01…` to a display name for message attribution | authors show as raw ids |

Not requested, deliberately: `groups:*` / `im:*` / `mpim:*` (private channels and
DMs), `files:read`, `chat:write`, or any admin scope. The connector is read-only
over public channels the bot was explicitly invited to, and asking for less is the
point — see ADR-0011's rule that scopes are decided per connector when it is built,
never speculatively.

## Revoking access

A workspace owner can **revoke** at any time, and it takes effect immediately at
Slack, independent of anything on the praxis side:

- *Settings & administration → Manage apps →* select the app *→ Remove App*, or
- *OAuth & Permissions →* **Revoke All OAuth Tokens**.

On the praxis side, `unset SLACK_TOKEN` and delete the fetched ZIP. Praxis stores
no Slack refresh token and holds no long-lived Slack credential of its own — there
is nothing on our side to revoke, because there is nothing on our side.

## What is stored, where

- **`praxis slack fetch` writes raw API JSON into a ZIP on the operator's own
  machine.** This is a cache, exactly like `praxis fetch` and
  `praxis confluence fetch`; it is not redacted, and it is not different from the
  export ZIP a Slack admin would have downloaded.
- **Redaction happens at ingest, before anything is persisted into a brain.**
  Emails, phone numbers, and credential-shaped strings (including `xoxb-` tokens)
  are replaced by `redact()` *before* a chunk or checksum exists, so raw PII never
  enters the compiled artifact. Asserted, not assumed:
  `tests/test_slack_live.py::test_pii_is_redacted_before_persistence_on_the_live_path`.
- **No Slack content reaches a third-party LLM.** The Slack pipeline is
  deterministic end to end — the connector makes zero LLM calls, and
  `CLAUDE.md` invariant 6 forbids sending partner data to one.
- **No Slack content and no Slack token reaches the praxis cloud.** Compilation is
  local (ADR-0006); only a sealed brain artifact is pushed, and only on an explicit
  `praxis push`. Enforced structurally:
  `tests/test_slack_live.py::test_connector_never_imports_the_cloud`.

## DPA position

For a partner engagement, the data-processing terms that apply are the partner's
own **DPA with Slack (Salesforce)** — the data stays inside the partner's Slack
tenancy and their operator's machine, and praxis-the-company is not a processor of
it, because it never receives it. A praxis DPA becomes relevant only for the
hosted-serving path (ADR-0006), which receives the **sealed artifact** and not the
source workspace; that document is a founder/legal deliverable and does not exist
yet. **No material may claim praxis has a signed DPA covering Slack ingest.**

## Honest limits (S-K4, recorded rather than discovered later)

- **No real workspace has been fetched.** The fetch half is driven end to end
  against a local stdlib fake serving Slack's documented Web API response shapes.
  It proves the client reads that layout; it does **not** prove a real installed
  app returns exactly this. Registering an app and installing it needs a workspace
  owner at a consent screen — the same founder-gated open item S-K2 and S-K3 carry.
- **Public channels only.** Private channels, DMs, and files are out of scope by
  scope choice, above.
- **Threaded replies are not fetched.** `conversations.history` returns parent
  messages; `conversations.replies` is a per-thread call and is not made. A manual
  export *does* contain replies, so on a threaded channel the live ZIP is a subset
  — parity holds on what is fetched, not on what Slack holds. Upgrade path is one
  extra call per `thread_ts`; not taken until a partner's rules live in threads.
- **Per-day file names are UTC**, where a real export uses the workspace timezone.
  Message *order* — and therefore every chunk index and claim id — is unaffected.
