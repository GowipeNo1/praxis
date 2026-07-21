"""reasoning_result.py — Shared ReasoningResult primitive model.
Standardizes outputs across all deterministic reasoning engines and modules.
"""
from __future__ import annotations
from typing import List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class ReasoningResult(BaseModel):
    """Immutable result from a single reasoning execution module."""
    model_config = ConfigDict(frozen=True)

    module_name: str
    confidence: float = 1.0
    affected_entities: List[str] = Field(default_factory=list)
    evidence: List[str] = Field(default_factory=list)
    trace: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
