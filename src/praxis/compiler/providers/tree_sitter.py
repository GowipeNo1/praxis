"""TreeSitterCompiler — optional multi-language structure extraction (Tier 2).

Uses tree-sitter grammars to pull `imports` and class/function `contains` claims
from non-Python source (TS/JS/Go/Rust/Java/C/C++/C#). Kept OUT of the base install
so the thin CLI gains no heavy binary deps — importing this module raises
ImportError unless `pip install "praxis-core[code]"` provided tree-sitter-language-pack, and
build_default_registry then simply skips it (Python still gets full `ast` extraction).

ponytail: one generic node-type walk instead of per-grammar query files — coarser
than a hand-tuned query but covers every grammar uniformly. Confidence is no longer
a constant: every claim is banded by the strategy that produced it (S-G1, see
`extractors/resolution.py`).
"""
from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Tuple

from tree_sitter_language_pack import get_parser  # ImportError => provider unavailable

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.compiler.extractors.evidence import (
    build_evidence, make_evidence_id, make_entity_id, make_claim_id,
)
from praxis.compiler.extractors.resolution import (
    STRATEGY_CONFIDENCE, import_specifier, resolve_import,
)

# our language tag → tree-sitter grammar name
_LANG_MAP: Dict[str, str] = {
    "typescript": "typescript", "tsx": "tsx", "javascript": "javascript",
    "jsx": "javascript", "go": "go", "rust": "rust", "java": "java",
    "cpp": "cpp", "c": "c", "csharp": "c_sharp",
}

_DEF_TYPES = frozenset({
    "function_declaration", "function_definition", "method_definition",
    "method_declaration", "function_item", "class_declaration", "class_definition",
    "class_specifier", "struct_item", "struct_specifier", "interface_declaration",
    "type_alias_declaration", "impl_item",
})
_IMPORT_TYPES = frozenset({
    "import_statement", "import_declaration", "import_spec", "use_declaration",
    "import_from_statement", "preproc_include",
})
_NAME_CHILD_TYPES = frozenset({
    "identifier", "type_identifier", "property_identifier", "field_identifier",
})


class TreeSitterCompiler:
    compiler_name: str = "tree-sitter"

    def __init__(self, package_map: Optional[Dict[str, str]] = None) -> None:
        # S-G2: `{declared specifier: in-repo dir}` from the repo's own manifests,
        # consulted before a bare import falls to `external`. None => S-G1 behaviour.
        self._package_map = package_map
        # Probe which grammars are actually installed; claim only those.
        self._parsers: Dict[str, object] = {}
        for tag, grammar in _LANG_MAP.items():
            try:
                self._parsers[tag] = get_parser(grammar)
            except Exception:
                pass  # grammar not bundled → leave to SourceCompiler regex
        self.supported_languages: FrozenSet[str] = frozenset(self._parsers)

    def supports(self, language: str) -> bool:
        return language in self.supported_languages

    def compile_chunk(
        self, chunk: ChunkContract, workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        parser = self._parsers.get(chunk.language)
        if parser is None:
            return [], [], []
        ev_id = make_evidence_id(build_evidence(chunk))
        repo, path, cid = chunk.repository, chunk.path, chunk.id
        # ADR-0001's permalink, same convention every other provider uses:
        # the connector puts it in chunk.metadata["url"], never invented here.
        url = (chunk.metadata or {}).get("url", "")
        entities: List[EntityContract] = []
        claims: List[ClaimContract] = []

        tree = parser.parse((chunk.text or "").encode("utf-8"))

        def name_of(node) -> Tuple[Optional[str], str]:
            """Return `(name, strategy)` — the grammar's `name` field is trusted
            more than the first-identifier-child guess."""
            named = node.child_by_field_name("name")
            if named is not None:
                return named.text.decode("utf-8", "replace"), "field-name"
            for child in node.children:
                if child.type in _NAME_CHILD_TYPES:
                    return child.text.decode("utf-8", "replace"), "child-scan"
            return None, "child-scan"

        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            if node.type in _DEF_TYPES:
                name, strategy = name_of(node)
                if name:
                    entities.append(EntityContract(
                        id=make_entity_id(workspace, repo, path, name), name=name,
                        kind="Class" if "class" in node.type or "struct" in node.type or "interface" in node.type else "Function",
                        repository=repo, document=path, chunk=cid, evidence_id=ev_id, metadata={},
                    ))
                    claims.append(ClaimContract(
                        id=make_claim_id(path, "contains", name), subject=path,
                        predicate="contains", object=name,
                        confidence=STRATEGY_CONFIDENCE[strategy], evidence=ev_id,
                        metadata=(
                            {"resolution_strategy": strategy, "evidence_url": url}
                            if url else {"resolution_strategy": strategy}
                        ),
                    ))
            elif node.type in _IMPORT_TYPES:
                statement = node.text.decode("utf-8", "replace").strip()
                if statement:
                    spec = import_specifier(statement)
                    if spec is None or spec not in (chunk.text or ""):
                        # nothing recoverable — keep the statement itself, which is
                        # verbatim by construction, and say so in the strategy.
                        obj, strategy, resolved = (
                            statement[:200], "raw-text", None,
                        )
                    else:
                        # a quoted #include is relative to the including file even
                        # though it carries no `./` prefix.
                        relative = (
                            True if node.type == "preproc_include" and '"' in statement
                            else None
                        )
                        obj = spec
                        strategy, resolved, _ = resolve_import(
                            spec, path, relative=relative, package_map=self._package_map)
                    meta = {"resolution_strategy": strategy}
                    if resolved:
                        meta["resolved_path"] = resolved
                    if url:
                        meta["evidence_url"] = url
                    claims.append(ClaimContract(
                        id=make_claim_id(path, "imports", obj), subject=path,
                        predicate="imports", object=obj,
                        confidence=STRATEGY_CONFIDENCE[strategy], evidence=ev_id,
                        metadata=meta,
                    ))
            stack.extend(node.children)

        return entities, claims, []
