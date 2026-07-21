"""provenance.py — Provenance & Lineage primitive models.
Traces lineage from Evidence ➔ Claim ➔ Knowledge ➔ Inference ➔ Reasoning.
"""
from __future__ import annotations
from typing import List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class LineageNode(BaseModel):
    """A single node representing a point of origin or conclusion in the lineage path."""
    model_config = ConfigDict(frozen=True)

    node_id: str
    node_type: str  # "EVIDENCE", "CLAIM", "KNOWLEDGE", "INFERENCE", "REASONING"
    description: str
    source_uri: str = ""


class ProvenanceGraph(BaseModel):
    """Directed Acyclic Graph mapping relationships between evidence and resulting reasoning."""
    model_config = ConfigDict(frozen=True)

    workspace_id: str
    nodes: Dict[str, LineageNode] = Field(default_factory=dict)
    edges: Dict[str, List[str]] = Field(default_factory=dict)  # Adjacency list: parent_id -> list of child_ids

    def get_lineage_path(self, target_id: str) -> List[LineageNode]:
        """Find the chain of parents leading to a given target ID."""
        path = []
        visited = set()
        
        def dfs(node_id: str):
            if node_id in visited:
                return False
            visited.add(node_id)
            if node_id in self.nodes:
                path.append(self.nodes[node_id])
                
            # Search for parents (nodes that point to node_id)
            for parent_id, children in self.edges.items():
                if node_id in children:
                    dfs(parent_id)
                    break
            return True

        dfs(target_id)
        return path
