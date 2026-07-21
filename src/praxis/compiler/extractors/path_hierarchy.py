"""Path-hierarchy entities — makes directories and files first-class graph nodes.

Gap fix: the compiler previously keyed entities only by symbol name, so a graph
lookup by path/dir (e.g. "surfaces/cli") matched nothing. For every chunk we also
emit the full ancestor chain of its path as Directory/File entities plus `contains`
claims (repo → dir → … → file), so any path prefix is queryable. Deterministic and
deduped by the compiler, so repeating it per chunk is free.
"""
from __future__ import annotations

from typing import List, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.compiler.extractors.evidence import (
    build_evidence, make_evidence_id, make_entity_id, make_claim_id, make_relationship_id,
)


def path_hierarchy(
    chunk: ChunkContract, workspace: str,
) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
    """Emit repo → dir → … → file entities + `contains` claims for chunk.path."""
    path = (chunk.path or "").replace("\\", "/").strip("/")
    if not path:
        return [], [], []

    ev_id = make_evidence_id(build_evidence(chunk))
    repo = chunk.repository
    segments = path.split("/")

    entities: List[EntityContract] = []
    claims: List[ClaimContract] = []
    rels: List[RelationshipContract] = []

    # Progressive prefixes: "surfaces", "surfaces/cli", "surfaces/cli/app.py"
    prefixes = ["/".join(segments[: i + 1]) for i in range(len(segments))]
    parent = repo
    for i, node_path in enumerate(prefixes):
        is_file = i == len(prefixes) - 1
        ent_id = make_entity_id(workspace, repo, node_path, node_path)
        entities.append(EntityContract(
            id=ent_id, name=node_path, kind="File" if is_file else "Directory",
            repository=repo, document=node_path, chunk=chunk.id,
            evidence_id=ev_id, metadata={"path": node_path},
        ))
        claims.append(ClaimContract(
            id=make_claim_id(parent, "contains", node_path),
            subject=parent, predicate="contains", object=node_path,
            confidence=1.0, evidence=ev_id, metadata={"kind": "path"},
        ))
        rels.append(RelationshipContract(
            id=make_relationship_id(parent, ent_id, "contains"),
            source=parent, target=ent_id, type="contains",
            evidence_id=ev_id, metadata={},
        ))
        parent = node_path

    return entities, claims, rels
