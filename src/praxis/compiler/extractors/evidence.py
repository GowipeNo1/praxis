"""Helper functions for deterministic ID and Evidence construction."""
from __future__ import annotations

import hashlib
import uuid
from typing import Dict

from praxis.contracts.evidence_contract import EvidenceContract
from praxis.contracts.chunk_contract import ChunkContract


def make_evidence_id(ev: EvidenceContract) -> str:
    """Return a deterministic checksum of the evidence fields to act as its ID."""
    key = f"{ev.repository}/{ev.document}/{ev.chunk}/{ev.start_line}/{ev.end_line}/{ev.checksum}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def make_entity_id(workspace: str, repository: str, document: str, name: str) -> str:
    """Return a deterministic UUID5 for a knowledge entity."""
    key = f"{workspace}/{repository}/{document}/{name}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def make_relationship_id(source: str, target: str, rel_type: str) -> str:
    """Return a deterministic UUID5 for a relationship."""
    key = f"{source}/{target}/{rel_type}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def make_claim_id(subject: str, predicate: str, obj: str) -> str:
    """Return a deterministic UUID5 for a claim."""
    key = f"{subject}/{predicate}/{obj}"
    return str(uuid.uuid5(uuid.NAMESPACE_URL, key))


def build_evidence(chunk: ChunkContract) -> EvidenceContract:
    return EvidenceContract(
        repository=chunk.repository,
        document=chunk.path,
        chunk=chunk.id,
        start_line=chunk.start_line,
        end_line=chunk.end_line,
        checksum=chunk.checksum,
    )
