# Verifiable-answer schema (ADR-0022, S-X2)

Every claim and skill served over MCP carries what a consumer needs to check it
against a Merkle root **pinned out-of-band**:

```bash
python tools/verify_answer.py --root <64-hex> response.json
```

`response.json` is the decoded result of an `ask` / `search` / `skills` /
`get_context` tool call. Exit **0** verified · **1** a check failed · **2**
nothing verifiable in the input.

The verifier is stdlib-only and imports nothing from praxis — copy the single
file anywhere. It needs no artifact, no network, and no install.

## Shape — a served claim

```json
{
  "id": "c1",
  "subject": "deploys",
  "predicate": "requires",
  "object": "Deploys must be approved by a second engineer.",
  "confidence": 0.9,
  "statement": "Deploys must be approved by a second engineer.",
  "source": "compiler",
  "evidence_url": "docs/handbook.md#L9-L9",
  "sealed": "{\"confidence\":0.9,\"id\":\"c1\",\"object\":\"Deploys must be…\",…}",
  "merkle_path": [{"side": "right", "hash": "<64-hex>"}, …],
  "root": "<64-hex>",
  "certifier": null
}
```

| Field | Meaning | Checked by `verify_answer.py` |
|---|---|---|
| `id` | Claim id. Names the sealed leaf: `claim/<id>`. | **yes** — the leaf path is rebuilt from it, so a claim cannot be replayed under a different id, and the sealed record's own `id` must agree |
| `sealed` | The **exact leaf preimage**: this claim's line in `claims/claims.jsonl`, verbatim (sorted keys, compact separators — the canonical form `_jsonl` writes). | **yes** — hashed into the leaf |
| `merkle_path` | Sibling hashes from the leaf to the root, each tagged `left`/`right`. Length ~log₂(units). | **yes** — folded per RFC 6962 (leaf/node prefix bytes, odd nodes promoted) |
| `root` | The root the server claims to be serving under. | **yes** — must equal the pinned root, checked *before* any hashing. A response is never allowed to supply its own trust anchor. |
| `certifier` | ADR-0009 identity from `manifest.attestation.compiledBy`; `null` when the artifact states none. Never invented. | no — reported, not enforced |
| `object`, `subject`, `predicate`, `evidence_url`, `statement` | The human-facing fields. | **yes** — each must equal the corresponding value inside `sealed` (`statement` ↔ `metadata.human_readable`, `evidence_url` ↔ `metadata.evidence_url`) |

That last row is the one that does the real work. Inclusion alone proves *some*
claim is in the artifact; the cross-check proves it is **the claim being shown**.
Without it a gateway could prove one claim and print another.

## Shape — a served skill

`skills(name=…)` returns `{name, content, merkle_path, root, certifier}`. The
leaf path is `skills/<name>` and `content` is its preimage; there is no
cross-check row because the content *is* what is displayed.

## What the tree covers

The root is taken over `sealed_units(files)` — every artifact file **plus** one
leaf per claim under `claim/<id>`, derived from `claims/claims.jsonl` rather
than stored twice. A file-level tree could only prove `claims.jsonl` as a
whole, which would mean shipping every claim with every answer.

`root: null` on a served item means the item is not provable (a pre-S-X1
artifact, or a path outside the tree). The verifier then fails closed — an
unprovable answer says so rather than shipping a proof shape that would verify
against nothing.

## What this does *not* establish

The root is a **commitment**, not an authenticity claim. A consumer who takes
the root from the same gateway that served the answer has gained nothing. Root
distribution out-of-band — the S-X3 transparency log, or a signed manifest — is
what closes that, and it has not shipped. Materials may say a served answer is
checkable against a pinned root; they may **not** say hosted serving is
"trustless" or "auditable without trusting us".

## Tests

`tests/test_verifiable_answers.py` — the verifier runs against a **live HTTP
gateway** response in a subprocess with `PATH`/`PYTHONPATH` cleared and cwd
outside the repo; a gateway monkeypatched to alter one word of a served claim
exits 1, as does the thorough version that rewrites the sealed bytes too, and a
claim replayed under another id.
