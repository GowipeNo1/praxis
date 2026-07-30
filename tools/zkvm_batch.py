"""Export the ADR-0015 probe batch: real (claim, chunk) pairs + adversarial mutations.

Bounded by design (`CLAUDE.md` gate rule 3): a capped sample of the cached ruff
corpus already used for the ADR-0001/0002 evals, with what was taken and what was
dropped recorded in the file itself. Every accept/reject label is the Python
kernel's own decision — `claim.object in chunk.text` (ADR-0001) — so the Rust
reimplementation is compared against behaviour, not against a hand-written key.

    .venv/Scripts/python.exe tools/zkvm_batch.py
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from praxis.compiler.providers.conversation import ConversationCompiler
from praxis.connectors.github_threads import ingest

ROOT = Path(__file__).parent.parent
CACHE = ROOT / "data" / "cache" / "ruff"
OUT = ROOT / "evals" / "zkvm_substring_batch.json"

GENUINE_CAP = 100
MUTATED_PER_KIND = 3
WS, REPO = "ws", "astral-sh/ruff"


def collect() -> tuple[list[tuple[str, str, str]], int, int]:
    """(claim, chunk, evidence_url) triples in corpus order, plus scan counts."""
    _, chunks = ingest(CACHE, WS, REPO)
    compiler = ConversationCompiler()
    pairs: list[tuple[str, str, str]] = []
    for chunk in chunks:
        _, claims, _ = compiler.compile_chunk(chunk, WS)
        for c in claims:
            pairs.append((c.object, chunk.text, c.metadata.get("evidence_url", "")))
    return pairs, len(chunks), len(pairs)


def mutations(taken: list[tuple[str, str, str]]) -> list[dict]:
    """Adversarial pairs — near-misses that must be rejected, plus unicode edges."""
    out: list[dict] = []

    def add(kind: str, claim: str, chunk: str) -> None:
        out.append({"kind": kind, "claim": claim, "chunk": chunk})

    for claim, chunk, _ in taken[:MUTATED_PER_KIND]:
        flipped = claim[: len(claim) // 2] + ("X" if claim[len(claim) // 2] != "X" else "Y") \
            + claim[len(claim) // 2 + 1:]
        add("one_char_altered", flipped, chunk)
        add("truncated_chunk", claim, chunk[: chunk.find(claim) + max(1, len(claim) // 2)])
        add("whitespace_collapsed", " ".join(claim.split()), chunk)
        add("case_folded", claim.lower(), chunk)
        add("unicode_nfd", unicodedata.normalize("NFD", claim), chunk)

    for i in range(MUTATED_PER_KIND):
        claim = taken[i][0]
        other = next(c for _, c, _ in taken if claim not in c)
        add("foreign_chunk", claim, other)

    # unicode is not synthesised: take real non-ascii chunks from the corpus
    nonascii = [(cl, ch) for cl, ch, _ in taken if not ch.isascii()][:MUTATED_PER_KIND]
    for claim, chunk in nonascii:
        add("genuine_non_ascii_chunk", claim, chunk)
    return out


def main() -> None:
    pairs, chunks_scanned, available = collect()
    taken = pairs[:GENUINE_CAP]
    cases: list[dict] = []
    for claim, chunk, url in taken:
        cases.append({"kind": "genuine", "claim": claim, "chunk": chunk, "evidence_url": url})
    cases.extend(mutations(taken))
    for i, c in enumerate(cases):
        c["id"] = i
        c["expected"] = c["claim"] in c["chunk"]

    doc = {
        "adr": "ADR-0015",
        "note": "labels are the Python kernel's own `claim.object in chunk.text` decision",
        "sampling": {
            "source": "data/cache/ruff",
            "chunks_scanned": chunks_scanned,
            "claims_available": available,
            "genuine_taken": len(taken),
            "dropped": available - len(taken),
            "cap": GENUINE_CAP,
            "mutations": len(cases) - len(taken),
            "non_ascii_chunks_found": sum(1 for _, ch, _ in taken if not ch.isascii()),
        },
        "cases": cases,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    s = doc["sampling"]
    print(f"{OUT.name}: {len(cases)} cases "
          f"({s['genuine_taken']} genuine of {s['claims_available']} available, "
          f"{s['dropped']} dropped, {s['mutations']} mutated) "
          f"from {s['chunks_scanned']} chunks")


if __name__ == "__main__":
    main()
