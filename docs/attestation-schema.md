# Compilation attestation schema (ADR-0020, S-X4)

`praxis build` embeds an `attestation` block in `manifest.json`. It records what
was compiled and what came out, so any party **with source access** can re-run
the deterministic compiler and byte-compare:

```bash
praxis verify --recompute --source <path to the attested corpus>
```

`manifest.json` is excluded from `brainHash` by construction (`artifact.py`
`_collect_hashable_files`), so recording the attestation cannot change the sealed
content it describes — asserted by
`tests/test_attestation.py::test_attestation_does_not_change_brain_hash`.

## Shape

```json
{
  "attestationVersion": "1",
  "source":   { "kind": "docs", "path": "F:/repo", "repo": "local/repo", "link": null },
  "toolchain": { "compilerVersion": "2.0.0-alpha", "schemaVersion": "1",
                 "python": "3.14", "platform": "win32" },
  "config":   { "llmJudge": false, "llmBackup": false, "deterministic": true },
  "inputDigests": { "CONTRIBUTING.md": "<sha256>", "skills/rule.md": "<sha256>" },
  "outputHash": "<brainHash>",
  "compiledBy": null
}
```

| Field | Meaning | Compared by `--recompute` |
|---|---|---|
| `attestationVersion` | Schema version of this block. | no |
| `source` | Where the corpus came from: `kind` (one per registered ingest connector — `docs` \| `cache` \| `slack` \| `code`), the compiling machine's `path`, the `repo` label used for claim provenance, and `link` — the permalink domain a link-bearing connector (`slack`) was built with, `null` for connectors that carry their own URLs. | `kind` selects the connector and `link` is replayed into it, so a link-bearing build reproduces; `path` is machine-local and overridable with `--source` — never compared |
| `toolchain` | `compilerVersion`, `schemaVersion`, interpreter `python` (major.minor), `platform`. | reported as a **note**, not a failure — a verifier legitimately differs here, and a real divergence surfaces as an `outputHash` mismatch instead |
| `config` | The env switches that decide reproducibility: `llmJudge`, `llmBackup`, and derived `deterministic`. | **yes** — and an attested build with `deterministic: false` fails outright: an LLM tier in the loop makes the output model-dependent, so there is no reproducibility claim to check |
| `inputDigests` | `{relpath: sha256}` over every file the compiler read. Source files use the connector's own enumeration (`local_docs._iter_doc_files`) so the digest set cannot drift from what was compiled; certified skills folded into the artifact appear under `skills/`. | **yes** — added / missing / changed inputs are each named |
| `outputHash` | The resulting `brainHash`, stamped by `write_artifact`. | **yes** |
| `compiledBy` | ADR-0009 identity, from `PRAXIS_IDENTITY` when the compiling machine states one; `null` otherwise. Never invented. | reported as a note |

## What this does and does not prove

**Does:** a third party holding the same source can confirm that this exact
artifact is what the pinned inputs compile to, and can localise any divergence to
a named input file or to the output hash.

**Does not:** prove anything to a party *without* source access, and does not
attest the toolchain binary itself (a modified compiler on the verifier's machine
produces a mismatch, not an explanation). Verification without source access is
precisely the gap ADR-0015's zkVM probe must close; building this rung first is
what makes that gap a measured boundary rather than a guess.

Cross-machine reproducibility is asserted by
`tests/test_attestation.py::test_independent_compiles_agree`, which varies cwd,
`HOME`/`TMP`, both stores, and the absolute source path across two subprocesses.
It does **not** vary OS or interpreter build — that residual is untested.
