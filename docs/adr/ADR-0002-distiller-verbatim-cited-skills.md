# ADR-0002: Distiller — verbatim-cited skill steps, no LLM authoring

## Status

Accepted (2026-07-22)

## Context

S2 distills surviving claims into certified SKILL.md files an agent executes. The
tempting design is an LLM that reads a cluster of claims and *writes* a polished
skill. That reintroduces exactly the hallucination surface ADR-0001 forbids: the
authored prose can assert steps the evidence never contained, and a permalink
next to authored text launders that as sourced. The moat (CLAUDE.md invariant 2)
is that a skill is a governance artifact a human approved — its authority comes
from evidence being mechanically checkable, not from reading well.

## Decision

**A drafted skill's steps are verbatim claim `object`s with their permalinks. The
distiller composes and cites; it never authors the normative content.**

- **Cluster by topic.** Group claims by normalized thread topic (`subject`).
  `simple counting, no sklearn` (SPRINTS S2). Clusters below `MIN_CLUSTER_CLAIMS`
  are not skill-worthy and are dropped.
- **Merge near-duplicate spans with stdlib `difflib`** (`SequenceMatcher.ratio`)
  so a skill doesn't list five rephrasings of one rule. Never `python-Levenshtein`
  (GPLv2); rapidfuzz only if difflib is measurably too slow (it isn't at this
  scale). First-seen span wins — deterministic.
- **Predicate structures the skill, it does not fragment the cluster.** Steps are
  grouped into Requirements / Prohibitions / Conventions sections by `predicate`.
  (Fragmenting a topic into one skill per predicate produces incoherent single-note
  skills; a real convention mixes do's and don'ts.)
- **Every step carries its source or is marked `[uncited]`.** A step whose claim
  has a real `evidence_url` renders as `object — [evidence](url)`. A step with no
  permalink renders `object — [uncited]`. This is the ADR-0001 consequence made
  concrete: uncited content is visible, not silently dropped.
- **`[uncited]` blocks `approve`.** Certification refuses any draft containing the
  `[uncited]` marker. A human fixes the source, never the marker.
- **The S1 judge is the upstream precision filter, not part of drafting.** With
  `PRAXIS_LLM_JUDGE=1` the claims fed in are already precision-filtered; without a
  key the distiller still runs and stays faithful (just noisier). Faithfulness is
  key-independent; precision is not.

## Consequences

- The drafter faithfulness eval (`tests/test_skill_distiller.py`) is a CI gate
  alongside `test_conversation_faithfulness.py`: every rendered step's `object` is
  a verbatim substring of its evidence chunk and carries a real permalink.
- Skills read as bulleted cited rules, not prose. Accepted — authority over polish.
- Recall/coverage of a skill is bounded by what claims literally survived
  extraction; a thin cluster yields a thin skill. S5 hardens precision/recall.
- `distiller/skill_distiller.py` is pure over `ClaimContract`; `commands/skills.py`
  handles IO (source claims, write drafts, approve). S3 serves the certified store
  through `brain/mcp_server.py`'s existing `skills` tool.

## Enforcement points

- `src/praxis/distiller/skill_distiller.py` — cluster/draft/critique/render; steps
  are claim objects, uncited steps marked.
- `src/praxis/commands/skills.py` — `approve` refuses `[uncited]`.
- `tests/test_skill_distiller.py` — faithfulness + `[uncited]`-blocks-approve.
