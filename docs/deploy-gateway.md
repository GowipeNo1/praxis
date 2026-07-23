# Deploying the serving gateway (ADR-0006)

The gateway is a **stateless** MCP-over-HTTP/SSE server. It serves a pushed,
hash-sealed brain from a content-addressed filesystem store. It runs **no
inference** and never receives a raw repo — only sealed artifacts, on explicit
`praxis push`.

## Configuration (env only — no config files, no secrets in the image)

| Var | Default | Purpose |
|---|---|---|
| `PRAXIS_CLOUD_TOKEN` | *(none → auth OFF)* | Bearer token clients must present. **Always set in production.** |
| `PRAXIS_CLOUD_STORE` | `./praxis-cloud-store` | Blob + ref directory. Mount a **persistent volume** here. |
| `PRAXIS_CLOUD_HOST` | `127.0.0.1` | Bind address. Containers set `0.0.0.0`. |
| `PRAXIS_CLOUD_PORT` | `8899` | Listen port. |

Routes: `POST /push`, `GET /pull`, `POST /mcp` (SSE-negotiated), `GET /health`
(unauthenticated liveness — everything else requires the bearer token).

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
