"""S-G1 eval: graded-confidence resolution + resolved-vs-external imports.

Capability eval  — a labeled holdout of 150 real import lines sampled from the
donor TS tree (`tests/fixtures/import_holdout.jsonl`, labels hand-audited, the
resolver never ran during labelling): every row's strategy and resolved path
must match, and the "resolved" bucket must be exact.

Regression eval — the ADR-0001 invariant on the claims tree-sitter emits: the
`object` stays a verbatim substring of the chunk text, and confidence is no
longer the flat 0.9 constant.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from praxis.compiler.extractors.resolution import (
    STRATEGY_CONFIDENCE, import_specifier, resolve_import,
)
from praxis.contracts.chunk_contract import ChunkContract

HOLDOUT = Path(__file__).parent / "fixtures" / "import_holdout.jsonl"
WS, REPO = "ws", "eldrion-os"


def _rows():
    return [json.loads(line) for line in HOLDOUT.read_text(encoding="utf-8").splitlines() if line]


def _chunk(text, path, language="typescript"):
    return ChunkContract(
        id="c1", document_id="d1", workspace=WS, repository=REPO, path=path,
        language=language, index=0, start_line=1, end_line=text.count("\n") + 1,
        checksum=hashlib.sha256(text.encode()).hexdigest(), text=text, metadata={},
    )


# ── capability: the labeled holdout ──────────────────────────────────────────

def test_holdout_strategy_labels_match():
    rows = _rows()
    assert len(rows) == 150, "holdout was resampled — re-audit before trusting it"
    wrong = [
        (r["path"], r["specifier"], r["strategy"], resolve_import(r["specifier"], r["path"])[0])
        for r in rows
        if resolve_import(r["specifier"], r["path"])[0] != r["strategy"]
    ]
    assert not wrong, f"{len(wrong)}/{len(rows)} mislabeled: {wrong[:5]}"


def test_holdout_resolved_bucket_is_exact():
    """Precision on the bucket the product actually leans on must be 1.0."""
    rows = [r for r in _rows() if r["strategy"] == "relative-path"]
    assert rows, "holdout has no resolved rows"
    bad = [
        (r["specifier"], r["resolved"], resolve_import(r["specifier"], r["path"])[1])
        for r in rows
        if resolve_import(r["specifier"], r["path"])[1] != r["resolved"]
    ]
    assert not bad, f"resolved-bucket precision {1 - len(bad)/len(rows):.3f}: {bad[:5]}"


def test_external_and_ambiguous_never_claim_a_resolved_path():
    for r in _rows():
        if r["strategy"] != "relative-path":
            assert resolve_import(r["specifier"], r["path"])[1] is None


def test_confidence_is_banded_by_strategy_not_constant():
    seen = {resolve_import(r["specifier"], r["path"])[2] for r in _rows()}
    assert len(seen) >= 3, f"confidence still effectively constant: {seen}"
    assert (
        STRATEGY_CONFIDENCE["relative-path"]
        > STRATEGY_CONFIDENCE["ambiguous"]
        > STRATEGY_CONFIDENCE["external"]
    )


def test_specifier_extraction_is_verbatim_on_the_holdout():
    for r in _rows():
        got = import_specifier(r["line"])
        assert got == r["specifier"], (r["line"], got)
        assert got in r["line"]


# ── regression: the ADR-0001 invariant on emitted claims ─────────────────────

TS_SRC = (
    "import { EldrionDB } from '../lib/database/eldrion_db';\n"
    "import crypto from 'node:crypto';\n"
    "import { Local } from './local_thing';\n"
    "export class Foo { run() { return 1; } }\n"
)


def _ts_claims(src, path, language):
    pytest.importorskip("tree_sitter_language_pack")
    from praxis.compiler.providers.tree_sitter import TreeSitterCompiler

    ts = TreeSitterCompiler()
    if language not in ts.supported_languages:
        pytest.skip(f"{language} grammar not bundled")
    return ts.compile_chunk(_chunk(src, path, language), WS)[1]


def test_emitted_import_objects_stay_verbatim_substrings():
    claims = _ts_claims(TS_SRC, "core/src/audit/audit_service.ts", "typescript")
    assert claims
    for c in claims:
        assert c.object in TS_SRC, c.object


def test_emitted_imports_carry_strategy_and_resolved_path():
    claims = {
        c.object: c
        for c in _ts_claims(TS_SRC, "core/src/audit/audit_service.ts", "typescript")
        if c.predicate == "imports"
    }
    assert set(claims) == {"../lib/database/eldrion_db", "node:crypto", "./local_thing"}

    internal = claims["../lib/database/eldrion_db"]
    assert internal.metadata["resolution_strategy"] == "relative-path"
    assert internal.metadata["resolved_path"] == "core/src/lib/database/eldrion_db"
    assert internal.confidence == STRATEGY_CONFIDENCE["relative-path"]

    external = claims["node:crypto"]
    assert external.metadata["resolution_strategy"] == "external"
    assert "resolved_path" not in external.metadata
    assert external.confidence == STRATEGY_CONFIDENCE["external"]


def test_no_claim_carries_the_old_flat_constant():
    claims = _ts_claims(TS_SRC, "core/src/audit/audit_service.ts", "typescript")
    assert len({c.confidence for c in claims}) > 1
    assert all(c.metadata.get("resolution_strategy") for c in claims)


def test_c_include_quoted_is_internal_angle_is_external():
    src = '#include "local.h"\n#include <stdio.h>\nint add(int a){return a;}\n'
    claims = {c.object: c for c in _ts_claims(src, "src/core/main.c", "c") if c.predicate == "imports"}
    assert claims["local.h"].metadata["resolution_strategy"] == "relative-path"
    assert claims["local.h"].metadata["resolved_path"] == "src/core/local.h"
    assert claims["stdio.h"].metadata["resolution_strategy"] == "external"
