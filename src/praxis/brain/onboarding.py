"""S6 onboarding wedge — a compiled handover brief as a projection over claims.

`praxis onboard <area>` and the `get_context(task)` MCP tool both project the
compiled brain onto a task/area: the rules, decisions, files, people, and
discussion threads relevant to it, every line carrying its evidence permalink.
No new object types, no LLM — a read-only projection over the claims/entities that
already exist (reuses the same term-overlap ranking as `session.context`).

The brief is what a new engineer would ask a teammate for on day one, answered from
the certified brain instead of a whole-repo scan.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional

from praxis.brain.artifact import LoadedBrain

_RULE_PREDICATES = frozenset({"requires", "prohibits", "has_convention"})


def _citation(url: str) -> Optional[Dict]:
    """Split an evidence permalink '<path>#L10-L20' into a Citation-shaped dict
    (file_path / line_range / markdown_link — the ContextPackage field names)."""
    if not url:
        return None
    path, _, frag = url.partition("#")
    name = path.rsplit("/", 1)[-1] if "/" in path else path
    return {"file_path": name or path, "line_range": frag,
            "markdown_link": f"[{name or 'source'}]({url})", "url": url}


def project_area(brain: LoadedBrain, area: str, limit: int = 50) -> Dict:
    """Rank claims by term overlap with `area`, then bucket into a handover brief."""
    terms = [t for t in re.findall(r"\w+", area.lower()) if len(t) > 2]
    scored = []
    for c in brain.claims:
        text = f"{c.subject} {c.predicate} {c.object} {c.metadata.get('human_readable', '')}".lower()
        score = sum(text.count(t) for t in terms) * c.confidence if terms else c.confidence
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda pair: -pair[0])
    top = [c for _, c in scored[:limit]]

    rules: List[Dict] = []
    decisions: List[Dict] = []
    people: Dict[str, int] = {}
    threads: Dict[str, str] = {}
    subjects = set()
    for c in top:
        m = c.metadata
        item = {
            "id": c.id,  # names the sealed leaf, so the caller can attach its proof (S-X2)
            "statement": m.get("human_readable", c.object),
            "object": c.object,
            "predicate": c.predicate,
            "confidence": c.confidence,
            "citation": _citation(m.get("evidence_url", "")),
        }
        (rules if c.predicate in _RULE_PREDICATES else decisions).append(item)
        author = m.get("author", "")
        if author:
            people[author] = people.get(author, 0) + 1
        title = m.get("thread_title", "") or c.subject
        if title and title not in threads:
            threads[title] = m.get("evidence_url", "")
        subjects.add(c.subject)

    # Files = the documents behind the entities these claims belong to.
    files: Dict[str, str] = {}
    for e in brain.entities:
        doc = getattr(e, "document", "")
        if doc and e.name in subjects:
            files.setdefault(doc, getattr(e, "repository", ""))

    return {
        "area": area,
        "n_claims": len(top),
        "rules": rules,
        "decisions": decisions,
        "files": sorted(files),
        "people": sorted(people, key=lambda k: -people[k]),
        "threads": [{"title": t, "url": u} for t, u in threads.items()],
    }


def render_brief(projection: Dict, area: str) -> str:
    """Render the projection as a plain-markdown handover brief. Every rule/decision
    line ends with its evidence link, so nothing is uncited."""
    def _line(item: Dict) -> str:
        cite = item["citation"]
        link = f" — {cite['markdown_link']}" if cite else ""
        return f"- {item['statement']}{link}"

    out: List[str] = [f"# Onboarding brief: {area}", ""]
    if not projection["n_claims"]:
        out.append("_No compiled claims match this area yet._")
        return "\n".join(out)

    if projection["rules"]:
        out += ["## Conventions & rules", *[_line(r) for r in projection["rules"]], ""]
    if projection["decisions"]:
        out += ["## Decisions", *[_line(d) for d in projection["decisions"]], ""]
    if projection["files"]:
        out += ["## Files", *[f"- `{f}`" for f in projection["files"]], ""]
    if projection["people"]:
        out += ["## People", "- " + ", ".join(projection["people"]), ""]
    if projection["threads"]:
        out += ["## Discussion threads",
                *[f"- {t['title']}" + (f" — {t['url']}" if t["url"] else "") for t in projection["threads"]],
                ""]
    return "\n".join(out).rstrip() + "\n"


def get_context(brain: LoadedBrain, task: str, limit: int = 10) -> Dict:
    """The `get_context(task)` MCP tool: task-relevant claims + citations + skills,
    ContextPackage-shaped (field names reused; not the pydantic class)."""
    proj = project_area(brain, task, limit)
    claims = (proj["rules"] + proj["decisions"])[:limit]
    citations = [c["citation"] for c in claims if c["citation"]]
    skills_dir = brain.brain_dir / "skills"
    skills = sorted(p.name for p in skills_dir.glob("*.md")) if skills_dir.exists() else []
    confidence = round(sum(c["confidence"] for c in claims) / len(claims), 3) if claims else 0.0
    workspace_id = (getattr(brain.manifest, "workspace_id", "")
                    or getattr(getattr(brain.manifest, "workspace", None), "id", "") or "")
    return {
        "workspace_id": workspace_id,
        "query": task,
        "claims": claims,
        "citations": citations,
        "skills": skills,
        "confidence": confidence,
    }
