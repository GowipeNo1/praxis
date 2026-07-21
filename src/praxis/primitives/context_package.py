"""context_package.py — ContextPackage and Citation primitive models.
Defines the unified, immutable prompt context package consumed by AI models and clients.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict
from praxis.primitives.ontology import Entity, Relationship, Evidence, Claim, Policy, Process, Skill, Memory
from praxis.primitives.reasoning_result import ReasoningResult
from praxis.primitives.provenance import ProvenanceGraph


class Citation(BaseModel):
    """File and line-range citation reference."""
    model_config = ConfigDict(frozen=True)

    file_path: str
    line_range: str
    markdown_link: str


class ContextPackage(BaseModel):
    """Unified, immutable context package carrying query, snapshots, primitives, reasoning, citations, and provenance."""
    model_config = ConfigDict(frozen=True)

    workspace_id: str
    active_snapshot_id: str
    query: str
    prompt_context: str = ""
    entities: List[Entity] = Field(default_factory=list)
    relationships: List[Relationship] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)
    claims: List[Claim] = Field(default_factory=list)
    policies: List[Policy] = Field(default_factory=list)
    processes: List[Process] = Field(default_factory=list)
    skills: List[Skill] = Field(default_factory=list)
    memories: List[Memory] = Field(default_factory=list)
    citations: List[Citation] = Field(default_factory=list)
    reasoning: List[ReasoningResult] = Field(default_factory=list)
    provenance: Optional[ProvenanceGraph] = None
    confidence: float = 0.90
    metadata: Dict[str, Any] = Field(default_factory=dict)
