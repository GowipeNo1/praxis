"""SourceCompiler — compiles source code chunks into Class/Function entities.

Python chunks are parsed with the stdlib `ast` (zero deps) to emit real structure:
`imports`, `inherits`, `calls`, and `contains` (defines) claims. If a chunk is a
partial slice that won't parse, or the language isn't Python, it falls back to the
original single-line declaration regex. Other languages get richer extraction from
the optional TreeSitterCompiler when `praxis-core[code]` is installed.

ponytail: `ast` needs a syntactically complete unit — a mid-block chunk raises and
degrades to the regex. Call edges are name-based (no scope resolution), hence 0.9.
"""
from __future__ import annotations

import ast
import re
from typing import FrozenSet, List, Optional, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.compiler.extractors.evidence import (
    build_evidence, make_evidence_id, make_entity_id, make_claim_id, make_relationship_id,
)

# Extract name from a class or def declaration line (fallback path)
_NAME_RE = re.compile(r"(?:class|def|fn|func|function|struct)\s+(\w+)")


def _name_of(node: ast.AST) -> Optional[str]:
    """Best-effort callable/base name: `foo` from Name, `bar` from `x.bar`."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


_DEFAULT_LANGS = frozenset({
    "python", "typescript", "tsx", "javascript", "jsx",
    "go", "rust", "java", "kotlin", "cpp", "c", "csharp", "sql",
})


class SourceCompiler:
    compiler_name: str = "source"

    def __init__(self, languages: Optional[FrozenSet[str]] = None) -> None:
        # Narrowable so the optional TreeSitterCompiler can own non-Python
        # languages without a registry collision; Python always stays here (ast).
        self.supported_languages: FrozenSet[str] = (
            languages if languages is not None else _DEFAULT_LANGS
        )

    def supports(self, language: str) -> bool:
        return language in self.supported_languages

    def compile_chunk(
        self,
        chunk: ChunkContract,
        workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        ev_id = make_evidence_id(build_evidence(chunk))

        if chunk.language == "python":
            ast_result = self._compile_python(chunk, workspace, ev_id)
            if ast_result is not None:
                return ast_result

        return self._compile_declaration(chunk, workspace, ev_id)

    # ── Python AST path (Tier 1) ──────────────────────────────────────────────

    def _compile_python(
        self, chunk: ChunkContract, workspace: str, ev_id: str,
    ) -> Optional[Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]]:
        try:
            tree = ast.parse(chunk.text or "")
        except (SyntaxError, ValueError):
            return None  # partial/unparseable chunk → caller falls back to regex

        repo, path, cid = chunk.repository, chunk.path, chunk.id
        entities: List[EntityContract] = []
        claims: List[ClaimContract] = []
        rels: List[RelationshipContract] = []

        def symbol(name: str, kind: str) -> str:
            ent_id = make_entity_id(workspace, repo, path, name)
            entities.append(EntityContract(
                id=ent_id, name=name, kind=kind, repository=repo, document=path,
                chunk=cid, evidence_id=ev_id, metadata={},
            ))
            claims.append(ClaimContract(
                id=make_claim_id(path, "contains", name), subject=path,
                predicate="contains", object=name, confidence=1.0, evidence=ev_id, metadata={},
            ))
            return ent_id

        def claim(subject: str, predicate: str, obj: str, conf: float) -> None:
            claims.append(ClaimContract(
                id=make_claim_id(subject, predicate, obj), subject=subject,
                predicate=predicate, object=obj, confidence=conf, evidence=ev_id, metadata={},
            ))

        outer = self

        class Visitor(ast.NodeVisitor):
            def __init__(self) -> None:
                self.func_stack: List[str] = []

            def visit_Import(self, node: ast.Import) -> None:
                for alias in node.names:
                    claim(path, "imports", alias.name, 1.0)
                self.generic_visit(node)

            def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
                if node.module:
                    claim(path, "imports", node.module, 1.0)
                self.generic_visit(node)

            def visit_ClassDef(self, node: ast.ClassDef) -> None:
                cls_id = symbol(node.name, "Class")
                for base in node.bases:
                    bn = _name_of(base)
                    if bn:
                        claim(node.name, "inherits", bn, 1.0)
                        rels.append(RelationshipContract(
                            id=make_relationship_id(cls_id, bn, "inherits"),
                            source=cls_id, target=bn, type="inherits",
                            evidence_id=ev_id, metadata={},
                        ))
                self.generic_visit(node)

            def _func(self, node: ast.AST) -> None:
                symbol(node.name, "Function")  # type: ignore[attr-defined]
                self.func_stack.append(node.name)  # type: ignore[attr-defined]
                self.generic_visit(node)
                self.func_stack.pop()

            visit_FunctionDef = _func       # type: ignore[assignment]
            visit_AsyncFunctionDef = _func  # type: ignore[assignment]

            def visit_Call(self, node: ast.Call) -> None:
                if self.func_stack:
                    callee = _name_of(node.func)
                    if callee:
                        claim(self.func_stack[-1], "calls", callee, 0.9)
                self.generic_visit(node)

        Visitor().visit(tree)
        return entities, claims, rels

    # ── Declaration-regex path (fallback + non-Python) ────────────────────────

    def _compile_declaration(
        self, chunk: ChunkContract, workspace: str, ev_id: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        entities: List[EntityContract] = []
        claims: List[ClaimContract] = []
        relationships: List[RelationshipContract] = []

        decl = chunk.metadata.get("declaration")
        if decl:
            match = _NAME_RE.search(decl)
            name = match.group(1) if match else decl.strip()

            is_class = "class" in decl or "struct" in decl
            kind = "Class" if is_class else "Function"

            ent_id = make_entity_id(workspace, chunk.repository, chunk.path, name)
            entities.append(EntityContract(
                id=ent_id, name=name, kind=kind, repository=chunk.repository,
                document=chunk.path, chunk=chunk.id, evidence_id=ev_id,
                metadata={"declaration": decl},
            ))
            claims.append(ClaimContract(
                id=make_claim_id(chunk.path, "contains", name), subject=chunk.path,
                predicate="contains", object=name, confidence=1.0, evidence=ev_id, metadata={},
            ))
            relationships.append(RelationshipContract(
                id=make_relationship_id(chunk.repository, ent_id, "defines"),
                source=chunk.repository, target=ent_id, type="contains",
                evidence_id=ev_id, metadata={},
            ))
        else:
            block_name = f"CodeBlock_{chunk.index}"
            ent_id = make_entity_id(workspace, chunk.repository, chunk.path, block_name)
            entities.append(EntityContract(
                id=ent_id, name=block_name, kind="Function", repository=chunk.repository,
                document=chunk.path, chunk=chunk.id, evidence_id=ev_id, metadata={},
            ))

        return entities, claims, relationships
