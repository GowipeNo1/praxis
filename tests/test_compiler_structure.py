"""Structure-extraction tests: Python ast (Tier 1), path hierarchy (gap fix),
regex fallback, and registry wiring. tree-sitter (Tier 2) is exercised only when
`praxis-core[code]` is installed."""
from __future__ import annotations

import hashlib

import pytest

from praxis.contracts.chunk_contract import ChunkContract
from praxis.compiler.providers.source import SourceCompiler
from praxis.compiler.registry import build_default_registry
from praxis.compiler.compiler import KnowledgeCompiler

WS, REPO = "ws", "eldrion-os"


def _chunk(text, path="surfaces/cli/app.py", language="python", declaration=None):
    meta = {"declaration": declaration} if declaration else {}
    return ChunkContract(
        id="c1", document_id="d1", workspace=WS, repository=REPO, path=path,
        language=language, index=0, start_line=1, end_line=text.count("\n") + 1,
        checksum=hashlib.sha256(text.encode()).hexdigest(), text=text, metadata=meta,
    )


def _triples(claims):
    return {(c.subject, c.predicate, c.object) for c in claims}


def test_python_ast_extracts_imports_inherits_calls_defines():
    src = (
        "import os\n"
        "from pathlib import Path\n"
        "class Foo(Base):\n"
        "    def run(self):\n"
        "        helper()\n"
    )
    _, claims, rels = SourceCompiler().compile_chunk(_chunk(src), WS)
    t = _triples(claims)
    assert ("surfaces/cli/app.py", "imports", "os") in t
    assert ("surfaces/cli/app.py", "imports", "pathlib") in t
    assert ("surfaces/cli/app.py", "contains", "Foo") in t
    assert ("surfaces/cli/app.py", "contains", "run") in t
    assert ("Foo", "inherits", "Base") in t
    assert ("run", "calls", "helper") in t
    assert any(r.type == "inherits" for r in rels)


def test_partial_chunk_falls_back_to_declaration_regex():
    # Not valid as a standalone module -> ast fails -> regex fallback on declaration.
    _, claims, _ = SourceCompiler().compile_chunk(
        _chunk("    return helper(", declaration="def run(self):"), WS
    )
    assert ("surfaces/cli/app.py", "contains", "run") in _triples(claims)


def test_path_hierarchy_makes_dirs_queryable():
    ents, claims, _ = KnowledgeCompiler(build_default_registry()).compile([_chunk("import os\n")], WS)
    names = {e.name for e in ents}
    # every ancestor of the file path becomes an entity
    assert "surfaces" in names and "surfaces/cli" in names and "surfaces/cli/app.py" in names
    t = _triples(claims)
    assert (REPO, "contains", "surfaces") in t
    assert ("surfaces", "contains", "surfaces/cli") in t
    assert ("surfaces/cli", "contains", "surfaces/cli/app.py") in t


def test_registry_keeps_python_on_source():
    reg = build_default_registry()
    assert reg.resolve("python").compiler_name == "source"


def test_tree_sitter_optional_when_installed():
    ts_mod = pytest.importorskip("tree_sitter_language_pack")  # skip if praxis-core[code] absent
    from praxis.compiler.providers.tree_sitter import TreeSitterCompiler
    ts = TreeSitterCompiler()
    if "go" not in ts.supported_languages:
        pytest.skip("go grammar not bundled")
    go = "package main\nimport \"fmt\"\nfunc Hello() { fmt.Println(\"hi\") }\n"
    _, claims, _ = ts.compile_chunk(_chunk(go, path="main.go", language="go"), WS)
    assert ("main.go", "contains", "Hello") in _triples(claims)
