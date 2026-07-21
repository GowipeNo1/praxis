"""
Compiler Pipeline Orchestrator — compiles raw Chunk IR into Knowledge IR.
Eliminates duplicate entities, claims, and relationships deterministically.
"""
from __future__ import annotations

from typing import Dict, List, Set, Tuple, Protocol, FrozenSet, runtime_checkable

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.errors import CompilerError, CompilerNotFoundError


@runtime_checkable
class CompilerProvider(Protocol):
    compiler_name: str
    supported_languages: FrozenSet[str]

    def supports(self, language: str) -> bool:
        """Return True if this compiler supports the given language."""
        ...

    def compile_chunk(
        self,
        chunk: ChunkContract,
        workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        """Extract entities, claims, and relationships from a single chunk."""
        ...


class KnowledgeCompiler:
    def __init__(self, registry: "ChunkCompilerRegistry") -> None:
        self._registry = registry


    def compile(
        self,
        chunks: List[ChunkContract],
        workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        """
        Compile a list of Chunks into de-duplicated lists of Entities, Claims, and Relationships.
        Deterministic ordering is preserved.
        """
        entities: List[EntityContract] = []
        claims: List[ClaimContract] = []
        relationships: List[RelationshipContract] = []

        seen_entities: Set[str] = set()
        seen_claims: Set[str] = set()
        seen_relationships: Set[str] = set()

        for chunk in chunks:
            try:
                compiler = self._registry.resolve(chunk.language)
                chunk_ents, chunk_claims, chunk_rels = compiler.compile_chunk(chunk, workspace)

                # Language-agnostic: every chunk's path becomes queryable graph nodes
                # (repo → dir → … → file). Deduped below, so per-chunk repetition is free.
                from praxis.compiler.extractors.path_hierarchy import path_hierarchy
                p_ents, p_claims, p_rels = path_hierarchy(chunk, workspace)
                chunk_ents = chunk_ents + p_ents
                chunk_claims = chunk_claims + p_claims
                chunk_rels = chunk_rels + p_rels

                for ent in chunk_ents:
                    if ent.id not in seen_entities:
                        seen_entities.add(ent.id)
                        entities.append(ent)

                for claim in chunk_claims:
                    if claim.id not in seen_claims:
                        seen_claims.add(claim.id)
                        claims.append(claim)

                for rel in chunk_rels:
                    if rel.id not in seen_relationships:
                        seen_relationships.add(rel.id)
                        relationships.append(rel)

            except (CompilerNotFoundError, CompilerError, OSError):
                continue  # Skip uncompilable chunks silently

        # Return sorted by ID for complete determinism
        return (
            sorted(entities, key=lambda x: x.id),
            sorted(claims, key=lambda x: x.id),
            sorted(relationships, key=lambda x: x.id),
        )
