"""CompilationSession contract for Praxis.
Represents a canonical compile execution and its metrics/twin.
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass, field
from typing import List, Optional, Any
from praxis.contracts.compiled_twin import CompiledTwin


@dataclass
class CompilationSession:
    workspace_id: str
    repository_id: str
    started_at: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    evidence: List[Any] = field(default_factory=list)
    claims: List[Any] = field(default_factory=list)
    knowledge: List[Any] = field(default_factory=list)
    metrics: Any = None
    diagnostics: List[str] = field(default_factory=list)
    compiled_twin: Optional[CompiledTwin] = None
    manifest: Any = None  # BrainManifestContract written by build()
