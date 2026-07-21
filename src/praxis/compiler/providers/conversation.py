"""ConversationCompiler — extract decision/convention claims from discussion.

D3 of the ruff spike. Consumes language="conversation" chunks (one authored turn
each, produced by connectors/github_threads.py) and emits claims about how work
is done: "we always cut the release from main after CI is green".

STUB (deterministic, no LLM): claims are **verbatim spans** lifted from the turn
text and matched against decision markers. This is not a placeholder shortcut —
it is the grounding contract the LLM version must also honor: a claim's `object`
is always a substring of its evidence chunk, so the citation provably supports
the claim (see tests/test_conversation_faithfulness.py). The permalink rides in
claim.metadata["evidence_url"] so the eventual skill can cite a clickable source.

Swap `_extract_spans` for an LLM call later; keep the faithfulness gate.
"""
from __future__ import annotations

import re
from typing import FrozenSet, List, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.entity_contract import EntityContract
from praxis.contracts.claim_contract import ClaimContract
from praxis.contracts.relationship_contract import RelationshipContract
from praxis.compiler.extractors.evidence import (
    build_evidence, make_evidence_id, make_entity_id, make_claim_id,
)

MIN_LEN = 20
MAX_LEN = 300
MAX_CLAIMS_PER_CHUNK = 5  # ponytail: cap noise; dedup across chunks is free upstream

# Decision markers — a turn span only becomes a claim if it asserts how work is done.
_MARKER = re.compile(
    r"\b(always|never|must(?:\s+not)?|should(?:n['’]?t)?|require[sd]?|"
    r"need(?:s)?\s+to|has\s+to|have\s+to|before\s+(?:we\s+)?(?:merg\w+|releas\w+|land\w+)|"
    r"the\s+rule\s+is|convention|policy|we\s+(?:usually|typically|generally)|"
    r"decided|agreed|don['’]?t|do\s+not|avoid)\b",
    re.IGNORECASE,
)
_SENT_SPLIT = re.compile(r"(?<=[.!])\s+")


def _predicate(span: str) -> str:
    s = span.lower()
    if re.search(r"\b(never|must\s+not|don['’]?t|do\s+not|shouldn['’]?t|avoid)\b", s):
        return "prohibits"
    if re.search(r"\b(must|require[sd]?|need(?:s)?\s+to|has\s+to|have\s+to|before)\b", s):
        return "requires"
    if re.search(r"\b(always|convention|policy|the\s+rule\s+is|we\s+(?:usually|typically|generally))\b", s):
        return "has_convention"
    return "decides"


def _extract_spans(text: str) -> List[str]:
    """Verbatim decision spans, in order, deduped. Deterministic — no LLM."""
    spans: List[str] = []
    seen = set()
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((">", "```", "#", "|")):
            continue  # quotes, code fences, headings, tables — not decisions
        if line.startswith("    "):
            continue  # indented code block
        for sent in _SENT_SPLIT.split(stripped):
            sent = sent.strip()
            if not (MIN_LEN <= len(sent) <= MAX_LEN):
                continue
            if "?" in sent:
                continue  # questions aren't decisions
            if not _MARKER.search(sent):
                continue
            key = re.sub(r"\s+", " ", sent.lower())
            if key in seen:
                continue
            seen.add(key)
            spans.append(sent)
            if len(spans) >= MAX_CLAIMS_PER_CHUNK:
                return spans
    return spans


class ConversationCompiler:
    compiler_name: str = "conversation"
    supported_languages: FrozenSet[str] = frozenset({"conversation"})

    def supports(self, language: str) -> bool:
        return language in self.supported_languages

    def compile_chunk(
        self,
        chunk: ChunkContract,
        workspace: str,
    ) -> Tuple[List[EntityContract], List[ClaimContract], List[RelationshipContract]]:
        spans = _extract_spans(chunk.text)
        if not spans:
            return [], [], []

        ev = build_evidence(chunk)
        ev_id = make_evidence_id(ev)

        meta = chunk.metadata
        subject = (meta.get("thread_title") or chunk.repository).strip()
        url = meta.get("url", "")
        author = meta.get("author", "")

        # One Process entity per thread — the decision topic these claims belong to.
        proc_id = make_entity_id(workspace, chunk.repository, chunk.path, subject)
        entities = [EntityContract(
            id=proc_id,
            name=subject,
            kind="Process",
            repository=chunk.repository,
            document=chunk.path,
            chunk=chunk.id,
            evidence_id=ev_id,
            metadata={"source": "conversation", "url": meta.get("url", "")},
        )]

        claims: List[ClaimContract] = []
        for span in spans:
            predicate = _predicate(span)
            claims.append(ClaimContract(
                id=make_claim_id(subject, predicate, span),
                subject=subject,
                predicate=predicate,
                object=span,
                confidence=0.5,  # stub heuristic; LLM version will score per-claim
                evidence=ev_id,
                metadata={
                    "human_readable": span,
                    "evidence_url": url,
                    "author": author,
                    "thread_number": meta.get("thread_number"),
                    "thread_title": meta.get("thread_title", ""),
                    "source_kind": meta.get("kind", "comment"),
                    "extractor": "conversation-stub",
                },
            ))

        return entities, claims, []
