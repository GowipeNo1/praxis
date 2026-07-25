"""TreeSitterCompiler — optional multi-language structure extraction (Tier 2).

Uses tree-sitter grammars to pull `imports` and class/function `contains` claims
from non-Python source (TS/JS/Go/Rust/Java/C/C++/C#). Kept OUT of the base install
so the thin CLI gains no heavy binary deps — importing this module raises
ImportError unless `pip install praxis[code]` provided tree-sitter-language-pack, and
build_default_registry then simply skips it (Python still gets full `ast` extraction).

ponytail: one generic node-type walk instead of per-grammar query files — coarser
than a hand-tuned query but covers every grammar uniformly; hence confidence 0.9.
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

    def __init__(self) -> None:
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
        entities: List[EntityContract] = []
        claims: List[ClaimContract] = []

        tree = parser.parse((chunk.text or "").encode("utf-8"))

        def name_of(node) -> Optional[str]:
            named = node.child_by_field_name("name")
            if named is not None:
                return named.text.decode("utf-8", "replace")
            for child in node.children:
                if child.type in _NAME_CHILD_TYPES:
                    return child.text.decode("utf-8", "replace")
            return None

        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            if node.type in _DEF_TYPES:
                name = name_of(node)
                if name:
                    entities.append(EntityContract(
                        id=make_entity_id(workspace, repo, path, name), name=name,
                        kind="Class" if "class" in node.type or "struct" in node.type or "interface" in node.type else "Function",
                        repository=repo, document=path, chunk=cid, evidence_id=ev_id, metadata={},
                    ))
                    claims.append(ClaimContract(
                        id=make_claim_id(path, "contains", name), subject=path,
                        predicate="contains", object=name, confidence=0.9, evidence=ev_id, metadata={},
                    ))
            elif node.type in _IMPORT_TYPES:
                mod = node.text.decode("utf-8", "replace").strip()
                if mod:
                    claims.append(ClaimContract(
                        id=make_claim_id(path, "imports", mod), subject=path,
                        predicate="imports", object=mod[:200], confidence=0.9, evidence=ev_id, metadata={},
                    ))
            stack.extend(node.children)

        return entities, claims, []
