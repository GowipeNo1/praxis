# ADR-0013 — One shared core: praxis-cli depends on praxis (S-P1)

**Status:** Accepted (2026-07-27) — implemented as S-P1.
**Relates to:** ADR-0003 (served skills sealed in the brain hash), ADR-0006 (compile local, serve hosted), ADR-0010 (`ask` answers from the brain). Supersedes nothing; it removes the duplication that let ADR-0010's decision hold in one repo and not the other.
**Numbering note:** the S-P1 sprint definition names this "ADR-0012". That number was taken the same day by ADR-0012 (single contact email), so this ADR and its sibling shipped as 0013/0014. Numbering only — the substance is the sprint's.

## Context

`praxis` (the compiler + server) and `praxis-cli` (the client surface) were **copy-forked, not shared**. Four modules existed twice:

| Module | kernel | praxis-cli |
|---|---|---|
| `brain/artifact.py` | 264 lines | `runtime/brain/artifact.py`, 206 |
| `brain/mcp_server.py` | 391 lines | `runtime/brain/mcp_server.py`, 256 |
| `distiller/skill_distiller.py` | 507 lines | `runtime/skills/skill_distiller.py`, 507 |
| `cloud/client.py` | 184 lines | `services/cloud_client.py`, 238 |

Neither package imported the other, and **both declared a console script named `praxis`** — installing both into one environment is a collision decided by install order.

**The fork had already shipped a bug, and it is why this ADR exists rather than a style guideline.** S-R8's `ask` honesty fix (ADR-0010 §5/§6 — corpus-derived term filtering, permalinks on served claims) landed in praxis-cli's copy only. The cloud gateway serves **the kernel's** copy. So `src/praxis/brain/mcp_server.py` joined compiler-composed `human_readable` strings into an "answer" with no corpus document-frequency filter, while `runtime/brain/mcp_server.py` had `_discriminating_terms()`. That is the root cause of the recorded 2026-07-26 demo blocker — `ask` answered instead of refusing, rendering a README marketing line under predicate `prohibits`. It had been logged as a defect with no cause for a month.

The forward-looking argument is the same one at larger scale: S-K3–S-K5 add three more connectors. Across a fork that is three features written twice, or three that drift the same way. **Unifying is the cheapest path to feature velocity, not a detour from it.**

Four shapes were considered. The founder chose **CLI depends on kernel** over merging the repos, over a parity gate that diffs the copies in CI, and over making the kernel internal-only.

## Decision

**1. `praxis` is the shared core and becomes a library.** It holds the compiler, the brain artifact format, the MCP serving logic, the distiller and the cloud transport. It **drops its `praxis = praxis.main:run` console script**; the gateway runs as `python -m praxis.cloud.gateway`. Exactly one distribution owns the `praxis` command.

**1a. The core's *distribution* is named `praxis-core`; its *import package* stays `praxis`.** This was forced by discovery, not preference: **`praxis` is an existing public PyPI project** (an unrelated ML library, currently 1.4.0). A dependency on the bare name does not resolve to us — the first clean-venv install attempt failed with `ResolutionImpossible` because pip went to PyPI and tried to satisfy `praxis>=0.1.0` with a stranger's package that needs `lingvo`/`jaxlib`. Distribution and import names need not match, so `import praxis` is unchanged everywhere and no source moved. Had this not been caught, `pip install praxis-cli` on any machine with network access would have installed someone else's library and failed at import.

**2. `praxis-cli` is the client surface and takes `praxis` as a dependency.** It keeps everything a *user* touches — commands, console rendering, config, identity, connect wiring — and imports the core rather than carrying a copy of it. It keeps the `praxis` console script.

**3. The reconciliation direction is part of the decision, not an implementation detail.** For `brain/mcp_server.py` and `cloud/client.py`, **the CLI's behaviour moves into the kernel** — the CLI carries `_discriminating_terms()`, the refusal path, the honest render, and S-R9's read-back-before-delete. Merging in that direction *is* the `ask` fix, and it lands in the copy the gateway actually serves. Merging the other way would silently un-ship S-R8 and S-R9. For `brain/artifact.py` the kernel stays canonical, with the CLI's S-R10 fail-closed deltas folded in explicitly rather than by overwrite.

**4. Contracts are shared, and they already matched.** `ClaimContract`, `EntityContract` and `RelationshipContract` were verified semantically identical across the repos before deletion (the only difference was a `from __future__ import annotations` line); `BrainManifestContract` differed by one comment. The client uses `praxis.contracts.*`. Nothing about the wire format, `BRAIN_FORMAT_VERSION`, `BRAIN_SCHEMA_VERSION` or `PROTOCOL_VERSION` changes.

**5. Proprietary, unchanged.** Both repos stay proprietary, no LICENSE file, no OSS language. A shared core is not a public one.

## Consequences

- Every sprint after this is written once instead of twice. Connector work (S-K3–S-K5) lands in one place.
- The deployed gateway inherits the `ask` fix. The demo blocker is fixed by the merge itself rather than by a second patch.
- **Honest ceiling — dependency resolution.** The sprint definition says praxis is "published to the same private index". **No private index exists**, and standing up hosted private-index infrastructure is GA/S9 territory, which is explicitly not open. Today the "index" is a directory of built wheels: a clean-venv install resolves the dependency with `pip install --find-links <dist> praxis-cli`. That satisfies the guarantee this ADR needs (the dependency resolves for a real install, one console script on PATH) and is honestly short of a partner typing `pip install praxis-cli` against a hosted index. A direct PEP 508 git reference was rejected because it would bake a private repo URL into a published wheel. Revisit when a partner install flow needs it, not before.
- **Honest ceiling — one environment.** Because both packages once declared `praxis`, an environment with an *old* `praxis` wheel installed alongside the new `praxis-cli` can still shadow the command. Removing the kernel's console script fixes new installs; it cannot retroactively clean an existing environment. `praxis --help` naming its own package is the check.
