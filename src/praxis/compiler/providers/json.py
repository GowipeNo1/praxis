"""JsonCompiler — compiles JSON keys/objects into Config/Data entities."""
from __future__ import annotations

from typing import FrozenSet, List, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.compiler.extractors.evidence import (
    build_evidence, make_evidence_id, make_entity_id, make_claim_id, make_relationship_id,
)


class JsonCompiler:
    compiler_name: str = "json"
    supported_languages: FrozenSet[str] = frozenset({"json"})

    def supports(self, language: str) -> bool:
        return language in self.supported_languages

    def compile_chunk(
        self,
        chunk: ChunkContract,
        workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        ev = build_evidence(chunk)
        ev_id = make_evidence_id(ev)

        entities = []
        claims = []
        relationships = []

        key = chunk.metadata.get("key")
        idx = chunk.metadata.get("index")

        if key is not None:
            name = f"Key_{key}"
            ent_id = make_entity_id(workspace, chunk.repository, chunk.path, name)
            entities.append(EntityContract(
                id=ent_id,
                name=name,
                kind="Config",
                repository=chunk.repository,
                document=chunk.path,
                chunk=chunk.id,
                evidence_id=ev_id,
                metadata={"json_key": key},
            ))
            # Claim: file defines key
            claims.append(ClaimContract(
                id=make_claim_id(chunk.path, "defines", name),
                subject=chunk.path,
                predicate="defines",
                object=name,
                confidence=1.0,
                evidence=ev_id,
                metadata={},
            ))
        elif idx is not None:
            name = f"Item_{idx}"
            ent_id = make_entity_id(workspace, chunk.repository, chunk.path, name)
            entities.append(EntityContract(
                id=ent_id,
                name=name,
                kind="Config",
                repository=chunk.repository,
                document=chunk.path,
                chunk=chunk.id,
                evidence_id=ev_id,
                metadata={"list_index": idx},
            ))
        else:
            # Fallback primitive
            name = "JSON_Root"
            ent_id = make_entity_id(workspace, chunk.repository, chunk.path, name)
            entities.append(EntityContract(
                id=ent_id,
                name=name,
                kind="Config",
                repository=chunk.repository,
                document=chunk.path,
                chunk=chunk.id,
                evidence_id=ev_id,
                metadata={},
            ))

        return entities, claims, relationships
