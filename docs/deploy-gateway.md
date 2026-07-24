# Deploying the serving gateway (ADR-0006)

The gateway is a **stateless** MCP-over-HTTP/SSE server. It serves a pushed,
hash-sealed brain from a content-addressed filesystem store. It runs **no
inference** and never receives a raw repo — only sealed artifacts, on explicit
`praxis push`.

## Configuration (env only — no config files, no secrets in the image)

| Var | Default | Purpose |
|---|---|---|
| `PRAXIS_SESSION_SECRET` | *(none → shared-token mode)* | **Per-user mode (ADR-0007).** HMAC secret for session tokens; enables GitHub-identity auth + per-workspace ownership + member sharing. Keep in a secret manager, never in the image. Rotating it invalidates every live session. |
| `PRAXIS_CLOUD_TOKEN` | *(none → auth OFF)* | Shared-token mode (ADR-0006) bearer. **Ignored when `PRAXIS_SESSION_SECRET` is set.** |
| `PRAXIS_CLOUD_STORE` | `./praxis-cloud-store` | Blob + ref + `owners.json`/`members.json`/`revoked.json` directory. Mount a **persistent volume** here. |
| `PRAXIS_CLOUD_HOST` | `127.0.0.1` | Bind address. Containers set `0.0.0.0`. |
| `PRAXIS_CLOUD_PORT` | `8899` | Listen port (Cloud Run's injected `$PORT` wins). |

**Two auth modes**, selected purely by whether `PRAXIS_SESSION_SECRET` is set:

- **Shared-token (ADR-0006):** one bearer for a single operator. Routes: `POST /push`,
  `GET /pull`, `POST /mcp` (SSE-negotiated), `GET /health` (unauthenticated liveness).
- **Per-user (ADR-0007), recommended for teams:** GitHub-identity auth + workspace
  ownership + read-only sharing. Adds `POST /auth/github` (open — exchange a GitHub
  token for a session token), `POST /workspace` (provision under your own login),
  `POST /workspace/members` (owner-only — grant a teammate read access by login or
  github_id). `/push` + `/workspace` stay owner-only; `/mcp` + `/pull` allow shared
  members; cross-tenant access → 403. Clients use `praxis login --remote <url>`.

## TLS (required in production)

The gateway speaks **plain HTTP** — the bearer token is only as safe as the
transport. Terminate TLS in front of it:
- **Managed hosts** (Fly.io `force_https`, Render, Railway) provide HTTPS and
  proxy to the container's HTTP port — nothing to configure in the gateway.
- **Self-host:** put a TLS-terminating reverse proxy (Caddy/nginx) ahead of it.

## Self-host (Docker Compose)

```bash
PRAXIS_CLOUD_TOKEN=$(openssl rand -hex 32) docker compose up -d --build
# gateway on http://localhost:8899 ; store persists in the praxis-brain-store volume
```

## Free host (Fly.io)

```bash
fly apps create praxis-gateway
fly volume create praxis_brain_store --size 1
fly secrets set PRAXIS_CLOUD_TOKEN=$(openssl rand -hex 32)   # never in fly.toml
fly deploy
```

## Live deploy (Cloud Run, per-user mode)

The production gateway runs on Cloud Run (project `praxis-gw-fbfa3c`, service
`praxis-gateway`, region `us-central1`) with `PRAXIS_SESSION_SECRET` from Secret
Manager and a GCS-backed volume at `/data`. Redeploy from **PowerShell** (git-bash
MSYS mangles `/data`; GCS-volume flags are `gcloud alpha` only; quote comma-bearing
flag values whole or PowerShell array-splits them):

```powershell
gcloud alpha run deploy praxis-gateway --source . `
  --project praxis-gw-fbfa3c --region us-central1 `
  --no-invoker-iam-check `
  "--add-volume=name=brainstore,type=cloud-storage,bucket=praxis-gw-fbfa3c-brain-store" `
  "--add-volume-mount=volume=brainstore,mount-path=/data" `
  --set-env-vars="PRAXIS_CLOUD_STORE=/data,PRAXIS_CLOUD_HOST=0.0.0.0" `
  --set-secrets="PRAXIS_SESSION_SECRET=praxis-session-secret:latest"
```

`owners.json` / `members.json` / `revoked.json` persist in the GCS volume with zero
code change. Rotating `praxis-session-secret` invalidates every live session.

## Point the CLI at it

```bash
export PRAXIS_CLOUD_URL=https://praxis-gateway.fly.dev
export PRAXIS_CLOUD_TOKEN=<the-same-token>

praxis build                       # compile locally (raw repo never leaves)
praxis push                        # upload the sealed brain; local copy deleted
praxis connect --remote $PRAXIS_CLOUD_URL --workspace <id>   # IDEs serve fileless
```

The brain then lives only at the endpoint, behind the token. `praxis pull` is the
explicit offline/inspection escape hatch; `connect --remote` is the default
consumption path and materializes nothing on the employee's disk.
