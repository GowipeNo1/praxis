# Borrowable patterns from codebase-memory-mcp

Source: `F:\Desktop\praxis\codebase-memory-mcp` (local clone, gitignored — not committed, MIT licensed).
Read against praxis's actual code, not just its README: [src/pipeline/pipeline.h](../../codebase-memory-mcp/src/pipeline/pipeline.h), `pass_gitdiff.c`, `pass_pkgmap.c`.

Purpose: catalog what's actually missing from praxis's own extractor
([tree_sitter.py](../../src/praxis/compiler/providers/tree_sitter.py),
[evidence.py](../../src/praxis/compiler/extractors/evidence.py)) — not a re-description of their README.
Nothing here is implemented. No sprint scoped yet.

## What praxis already has (skip these)

- Deterministic evidence/entity/claim IDs (`evidence.py`) — comparable to their node/edge model.
- Per-language tree-sitter extraction, coarse but working (`tree_sitter.py`).
- Faithfulness gate (ADR-0001) they have no equivalent of — praxis's evidence model is stricter than theirs.

## What's actually missing, in order of leverage

### 1. Graded-confidence resolution instead of flat 0.9

`tree_sitter.py:99` hardcodes `confidence=0.9` for every `contains` claim and every `imports` claim —
whether the import is a same-file relative path or an unresolvable bare specifier, both get identical
confidence. Their `cbm_registry_resolve()` ([pipeline.h:184-291](../../codebase-memory-mcp/src/pipeline/pipeline.h#L184)) returns a
`{qualified_name, strategy, confidence, candidate_count}` tuple, trying strategies in priority order
(import-map exact match → same-module → qualified → fuzzy short-name) and scoring each band
(`cbm_confidence_band`, fuzzy match = 0.40 single-candidate / 0.30 multiple).

**Portable idea:** tag every resolved claim with *which* strategy produced it and a confidence that
reflects that strategy, not a constant. Cheap to add: a small enum + lookup table in Python, no new
dependency.

### 2. Resolved imports, not raw import text

`tree_sitter.py:101-107` emits `imports` claims whose `object` is the raw import statement text
(`mod[:200]`). It never distinguishes "this resolves to another file in the repo" from "this is an
external package we can't resolve." Their `cbm_pipeline_resolve_relative_import()` does exactly that
split: relative specifiers (`./foo`, `../bar`, bare local names) get normalized to a resolvable path;
bare module names (`lodash`, `django`, `github.com/foo/bar`) return `NULL` and are left external.

**Portable idea:** same split in Python — `./`/`../`/single-dot-prefixed imports resolve against the
importing file's path; everything else is left as an unresolved external reference, tagged as such
rather than silently claimed with the same confidence as a resolved one.

### 3. Git-diff → affected-claims mapping (`pass_gitdiff.c`)

Their gitdiff pass is pure string parsing — no libgit2, just `git diff --name-status` and
`git diff --unified=0` output piped through `strtol`/`strchr` to get `{path, start_line, count}` hunks
per changed file. No new dependency, rung 5/6 on the reuse ladder (stdlib `subprocess` + regex in
Python terms).

**Why it matters for praxis specifically:** CLAUDE.md's gate rule 3 ("probe before scale") and
ADR-0006 ("compilation is local/deterministic by default") both point at incremental compilation as
the natural next step — right now every `compile_chunk` call reprocesses the full chunk regardless of
whether the underlying file changed. Mapping a git diff to affected chunks/claims before recompiling
is the direct fix, and it's the single highest-leverage idea in this list.

### 4. Package-manifest resolution for bare imports (`pass_pkgmap.c`)

Scans discovered files for `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, etc., and builds a
specifier → resolved-module map so `@myorg/pkg`-style bare imports resolve to an in-repo module instead
of being left as unresolvable text. Directly composes with #2 above — the "external" bucket shrinks for
anything that's actually a workspace-internal package.

### 5. Structured skip/error reporting, not silent caps

Their `cbm_file_error_t` ([pipeline.h:98-114](../../codebase-memory-mcp/src/pipeline/pipeline.h#L98)) records
`{path, reason, phase}` for every file that was skipped (oversized / parse timeout / read failure /
partially parsed), surfaced separately from hard errors — the run still succeeds, but nothing is
silently dropped. This is the same principle as this session's own "no silent caps: log what was
sampled/dropped" rule, just already built. Worth mirroring the three-way split (skipped vs.
partially-parsed vs. failed) rather than a single skip list.

### 6. Per-file memoization during resolution

`cbm_registry_reach_cache_begin/_end` and `cbm_registry_resolve_cache_begin/_end` cache resolution
results *within a single file's* resolve pass, since the same callee name recurs many times and
`module_qn` is constant per file — their comment claims ~75% reduction in resolve-chain work on
repetitive codebases (K8s). A trivial `functools.lru_cache`-shaped win if/when praxis's resolution
gets expensive enough to matter (it isn't yet, per YAGNI).

### 7. Index lock (`cbm_pipeline_try_lock` / `cbm_pipeline_lock`)

Global lock preventing two pipeline runs against the same DB concurrently — relevant only if praxis
ever grows a background watcher alongside on-demand `praxis build` runs. Not a current need.

## Explicitly not worth borrowing

- The daemon/coordination-ABI/multi-client-surface machinery — solves a distribution problem praxis
  doesn't have.
- Cypher query engine, 3D graph UI, Louvain community detection — overkill for praxis's claim/skill
  model; praxis doesn't need general-purpose graph querying, it needs cited claims.
- The compressed team-shared artifact format itself (their `graph.db.zst` + `.gitattributes
  merge=ours` trick) — the *mechanism* (compressed binary snapshot, merge=ours to dodge conflicts) is
  reusable if praxis ever wants a local cache artifact, but there's no current candidate for it.

## If any of these get scoped

Record adoption in `SHARED_TASK_NOTES.md` per CLAUDE.md gate rule 8 (reuse-ladder / OSS adoption
logging) — MIT is permissive, no attribution obligation, just a record of what got adopted from where.
