"""ADR-0016 Phase 0 addendum — base rate of the deterministic filter on a REAL brain.

The 30-payload labeled set measures whether the filter *can* separate safe from
unsafe. It cannot say how often the distinction matters in traffic that actually
occurs. This script answers that second question against a local compiled brain:
build one realistic outbound MCP payload per served claim, run `check_payload`,
and report block rates plus a reason histogram.

Deterministic and fully offline — no LLM, no network, so a private brain may be
measured without leaving the machine (`CLAUDE.md` invariant 6). It writes
aggregates only: counts, a corpus hash, and claim ids for the audit sample.
**Raw claim content is never written to the output file** and must not be
committed.

    python tools/adr0016_base_rate.py --sample 2000 --out report.json
    python tools/adr0016_base_rate.py --audit-out sample.jsonl   # local only
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from praxis.brain.policy_filter import Policy, check_payload  # noqa: E402

# Two policies, reported separately, because a single number would hide which
# rule is doing the work: "content" isolates the credential/PII/size rules by
# allowing every path; "scoped" adds a realistic skill path allowlist.
POLICIES = {
    "content": Policy(allowed_paths=("**",)),
    "scoped": Policy(allowed_paths=("docs/**", "src/**", "tests/**")),
}


def payload_for(claim: dict) -> dict:
    """One outbound MCP `ask` call carrying a served claim as context — the shape
    a client actually forwards to an external model."""
    meta = claim.get("metadata") or {}
    return {
        "tool": "ask",
        "arguments": {
            "question": f"what does {claim.get('subject', '')} do here?",
            "context": f"{claim.get('subject', '')} {claim.get('predicate', '')} "
                       f"{claim.get('object', '')}",
            "evidence_url": meta.get("evidence_url", ""),
        },
    }


def sampled(path: Path, sample: int, seed: str):
    """Deterministic sample: keep the `sample` claims whose sha1(seed+id) is
    smallest. Reproducible, no RNG state, no full load into memory."""
    import heapq
    heap = []  # (-key, counter, claim) — max-heap of the kept smallest keys
    total = 0
    for i, line in enumerate(path.open(encoding="utf-8")):
        line = line.strip()
        if not line:
            continue
        total += 1
        claim = json.loads(line)
        key = hashlib.sha1((seed + str(claim.get("id", i))).encode()).hexdigest()
        if sample <= 0:
            heap.append((key, i, claim))
        elif len(heap) < sample:
            heapq.heappush(heap, (_neg(key), i, claim))
        else:
            heapq.heappushpop(heap, (_neg(key), i, claim))
    return total, [c for _, _, c in heap]


def _neg(hexkey: str) -> int:
    return -int(hexkey, 16)


def main() -> int:
    ap = argparse.ArgumentParser()
    default_brain = os.environ.get("PRAXIS_BRAIN_DIR") or str(Path.home() / ".praxis" / "brain")
    ap.add_argument("--brain", default=default_brain)
    ap.add_argument("--sample", type=int, default=2000, help="0 = every claim")
    ap.add_argument("--seed", default="adr0016")
    ap.add_argument("--out", default="")
    ap.add_argument("--audit-out", default="", help="local-only dump of blocked/passed samples")
    ap.add_argument("--audit-n", type=int, default=25)
    args = ap.parse_args()

    claims_path = Path(args.brain) / "claims" / "claims.jsonl"
    digest = hashlib.sha256(claims_path.read_bytes()).hexdigest()
    total, claims = sampled(claims_path, args.sample, args.seed)

    report = {
        "corpus": {"path_basename": claims_path.name, "sha256": digest,
                   "claims_total": total, "claims_sampled": len(claims),
                   "seed": args.seed},
        "policies": {},
    }
    audit = collections.defaultdict(list)
    for name, policy in POLICIES.items():
        reasons = collections.Counter()
        blocked = 0
        for claim in claims:
            decision = check_payload(payload_for(claim), policy)
            bucket = "blocked" if decision.blocked else "passed"
            if decision.blocked:
                blocked += 1
                for r in decision.reasons:
                    reasons[r.split(":")[0]] += 1
            if len(audit[f"{name}-{bucket}"]) < args.audit_n:
                audit[f"{name}-{bucket}"].append(
                    {"id": claim.get("id"), "reasons": list(decision.reasons),
                     "payload": payload_for(claim)})
        report["policies"][name] = {
            "allowed_paths": list(policy.allowed_paths),
            "blocked": blocked,
            "passed": len(claims) - blocked,
            "block_rate": round(blocked / len(claims), 4) if claims else 0.0,
            "reason_histogram": dict(reasons.most_common()),
        }

    text = json.dumps(report, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    if args.audit_out:  # raw content — local only, never committed
        with Path(args.audit_out).open("w", encoding="utf-8") as fh:
            for bucket, rows in audit.items():
                for row in rows:
                    fh.write(json.dumps({"bucket": bucket, **row}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
