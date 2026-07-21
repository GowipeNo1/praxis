"""primitives.py — Core Ontology Layer defining Company Brain canonical primitives.
"""
from __future__ import annotations
import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class Entity(BaseModel):
    """Core domain entity (e.g. class, function, module, team, service)."""
    id: str
    name: str
    kind: str
    repository: str
    document: str
    chunk: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Relationship(BaseModel):
    """Typed directed edge between two entities or objects."""
    id: str
    source: str
    target: str
    type: str  # "DEPENDS_ON", "USED_BY", "OWNED_BY", "GOVERNED_BY"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Evidence(BaseModel):
    """Factual evidence chunk supporting a claim or observation."""
    id: str
    source_uri: str
    content_hash: str
    snippet: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class Claim(BaseModel):
    """Fact or assertion extracted from evidence."""
    id: str
    subject: str
    predicate: str
    object: str
    confidence: float = 1.0
    evidence_id: str = ""


class Knowledge(BaseModel):
    """Structured knowledge representation."""
    id: str
    topic: str
    content: str
    claims: List[str] = Field(default_factory=list)


class Policy(BaseModel):
    """Organizational governance rule or compliance constraint."""
    id: str
    name: str
    applies_to: List[str] = Field(default_factory=list)
    rules: List[str] = Field(default_factory=list)
    owner: str = "Unassigned"


class Process(BaseModel):
    """Organizational operational workflow."""
    id: str
    name: str
    trigger: str
    steps: List[str] = Field(default_factory=list)


class Skill(BaseModel):
    """Structured procedural blueprint consumable by AI or humans."""
    id: str
    name: str
    trigger: str
    steps: List[str] = Field(default_factory=list)
    evidence_refs: List[str] = Field(default_factory=list)


class Memory(BaseModel):
    """Historical postmortem, decision record, or incident resolution."""
    id: str
    type: str
    title: str
    summary: str
    decision: str = ""
    outcome: str = ""


class Observation(BaseModel):
    """Telemetry log or operational telemetry finding."""
    id: str
    event_name: str
    details: Dict[str, Any] = Field(default_factory=dict)


class Decision(BaseModel):
    """Architectural or governance decision."""
    id: str
    title: str
    rationale: str
    chosen_option: str
