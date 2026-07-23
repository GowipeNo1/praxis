"""Skill distiller (D4) — surviving claims → one certified SKILL.md per topic.

Per ADR-0002 the distiller COMPOSES and CITES; it never authors normative content.
Each drafted step is a verbatim claim `object` with its permalink, so a certified
skill inherits ADR-0001 faithfulness by construction. No LLM here — the S1 judge
is the upstream precision filter (conversation.py, PRAXIS_LLM_JUDGE=1); drafting is
deterministic and key-independent.

Pipeline: cluster_claims -> draft_skill -> critique_skill -> render_skill.
  cluster    group claims by normalized topic; drop thin clusters; merge
             near-duplicate spans (stdlib difflib — never python-Levenshtein).
  draft      steps = surviving claim objects, grouped by predicate.
  critique   list faithfulness violations (a step with no permalink is [uncited]).
  render     SKILL.md text; uncited steps rendered `[uncited]`, which blocks approve.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Dict, List

from praxis.contracts.claim_contract import ClaimContract

MIN_CLUSTER_CLAIMS = 2   # a single-claim topic isn't a skill
NEAR_DUP_RATIO = 0.85    # difflib ratio at/above which two spans are the same rule
MAX_STEPS = 12           # ponytail: keep a skill readable; strongest claims first
UNCITED = "[uncited]"

# predicate -> (section heading, order). requires/prohibits/convention/decision.
_SECTIONS = {
    "requires": ("Requirements", 0),
    "prohibits": ("Prohibitions", 1),
    "has_convention": ("Conventions", 2),
    "decides": ("Decisions", 3),
}


@dataclass
class SkillStep:
    predicate: str
    object: str          # verbatim claim object — never authored
    evidence_url: str    # permalink; "" => uncited


@dataclass
class Cluster:
    topic: str                        # human-readable (original subject)
    claims: List[ClaimContract]
    verbs: frozenset = field(default_factory=frozenset)  # process-verb signature


@dataclass
class SkillDraft:
    name: str            # kebab-case slug (frontmatter name)
    topic: str
    description: str
    steps: List[SkillStep]


def _normalize_topic(subject: str) -> str:
    """Fold bracket tags ('[ty]', '[red-knot]'), punctuation, and case so
    rephrasings of one thread title cluster together."""
    s = re.sub(r"\[[^\]]*\]", " ", subject)      # drop leading tags
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())    # punctuation -> space
    return re.sub(r"\s+", " ", s).strip()


_PROCESS_VERB = re.compile(
    r"\b(merg\w*|rebas\w*|releas\w*|land\w*|ship\w*|tag\w*|deploy\w*|revert\w*|"
    r"review\w*|approv\w*|test\w*|lint\w*|format\w*|commit\w*|push\w*|build\w*|"
    r"document\w*|version\w*|branch\w*|changelog|snapshot|ci)\b",
    re.IGNORECASE,
)


def _verbs(text: str) -> frozenset:
    return frozenset(m.group(0).lower() for m in _PROCESS_VERB.finditer(text))


def _slug(topic: str) -> str:
    norm = _normalize_topic(topic)
    slug = re.sub(r"\s+", "-", norm)[:60].strip("-")
    return slug or "skill"


def cluster_claims(claims: List[ClaimContract]) -> List[Cluster]:
    """Group claims by normalized topic; drop clusters below MIN_CLUSTER_CLAIMS.

    Deterministic: clusters are ordered by (descending claim count, topic) and the
    claims within each keep their first-seen order regardless of input order."""
    groups: Dict[str, List[ClaimContract]] = {}
    labels: Dict[str, str] = {}       # norm-key -> first-seen human topic
    order: Dict[str, int] = {}        # stable first-seen index per claim id
    for i, c in enumerate(claims):
        key = _normalize_topic(c.subject)
        if not key:
            continue
        groups.setdefault(key, []).append(c)
        labels.setdefault(key, c.subject)
        order.setdefault(c.id, i)

    clusters = []
    for key, members in groups.items():
        if len(members) < MIN_CLUSTER_CLAIMS:
            continue
        members = sorted(members, key=lambda c: order[c.id])
        verbs = frozenset().union(*(_verbs(c.object) for c in members)) if members else frozenset()
        clusters.append(Cluster(topic=labels[key], claims=members, verbs=verbs))
    # strongest (most claims) first; topic breaks ties for stable ordering
    clusters.sort(key=lambda cl: (-len(cl.claims), _normalize_topic(cl.topic)))
    return clusters


def _dedup_near(claims: List[ClaimContract]) -> List[ClaimContract]:
    """Drop near-duplicate spans (difflib ratio >= NEAR_DUP_RATIO). First wins."""
    kept: List[ClaimContract] = []
    for c in claims:
        norm = re.sub(r"\s+", " ", c.object.lower()).strip()
        if any(SequenceMatcher(None, norm, re.sub(r"\s+", " ", k.object.lower()).strip()).ratio()
               >= NEAR_DUP_RATIO for k in kept):
            continue
        kept.append(c)
    return kept


def draft_skill(cluster: Cluster) -> SkillDraft:
    """One SkillDraft from a cluster: near-dup-merged claim objects as cited steps,
    ordered by predicate section then original order, capped at MAX_STEPS."""
    survivors = _dedup_near(cluster.claims)
    survivors.sort(key=lambda c: _SECTIONS.get(c.predicate, ("", 9))[1])
    survivors = survivors[:MAX_STEPS]

    steps = [
        SkillStep(
            predicate=c.predicate,
            object=c.object,
            evidence_url=(c.metadata or {}).get("evidence_url", "") or "",
        )
        for c in survivors
    ]

    verbs = ", ".join(sorted(v.rstrip("s") for v in cluster.verbs)[:5])
    scope = f" (covering {verbs})" if verbs else ""
    description = (
        f"Team conventions for {cluster.topic}{scope}, compiled from discussion "
        f"with evidence links. Use when working on {cluster.topic}."
    )
    return SkillDraft(
        name=_slug(cluster.topic),
        topic=cluster.topic,
        description=description,
        steps=steps,
    )


def critique_skill(draft: SkillDraft) -> List[str]:
    """Faithfulness violations. Empty list => certifiable. A step with no permalink
    is the sole violation type here — object verbatimness is guaranteed upstream
    (the object IS the claim's evidence-checked span), and re-asserted in tests."""
    return [f"uncited step: {s.object[:60]!r}" for s in draft.steps if not s.evidence_url]


def render_skill(draft: SkillDraft) -> str:
    """Render SKILL.md (agentskills.io frontmatter + cited steps). Uncited steps
    render `[uncited]` instead of a link — visible, and blocks approve."""
    lines = [
        "---",
        f"name: {draft.name}",
        f"description: {draft.description}",
        "---",
        "",
        f"# {draft.topic}",
        "",
        "Team conventions certified from discussion. Each step cites its source "
        "verbatim — nothing here was authored, only quoted and linked.",
    ]
    for pred, (heading, _) in sorted(_SECTIONS.items(), key=lambda kv: kv[1][1]):
        section = [s for s in draft.steps if s.predicate == pred]
        if not section:
            continue
        lines += ["", f"## {heading}", ""]
        for s in section:
            cite = f"[evidence]({s.evidence_url})" if s.evidence_url else UNCITED
            lines.append(f"- {s.object}")
            lines.append(f"  — {cite}")
    return "\n".join(lines) + "\n"


def is_certifiable(markdown: str) -> bool:
    """A rendered skill may be certified only if no step is uncited (ADR-0002)."""
    return UNCITED not in markdown


# ---------------------------------------------------------------------------
# Drift v0 (S5) — a certified skill goes stale when a claim contradicts it.
# Deterministic projection over claims, no LLM, no new object types.
# v0 catches polarity flips only ("X must be Y" vs "X must NOT be Y"); a value
# swap ("use tabs" vs "use spaces") needs semantics and is a known ceiling.
# ---------------------------------------------------------------------------

_NEGATION = re.compile(r"\b(not|never|no longer|cannot|can't|won't|don't|doesn't|shouldn't|mustn't|n't)\b",
                       re.IGNORECASE)
_STEP_RE = re.compile(r"^- (.+)$")
_CITE_RE = re.compile(r"^\s+— \[[^\]]*\]\((\S+)\)\s*$")


def _strip_negation(text: str) -> str:
    """Fold negation words out so two objects that differ only in polarity match."""
    stripped = _NEGATION.sub(" ", text.lower())
    return re.sub(r"[^a-z0-9]+", " ", stripped).strip()


def _has_negation(text: str) -> bool:
    return bool(_NEGATION.search(text))


def parse_skill_steps(markdown: str) -> List[SkillStep]:
    """Parse a rendered SKILL.md back into its cited steps (object + permalink).

    Mirrors render_skill's `- {object}` / `  — [evidence](url)` shape so drift can
    project over certified skills stored as markdown in a brain artifact."""
    steps: List[SkillStep] = []
    lines = markdown.splitlines()
    for i, line in enumerate(lines):
        m = _STEP_RE.match(line)
        if not m:
            continue
        url = ""
        if i + 1 < len(lines):
            c = _CITE_RE.match(lines[i + 1])
            if c:
                url = c.group(1)
        steps.append(SkillStep(predicate="", object=m.group(1), evidence_url=url))
    return steps


def detect_drift(skills: Dict[str, List[SkillStep]], claims: List[ClaimContract]) -> List[Dict]:
    """Return skills gone stale: a claim asserts a step's rule with opposite polarity.

    A claim contradicts a step when their negation-stripped objects are near-identical
    (difflib >= NEAR_DUP_RATIO) but their negation polarity differs."""
    stale: List[Dict] = []
    for name, steps in skills.items():
        for step in steps:
            step_core = _strip_negation(step.object)
            if not step_core:
                continue
            step_neg = _has_negation(step.object)
            for c in claims:
                if _has_negation(c.object) == step_neg:
                    continue  # same polarity => agreement, not contradiction
                if SequenceMatcher(None, step_core, _strip_negation(c.object)).ratio() >= NEAR_DUP_RATIO:
                    stale.append({
                        "skill": name,
                        "step": step.object,
                        "contradicting_claim": c.object,
                        "claim_evidence": (c.metadata or {}).get("evidence_url", ""),
                    })
                    break
            else:
                continue
            break  # one contradiction is enough to mark the skill stale
    return stale


def distill(claims: List[ClaimContract]) -> List[SkillDraft]:
    """Full pipeline: cluster -> draft -> critique(faithfulness). Drafts that fail
    critique still return (with uncited steps intact) so `approve` — not the
    drafter — is the gate that refuses them. Ordered strongest cluster first."""
    return [draft_skill(cluster) for cluster in cluster_claims(claims)]
