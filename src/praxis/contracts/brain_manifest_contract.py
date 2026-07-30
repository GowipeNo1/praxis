"""BrainManifestContract — the header of a compiled Company Brain artifact.

Carries the checksum block that makes a brain verifiable: `brainHash` covers
every file in the artifact except the manifest itself, so a tampered or
corrupted pull can be detected before it's ever served to an agent.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional

BRAIN_SCHEMA_VERSION = "1"
BRAIN_FORMAT_VERSION = "2.0.0-alpha"  # Sprint 49-B artifact format


@dataclass
class RepositorySource:
    id: str
    source_commit: str

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "sourceCommit": self.source_commit}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RepositorySource":
        return cls(id=data["id"], source_commit=data.get("sourceCommit", ""))


@dataclass
class BrainManifestContract:
    brain_version: str
    compiler_version: str
    schema_version: str
    workspace_id: str
    workspace_name: str
    repositories: List[RepositorySource]
    brain_hash: str
    knowledge_nodes: int
    claims: int
    generated_at: str
    enriched_hash: Optional[str] = None  # sha256 of the enriched (deterministic) claim content
    # Reproducible-compilation attestation (ADR-0020): input digests + toolchain +
    # config + output hash, so a party with source access can re-run and compare.
    # Lives here because manifest.json is outside `brainHash` by construction.
    attestation: Optional[Dict[str, Any]] = None
    # Merkle root over the same file set `brainHash` covers (S-X1) — sealed
    # alongside it, not replacing it, so one served skill can be verified from
    # a log-size proof without the artifact. None on pre-S-X1 artifacts.
    merkle_root: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "brainVersion": self.brain_version,
            "compilerVersion": self.compiler_version,
            "schemaVersion": self.schema_version,
            "workspace": {
                "id": self.workspace_id,
                "name": self.workspace_name,
                "repositories": [r.to_dict() for r in self.repositories],
            },
            "brainHash": self.brain_hash,
            "merkleRoot": self.merkle_root,
            "enrichedHash": self.enriched_hash,
            "knowledgeNodes": self.knowledge_nodes,
            "claims": self.claims,
            "generatedAt": self.generated_at,
            "attestation": self.attestation,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BrainManifestContract":
        ws = data.get("workspace", {})
        return cls(
            brain_version=data.get("brainVersion", ""),
            compiler_version=data.get("compilerVersion", ""),
            schema_version=data.get("schemaVersion", ""),
            workspace_id=ws.get("id", ""),
            workspace_name=ws.get("name", ""),
            repositories=[RepositorySource.from_dict(r) for r in ws.get("repositories", [])],
            brain_hash=data.get("brainHash", ""),
            merkle_root=data.get("merkleRoot"),
            enriched_hash=data.get("enrichedHash"),
            knowledge_nodes=data.get("knowledgeNodes", 0),
            claims=data.get("claims", 0),
            generated_at=data.get("generatedAt", ""),
            attestation=data.get("attestation"),
        )
