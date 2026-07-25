# ADR-0008 — Local-only telemetry, one authoritative opt-out (S-R3)

**Status:** Accepted (2026-07-25) — implemented as S-R3, eval-first (RED→GREEN), no-network guardrail asserted by test.
**Relates to:** ADR-0006 (residency: raw repo/brain content never reaches our cloud) — telemetry does not weaken that boundary; it is counters that never leave the machine at all.

## Context

The privacy doc and the design-partner kit told partners `praxis config set telemetry off` works and that a `TelemetryService` records operational counters. Neither was true: the service was never instantiated, `~/.praxis/telemetry.json` was never created, and the opt-out failed twice over — wrong key (`ConfigContract` has `telemetry_enabled`, the command used `telemetry`), unaccepted value (`off`), and `is_enabled()` read a cwd-local `.praxis/config.toml` while `config set` wrote `~/.praxis/config.json`: two files, two key names, wired to nothing. The choice was delete-the-claim (this track's docs-honest default) or implement-what's-described. The founder chose to implement — the one exception on the S-R track.

## Decision

**1. What is counted (local operational metrics only).** Event counters (`build`, `skill_read`) and the pre-existing 3-layer/funnel structure the service already defines: compiler metrics (files/entities/claims/relationships/compile-time), brain-health metrics (graph size, coverage, orphans, duplicates), runtime metrics (latency, cache-hit, request type, connector), and adoption-funnel stages. **Never collected:** source code, prompts, file contents, tokens, claim text, permalinks, identities.

**2. Local-only and never transmitted.** All counters are written to `~/.praxis/telemetry.json` on the machine that ran the command. There is no network path — no HTTP client, no socket, no endpoint. This is asserted by a test that fails if any record path opens a socket (`test_no_network_ever`), not left to intent. This is consistent with and stricter than ADR-0006 residency: ADR-0006 lets the *sealed brain* cross on explicit push; telemetry crosses **never**.

**3. Where stored.** `~/.praxis/telemetry.json`. Opt-out state lives in `~/.praxis/config.json` — the same file `praxis config set` writes.

**4. One authoritative opt-out, two surfaces reading one file.**
- `praxis config set telemetry off` — `telemetry` is a user-facing alias for the contract field `telemetry_enabled`; values `on`/`off` (and the existing `true/false/1/0/yes/no`) are accepted.
- `PRAXIS_TELEMETRY=0` (also `off`/`false`/`no`).
Both are read by `TelemetryService.is_enabled()`, which reads `~/.praxis/config.json` — the exact file the setter writes. When disabled, no counter is recorded and `telemetry.json` is not created.

## Consequences

- The privacy doc and kit now describe real behaviour (updated in both doc copies; Eldrion redeploy publishes the site copy).
- `TelemetryService` is instantiated via `container.get_telemetry_service()`; `build` and the MCP skill-read path bump counters fail-open (telemetry never breaks serving or building).
- **Honest ceiling:** the funnel/3-layer recording methods beyond `build`/`skill_read` exist but only `build` and `skill_read` are wired to real call sites so far; the rest record when a caller invokes them. No aggregation, rotation, or export surface is built — the file is a plain local JSON counter (YAGNI until a real need).
