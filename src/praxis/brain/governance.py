"""governance.py — governance.* tools for the CLI artifact brain MCP server.

Reads directly from the compiled brain artifact (ADR markdown files in the
brain_dir, and claims from the loaded brain). No SQLite, no network.
All tools are read-only projections over the stable artifact primitives.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from praxis.brain.artifact import LoadedBrain


# ---------------------------------------------------------------------------
# ADR helpers
# ---------------------------------------------------------------------------

_ADR_STATUS_RE = re.compile(r"(?:^|\n)##?\s*Status\s*\n+(.+?)(?:\n#|\Z)", re.IGNORECASE | re.DOTALL)
_ADR_NUMBER_RE = re.compile(r"ADR[-_](\d+)", re.IGNORECASE)


def _load_adrs(brain: LoadedBrain) -> List[Dict]:
    """Scan the brain_dir for ADR markdown files and parse their status."""
    adrs = []
    adr_dirs = [
        brain.brain_dir,
        brain.brain_dir / "adrs",
        brain.brain_dir / "adr",
    ]
    for base in adr_dirs:
        if not base.exists():
            continue
        for path in sorted(base.glob("*.md")):
            text = path.read_text(encoding="utf-8", errors="replace")
            num_match = _ADR_NUMBER_RE.search(path.stem)
            number = int(num_match.group(1)) if num_match else None
            status_match = _ADR_STATUS_RE.search(text)
            status = status_match.group(1).strip().split("\n")[0] if status_match else "Unknown"
            title_line = text.splitlines()[0].lstrip("# ").strip() if text else path.stem
            adrs.append(
                {
                    "id": path.stem.upper(),
                    "number": number,
                    "title": title_line,
                    "status": status,
                    "path": str(path.relative_to(brain.brain_dir)),
                }
            )
    return adrs


def _adr_violations(brain: LoadedBrain, adrs: List[Dict]) -> List[Dict]:
    """Return claims whose source references an ADR that is Rejected or Superseded."""
    active_ids = {a["id"] for a in adrs if "accepted" in a["status"].lower()}
    violations = []
    for c in brain.claims:
        source = c.metadata.get("source", "")
        adr_refs = _ADR_NUMBER_RE.findall(source)
        for ref in adr_refs:
            candidate = f"ADR-{int(ref):03d}"
            if candidate not in active_ids:
                violations.append(
                    {
                        "claim_id": getattr(c, "id", "?"),
                        "statement": c.metadata.get("human_readable", f"{c.subject} {c.predicate} {c.object}"),
                        "adr_ref": candidate,
                        "reason": "ADR not in accepted set",
                    }
                )
    return violations


# ---------------------------------------------------------------------------
# Tool handlers — called by BrainMCPServer.call_tool
# ---------------------------------------------------------------------------


def _certified_skill_count(brain: LoadedBrain) -> int:
    """Count certified skill files in the brain artifact (skills/*.md)."""
    skills_dir = brain.brain_dir / "skills"
    if not skills_dir.exists():
        return 0
    return len(list(skills_dir.glob("*.md")))


def governance_status(brain: LoadedBrain, _args: Dict) -> Dict:
    """Return a composite governance health score for the workspace."""
    adrs = _load_adrs(brain)
    accepted = [a for a in adrs if "accepted" in a["status"].lower()]
    violations = _adr_violations(brain, adrs)
    total_claims = len(brain.claims)
    high_confidence = sum(1 for c in brain.claims if c.confidence >= 0.8)
    total_skills = _certified_skill_count(brain)

    # Nothing to govern → don't report an A. A 100/A on an empty brain is a
    # false-green: it means "no violations found", but with zero ADRs, zero
    # claims and zero certified skills there is nothing that CAN be violated.
    # Distinguish "nothing to check" from "healthy". (mirrors praxis-cli S-R6)
    if not adrs and total_claims == 0 and total_skills == 0:
        return {
            "score": None,
            "grade": "N/A",
            "governable": False,
            "status": "no governance artifacts to assess",
            "total_adrs": 0,
            "accepted_adrs": 0,
            "active_violations": 0,
            "total_claims": 0,
            "high_confidence_claims": 0,
            "total_skills": 0,
        }

    score = 100
    if adrs:
        score -= min(30, len(violations) * 5)
    if total_claims > 0:
        score -= max(0, int((1 - high_confidence / total_claims) * 20))

    grade = "A" if score >= 90 else "B" if score >= 75 else "C" if score >= 60 else "D"
    return {
        "score": max(0, score),
        "grade": grade,
        "governable": True,
        "total_adrs": len(adrs),
        "accepted_adrs": len(accepted),
        "active_violations": len(violations),
        "total_claims": total_claims,
        "high_confidence_claims": high_confidence,
        "total_skills": total_skills,
    }


def governance_adrs(brain: LoadedBrain, _args: Dict) -> Dict:
    """List all ADRs found in the compiled brain artifact."""
    adrs = _load_adrs(brain)
    if not adrs:
        return {"adrs": [], "note": "No ADR markdown files found in brain artifact."}
    return {"adrs": adrs, "total": len(adrs)}


def governance_drift(brain: LoadedBrain, args: Dict) -> Dict:
    """Report claims that may be drifting from accepted ADR guidance."""
    adrs = _load_adrs(brain)
    violations = _adr_violations(brain, adrs)
    return {
        "drift_items": violations,
        "total": len(violations),
        "note": "Drift = claims citing non-accepted ADRs. Port code-AST checks in Sprint 55+.",
    }


def skill_drift(brain: LoadedBrain, _args: Dict) -> Dict:
    """Flag certified skills gone stale: a claim contradicts a skill step's rule.

    Projection over the brain's certified skills (skills/*.md) + claims. Drift v0
    (S5) catches polarity flips only — see distiller.skill_distiller.detect_drift."""
    from praxis.distiller.skill_distiller import detect_drift, parse_skill_steps

    skills_dir = brain.brain_dir / "skills"
    skills = {}
    if skills_dir.exists():
        for path in sorted(skills_dir.glob("*.md")):
            skills[path.stem] = parse_skill_steps(path.read_text(encoding="utf-8", errors="replace"))
    stale = detect_drift(skills, brain.claims)
    return {
        "stale_skills": stale,
        "total": len(stale),
        "note": "Drift v0: a claim contradicts a certified rule with opposite polarity.",
    }


def governance_reviews(brain: LoadedBrain, _args: Dict) -> Dict:
    """List claims with low confidence that warrant human review."""
    threshold = 0.6
    pending = [
        {
            "statement": c.metadata.get("human_readable", f"{c.subject} {c.predicate} {c.object}"),
            "confidence": c.confidence,
            "source": c.metadata.get("source", ""),
        }
        for c in brain.claims
        if c.confidence < threshold
    ]
    return {
        "pending_review": pending,
        "total": len(pending),
        "confidence_threshold": threshold,
    }
