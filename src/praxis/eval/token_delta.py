"""B2 token-delta harness — measure bytes served via the brain vs a raw-file baseline.

The product claim is "the compiled brain replaces whole-repo scanning." This is the
honest, deterministic proxy for it: for a real question, measure the bytes an agent
would consume answering it via the brain (the `ask` MCP result + any `skills` it
reads) versus reading the raw files it would otherwise have to scan. Writes a JSON
report; the IDE-measured token number is partner-gated and reported separately —
this bytes-served proxy is labeled as exactly that, never dressed up as a token count.

No assertion that brain < baseline — the harness MEASURES, it doesn't presuppose the
result. Reuses the existing skill_reads.jsonl format so a brain read logged here is
compatible with the CLI's serve-path counter.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from praxis.brain.artifact import load_artifact
from praxis.brain.mcp_server import BrainMCPServer


def _bytes(obj) -> int:
    return len(json.dumps(obj, ensure_ascii=False).encode("utf-8"))


def measure(brain_dir: Path, question: str, baseline_files: Sequence[Path],
            *, report_path: Optional[Path] = None, at: str = "") -> Dict:
    """Measure bytes-served for `question` via the brain vs reading `baseline_files`.

    brain side  = the `ask` result + the body of every skill that result names.
    baseline    = the on-disk size of the files an agent would otherwise scan.
    `at` is an injected timestamp (scripts can't call the clock deterministically);
    it is excluded from the comparison so two runs are byte-identical."""
    server = BrainMCPServer(load_artifact(Path(brain_dir), verify=True))
    ask = server.call_tool("ask", {"question": question})
    brain_bytes = _bytes(ask)

    # follow every skill the answer's evidence references (they'd be read too)
    skills_read: List[str] = []
    available = set(server.call_tool("skills", {}).get("files", []))
    for name in available:
        if name.rsplit(".", 1)[0].lower() in json.dumps(ask).lower():
            body = server.call_tool("skills", {"name": name})
            brain_bytes += _bytes(body)
            skills_read.append(name)

    baseline_bytes = sum(p.stat().st_size for p in map(Path, baseline_files) if p.exists())
    ratio = round(baseline_bytes / brain_bytes, 2) if brain_bytes else None

    report = {
        "question": question,
        "brain_bytes": brain_bytes,
        "baseline_bytes": baseline_bytes,
        "baseline_files": [str(p) for p in baseline_files],
        "ratio_baseline_over_brain": ratio,
        "skills_read": skills_read,
        "measure": "bytes-served proxy (NOT an IDE-measured token count)",
        "at": at,
    }
    if report_path:
        report_path = Path(report_path)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":  # pragma: no cover — manual harness run
    import argparse

    ap = argparse.ArgumentParser(description="Measure brain vs raw-file bytes served.")
    ap.add_argument("brain_dir")
    ap.add_argument("question")
    ap.add_argument("baseline_files", nargs="*", help="Files an agent would otherwise scan.")
    ap.add_argument("--report", default="token_delta_report.json")
    args = ap.parse_args()
    out = measure(Path(args.brain_dir), args.question, [Path(p) for p in args.baseline_files],
                  report_path=Path(args.report))
    print(json.dumps(out, indent=2))
