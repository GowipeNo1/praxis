"""S-G2 eval: package-manifest resolution for bare imports.

Capability eval — a bare specifier declared by an in-repo manifest (`package.json`,
`go.mod`, `Cargo.toml`, `pyproject.toml`) resolves to the module that manifest
declares, instead of falling into S-G1's `external` bucket.

Gate eval    — on a monorepo with an internal package split across manifest-declared
modules, a claim that was external before this sprint now resolves internally AND
carries a working evidence permalink (a real file, real lines, containing the claim).

Regression   — relative resolution (S-G1) is unchanged, and an undeclared bare
specifier still says `external` rather than guessing.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from praxis.compiler.extractors.package_map import build_package_map
from praxis.compiler.extractors.resolution import STRATEGY_CONFIDENCE, resolve_import
from praxis.contracts.chunk_contract import ChunkContract

WS, REPO = "ws", "monorepo"

APP_TS = (
    "import { Button } from '@myorg/ui';\n"
    "import { Icon } from '@myorg/ui-icons/solid';\n"
    "import debounce from 'lodash';\n"
    "import { local } from './local_thing';\n"
    "export class App { run() { return 1; } }\n"
)


@pytest.fixture
def monorepo(tmp_path: Path) -> Path:
    """A real on-disk monorepo: one internal package per manifest kind."""
    def write(rel: str, text: str) -> None:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    write("package.json", json.dumps({"name": "@myorg/root", "workspaces": ["packages/*"]}))
    write("Cargo.toml", '[workspace]\nmembers = ["crates/*"]\n')
    write("go.work", "go 1.22\n\nuse (\n\t./services/api\n)\n")
    write("pyproject.toml", '[tool.uv.workspace]\nmembers = ["pytools"]\n')
    write("packages/ui/package.json", json.dumps({"name": "@myorg/ui"}))
    write("packages/ui-icons/package.json", json.dumps({"name": "@myorg/ui-icons"}))
    write("packages/app/package.json", json.dumps({"name": "@myorg/app"}))
    write("packages/app/src/index.ts", APP_TS)
    write("services/api/go.mod", "module github.com/myorg/api\n\ngo 1.22\n")
    write("crates/core/Cargo.toml", '[package]\nname = "my-core"\nversion = "0.1.0"\n')
    write("pytools/pyproject.toml", '[project]\nname = "my-tool"\nversion = "0.1.0"\n')
    write("node_modules/lodash/package.json", json.dumps({"name": "lodash"}))
    return tmp_path


def _chunk(text: str, path: str, language: str = "typescript", url: str = "") -> ChunkContract:
    return ChunkContract(
        id="c1", document_id="d1", workspace=WS, repository=REPO, path=path,
        language=language, index=0, start_line=1, end_line=text.count("\n") + 1,
        checksum=hashlib.sha256(text.encode()).hexdigest(), text=text,
        metadata={"url": url} if url else {},
    )


# ── capability: the manifest scan ────────────────────────────────────────────

def test_build_package_map_reads_every_manifest_kind(monorepo):
    pkgmap = build_package_map(monorepo)
    assert pkgmap["@myorg/ui"] == "packages/ui"
    assert pkgmap["@myorg/ui-icons"] == "packages/ui-icons"
    assert pkgmap["@myorg/root"] == ""              # root manifest → repo root
    assert pkgmap["github.com/myorg/api"] == "services/api"
    assert pkgmap["my-core"] == "crates/core"
    assert pkgmap["my_core"] == "crates/core"       # Rust `use` normalizes - → _
    assert pkgmap["my_tool"] == "pytools"


def test_vendored_dependencies_are_not_treated_as_internal(monorepo):
    """node_modules/vendor trees declare thousands of names that are NOT ours."""
    assert "lodash" not in build_package_map(monorepo)


def test_nested_git_checkout_is_not_this_repos_source(monorepo):
    """Found by the S-G2 probe: clones of express/axios/supabase-js under a
    benchmark fixture dir each declare their upstream name."""
    # inside a declared workspace glob, so only the nested-checkout rule can catch it
    clone = monorepo / "packages" / "express"
    (clone / ".git").mkdir(parents=True)
    (clone / "package.json").write_text(json.dumps({"name": "express"}), encoding="utf-8")
    assert "express" not in build_package_map(monorepo)


def test_undeclared_sibling_package_is_not_assumed_internal(tmp_path):
    """No `workspaces` in the root manifest => npm resolves a bare specifier to
    node_modules, not to the sibling directory. So must we."""
    (tmp_path / "package.json").write_text(json.dumps({"name": "root"}), encoding="utf-8")
    (tmp_path / "libs" / "thing").mkdir(parents=True)
    (tmp_path / "libs" / "thing" / "package.json").write_text(
        json.dumps({"name": "@myorg/thing"}), encoding="utf-8")
    pkgmap = build_package_map(tmp_path)
    assert pkgmap == {"root": ""}


# ── capability: resolution through the map ───────────────────────────────────

def test_declared_bare_specifier_resolves_internally(monorepo):
    pkgmap = build_package_map(monorepo)
    strategy, resolved, confidence = resolve_import(
        "@myorg/ui", "packages/app/src/index.ts", package_map=pkgmap)
    assert strategy == "package-manifest"
    assert resolved == "packages/ui"
    assert confidence == STRATEGY_CONFIDENCE["package-manifest"]


def test_subpath_resolves_under_the_declared_package(monorepo):
    pkgmap = build_package_map(monorepo)
    assert resolve_import(
        "@myorg/ui-icons/solid", "packages/app/src/index.ts", package_map=pkgmap
    )[1] == "packages/ui-icons/solid"


def test_longest_declared_prefix_wins(monorepo):
    """`@myorg/ui-icons` must not be swallowed by the `@myorg/ui` prefix."""
    pkgmap = build_package_map(monorepo)
    assert resolve_import("@myorg/ui-icons", "packages/app/src/index.ts",
                          package_map=pkgmap)[1] == "packages/ui-icons"


def test_rust_and_go_separators_resolve(monorepo):
    pkgmap = build_package_map(monorepo)
    assert resolve_import("my_core::db::Pool", "crates/app/src/main.rs",
                          package_map=pkgmap)[1] == "crates/core/db/Pool"
    assert resolve_import("github.com/myorg/api/handlers", "services/web/main.go",
                          package_map=pkgmap)[1] == "services/api/handlers"


def test_confidence_sits_between_relative_and_external():
    assert (
        STRATEGY_CONFIDENCE["relative-path"]
        > STRATEGY_CONFIDENCE["package-manifest"]
        > STRATEGY_CONFIDENCE["external"]
    )


# ── regression: S-G1 behaviour is untouched ──────────────────────────────────

def test_undeclared_bare_specifier_stays_external(monorepo):
    pkgmap = build_package_map(monorepo)
    strategy, resolved, _ = resolve_import(
        "lodash", "packages/app/src/index.ts", package_map=pkgmap)
    assert (strategy, resolved) == ("external", None)


def test_relative_import_is_unaffected_by_the_map(monorepo):
    pkgmap = build_package_map(monorepo)
    assert resolve_import("./local_thing", "packages/app/src/index.ts",
                          package_map=pkgmap) == resolve_import(
        "./local_thing", "packages/app/src/index.ts")


def test_no_map_means_s_g1_behaviour_exactly():
    assert resolve_import("@myorg/ui", "packages/app/src/index.ts")[0] == "external"


# ── the Gate: previously-external claim resolves internally, permalink works ──

def _ts_claims(chunk, package_map):
    pytest.importorskip("tree_sitter_language_pack")
    from praxis.compiler.providers.tree_sitter import TreeSitterCompiler

    ts = TreeSitterCompiler(package_map=package_map)
    if chunk.language not in ts.supported_languages:
        pytest.skip(f"{chunk.language} grammar not bundled")
    return ts.compile_chunk(chunk, WS)[1]


def test_gate_previously_external_claim_now_resolves_internally(monorepo):
    rel = "packages/app/src/index.ts"
    chunk = _chunk(APP_TS, rel, url=f"{rel}#L1-L5")
    before = {c.object: c for c in _ts_claims(chunk, None) if c.predicate == "imports"}
    after = {c.object: c for c in _ts_claims(chunk, build_package_map(monorepo))
             if c.predicate == "imports"}

    assert before["@myorg/ui"].metadata["resolution_strategy"] == "external"
    claim = after["@myorg/ui"]
    assert claim.metadata["resolution_strategy"] == "package-manifest"
    assert claim.metadata["resolved_path"] == "packages/ui"
    assert claim.confidence == STRATEGY_CONFIDENCE["package-manifest"]
    # ADR-0001 unchanged: the object is still verbatim source text.
    assert claim.object in APP_TS
    # and the resolved module is a real directory in the repo.
    assert (monorepo / claim.metadata["resolved_path"]).is_dir()


def test_gate_resolved_claim_carries_a_working_evidence_permalink(monorepo):
    rel = "packages/app/src/index.ts"
    chunk = _chunk(APP_TS, rel, url=f"{rel}#L1-L5")
    claim = next(
        c for c in _ts_claims(chunk, build_package_map(monorepo))
        if c.predicate == "imports" and c.object == "@myorg/ui"
    )
    url = claim.metadata["evidence_url"]
    assert url == f"{rel}#L1-L5"
    # "working": the permalink names a real file, and the lines it points at
    # really do contain the claim.
    doc, _, anchor = url.partition("#")
    target = monorepo / doc
    assert target.is_file()
    start, end = (int(n.lstrip("L")) for n in anchor.split("-"))
    cited = "\n".join(target.read_text(encoding="utf-8").splitlines()[start - 1:end])
    assert claim.object in cited


def test_gate_undeclared_import_in_the_same_file_stays_external(monorepo):
    """The bucket shrinks; it does not get emptied by guessing."""
    chunk = _chunk(APP_TS, "packages/app/src/index.ts")
    claims = {c.object: c for c in _ts_claims(chunk, build_package_map(monorepo))}
    assert claims["lodash"].metadata["resolution_strategy"] == "external"
    assert claims["./local_thing"].metadata["resolution_strategy"] == "relative-path"
