"""Distiller glob-skill fix: content-based sub-segmentation (Problem C).

`cluster_claims` grouped claims only by their subject (thread title / doc heading),
so heterogeneous docs under one broad heading collapsed into a single noisy glob-
skill. `_subsplit` adds a deterministic content pass — connected components over a
token-Jaccard graph (no k, stdlib) — that splits an oversized, mixed group into
coherent sub-clusters, while a genuinely single-topic group stays whole (the two-
sided over-fragmentation guard).
"""
from __future__ import annotations

from praxis.contracts.claim_contract import ClaimContract
from praxis.distiller.skill_distiller import cluster_claims


def _claim(subject: str, obj: str, i: int) -> ClaimContract:
    return ClaimContract(
        id=f"{subject}|{i}|{obj}",
        subject=subject, predicate="has_convention", object=obj,
        confidence=0.7, evidence="ev",
        metadata={"evidence_url": f"u{i}", "thread_title": subject},
    )


# One subject, two clearly-different rule-topics: release-tagging vs formatter-width.
_GLOB = [
    _claim("Engineering handbook", "The release is always tagged from main.", 1),
    _claim("Engineering handbook", "We tag the release from main after CI passes.", 2),
    _claim("Engineering handbook", "A release from main is tagged when the build is green.", 3),
    _claim("Engineering handbook", "The release tag on main is pushed after review.", 4),
    _claim("Engineering handbook", "The formatter wraps every line at the configured width.", 5),
    _claim("Engineering handbook", "The formatter width applies to each wrapped line.", 6),
    _claim("Engineering handbook", "Line wrapping in the formatter uses the configured width.", 7),
    _claim("Engineering handbook", "The formatter re-wraps a line that exceeds the width.", 8),
]

# One subject, one topic: all about the formatter's line width. Must NOT fragment.
_COHERENT = [
    _claim("Formatter config", "The formatter wraps every line at the configured width.", 1),
    _claim("Formatter config", "The formatter width applies to each wrapped line.", 2),
    _claim("Formatter config", "Line wrapping in the formatter uses the configured width.", 3),
    _claim("Formatter config", "The formatter re-wraps a line that exceeds the width.", 4),
    _claim("Formatter config", "A wrapped line follows the formatter's configured width.", 5),
    _claim("Formatter config", "The configured width bounds every line the formatter wraps.", 6),
    _claim("Formatter config", "The formatter enforces the line width on wrapping.", 7),
]


def test_glob_group_splits_into_coherent_subclusters():
    clusters = cluster_claims(_GLOB)
    assert len(clusters) >= 2, f"heterogeneous group should sub-split, got {len(clusters)}"
    # every claim survives the split (no silent stranding), and each cluster is
    # content-coherent: no cluster mixes a 'release' claim with a 'formatter' claim.
    assert sum(len(c.claims) for c in clusters) == len(_GLOB)
    for c in clusters:
        objs = " ".join(cc.object.lower() for cc in c.claims)
        assert not ("release" in objs and "formatter" in objs), \
            f"cluster mixed two topics: {[cc.object for cc in c.claims]}"


def test_coherent_group_stays_whole():
    clusters = cluster_claims(_COHERENT)
    assert len(clusters) == 1, f"single-topic group must not fragment, got {len(clusters)}"
    assert len(clusters[0].claims) == len(_COHERENT)


def test_subsplit_is_deterministic():
    a = [c.topic for c in cluster_claims(_GLOB)]
    b = [c.topic for c in cluster_claims(list(reversed(_GLOB)))]
    assert a == b, "sub-split ordering must be order-independent"


def test_synonym_expansion_bridges_abbreviations():
    """'CI' and 'continuous integration' must share tokens (they don't lexically),
    while an unrelated 'continuous' use must not spuriously merge with CI."""
    from praxis.distiller.skill_distiller import _content_tokens, _jaccard, SUBSPLIT_SIM
    ci = _content_tokens("The CI must stay green before we tag.")
    spelled = _content_tokens("Continuous integration should pass before tagging.")
    assert _jaccard(ci, spelled) >= SUBSPLIT_SIM, (ci, spelled, _jaccard(ci, spelled))
    # 'ci' (2 chars) is no longer silently dropped
    assert {"ci", "continuous", "integration"} <= ci
    # a bare 'continuous' topic doesn't collapse into CI (only the abbrev expands)
    other = _content_tokens("We run a continuous profiling dashboard.")
    assert _jaccard(ci, other) < SUBSPLIT_SIM, (ci, other, _jaccard(ci, other))


def test_split_clusters_have_unique_slugs():
    """Two split components sharing a top content token must not collide on skill
    filename (else write_drafts silently overwrites a draft)."""
    from praxis.distiller.skill_distiller import _slug
    # many single-subject claims that will split into components with repeated
    # top tokens (all about 'cache', 'cache', ... but two distinct rules each)
    claims = [
        _claim("Handbook", f"The cache layer stores entry {w} for reuse.", i)
        for i, w in enumerate(["alpha", "beta", "gamma", "delta"])
    ] + [
        _claim("Handbook", f"The queue drains job {w} in order.", 10 + i)
        for i, w in enumerate(["alpha", "beta", "gamma", "delta"])
    ]
    clusters = cluster_claims(claims)
    slugs = [_slug(c.topic) for c in clusters]
    assert len(slugs) == len(set(slugs)), f"slug collision: {slugs}"
