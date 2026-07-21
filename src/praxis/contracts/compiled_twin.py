"""CompiledTwin & TwinMetrics contracts for Praxis.
Represents a storage-agnostic compiled organizational model.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import List, Dict, Any
from praxis.contracts.evidence_contract import EvidenceContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.entity_contract import EntityContract


@dataclass
class TwinMetrics:
    quality: float = 0.90
    confidence: float = 0.85
    coverage: float = 0.80

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CompiledTwin:
    evidence: List[EvidenceContract] = field(default_factory=list)
    claims: List[ClaimContract] = field(default_factory=list)
    knowledge: List[EntityContract] = field(default_factory=list)
    metrics: TwinMetrics = field(default_factory=TwinMetrics)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evidence": [e.to_dict() for e in self.evidence],
            "claims": [c.to_dict() for c in self.claims],
            "knowledge": [k.to_dict() for k in self.knowledge],
            "metrics": self.metrics.to_dict(),
        }
