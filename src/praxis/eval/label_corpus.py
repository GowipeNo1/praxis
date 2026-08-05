"""S-N0 — the labelled span corpus, made measurable, traceable and pinned.

S-R12 was recorded as producing "the labelled data the ranker needs". It did not,
at the size a ranker needs. This module is the instrument that says so with a
number instead of an opinion, and pins the split S-N1 must report against.

WHY THE TARGET IS DERIVED, NOT CHOSEN
-------------------------------------
A precision figure on n rows carries a binomial confidence half-width of
`z*sqrt(p*(1-p)/n)`. At the recorded document baseline p=0.525 on the holdout
that exists (n=24) that is about +/-0.20 — wider than any improvement worth
claiming. S-N1's bar is "beat 0.525 documents / 0.750 ruff"; a measurement that
cannot see a 5-point move cannot adjudicate it.

`p=0.5` is used to derive the target rather than the measured 0.525, because
p(1-p) is maximal there: the target must not shrink because a baseline happened
to land off 0.5, and a conservative n stays valid if the ranker moves p.

WHY THE SPLIT IS HASHED, NOT SHUFFLED
-------------------------------------
A row's side of the split is a pure function of the row's own identity, so
appending rows later never moves a row already measured on. An index-based or
RNG-based split silently invalidates every prior number the moment the file
grows — and this corpus is expected to grow (that is the point of S-N0).

Stdlib only (`hashlib`, `json`, `math`) — reuse-ladder rung 3, no new dependency.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Dict, List

_REPO = Path(__file__).resolve().parents[3]
_EVALS = _REPO / "evals"

#: medium key -> labelled holdout file. Keys are the names every downstream
#: figure is quoted under, so a report can never silently rename a corpus.
CORPORA: Dict[str, Path] = {
    "documents": _EVALS / "document_precision_k8s_holdout.json",
    "ruff": _EVALS / "conversation_precision_holdout.json",
    "flask": _EVALS / "conversation_precision_flask_holdout.json",
    "express": _EVALS / "conversation_precision_express_holdout.json",
}

#: The pinned train/holdout split S-N1 must report against.
SPLIT_PATH = _EVALS / "span_ranker_split.json"

#: Recorded tolerance: the smallest precision move worth claiming. Not a round
#: number picked for looks — it is the half-width the Gate is derived from, and
#: changing it changes the required n quadratically (see `required_holdout_n`).
TOLERANCE = 0.05

#: 95% two-sided normal quantile.
Z_95 = 1.96

#: Fraction of rows assigned to the holdout side of the pinned split.
HOLDOUT_FRACTION = 0.20

#: Value used for rows created before `label_provenance` existed. It says the
#: origin was not recorded, which is the only honest thing it can say —
#: backfilling a confident-sounding origin would fabricate the audit trail this
#: corpus exists to provide.
UNRECORDED_PROVENANCE = "origin not recorded at creation (pre-dates the field; S-R11-era)"


def required_holdout_n(p: float, half_width: float, z: float = Z_95) -> int:
    """Rows needed for a binomial proportion `p` to carry `+/-half_width`."""
    return math.ceil((z * z) * p * (1.0 - p) / (half_width * half_width))


def ci_half_width(p: float, n: int, z: float = Z_95) -> float:
    """The half-width a proportion `p` measured on `n` rows actually carries."""
    if n <= 0:
        return float("inf")
    return z * math.sqrt(p * (1.0 - p) / n)


def load_rows(path: Path) -> List[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def row_id(row: dict) -> str:
    """Stable identity for a labelled row: its source location plus its span.

    Deliberately not the list index — see the module docstring on why the split
    must survive the corpus growing.
    """
    key = f"{row.get('url', '')}\x00{row.get('span', '')}".encode("utf-8")
    return hashlib.sha256(key).hexdigest()[:16]


def split_bucket(row: dict) -> int:
    """0..999, uniform over row identity."""
    return int(row_id(row)[:8], 16) % 1000


def pinned_split(rows: List[dict]) -> Dict[str, List[str]]:
    """Deterministic train/holdout split, stable under corpus growth."""
    cutoff = int(HOLDOUT_FRACTION * 1000)
    holdout, train = [], []
    for row in rows:
        (holdout if split_bucket(row) < cutoff else train).append(row_id(row))
    return {"holdout_ids": sorted(holdout), "train_ids": sorted(train)}


def provenance_gaps(rows: List[dict]) -> List[int]:
    """Indices of rows carrying no `label_provenance`."""
    return [i for i, r in enumerate(rows) if not r.get("label_provenance")]


def positives_skew() -> dict:
    """How the positive labels are distributed across corpora.

    Recorded rather than corrected: 63 of 79 positives come from one corpus, and
    a ranker trained on that without the skew stated will read as medium-general
    when it is not.
    """
    positives = {m: sum(1 for r in load_rows(p) if r.get("label") == 1) for m, p in CORPORA.items()}
    total = sum(positives.values())
    share = {m: (c / total if total else 0.0) for m, c in positives.items()}
    dominant = max(share.items(), key=lambda kv: kv[1])
    return {
        "positives": positives,
        "total_positives": total,
        "share": share,
        "dominant": dominant,
    }


def shortfall_report() -> Dict[str, dict]:
    """Per medium: rows the Gate's tolerance requires vs rows that exist.

    No silent caps — every medium appears, including the ones that are fine.
    """
    target = required_holdout_n(0.5, TOLERANCE)
    out: Dict[str, dict] = {}
    for medium, path in CORPORA.items():
        rows = load_rows(path)
        have = len([r for r in rows if r.get("holdout")])
        out[medium] = {
            "target": target,
            "have": have,
            "short_by": max(0, target - have),
            "half_width_at_p50": ci_half_width(0.5, have),
        }
    return out


# --------------------------------------------------------------------------
# RUBRIC v2 — forward-only. Written 2026-08-05 from S-N0's probe.
#
# NOT AN AMENDMENT TO THE PRE-REGISTERED RUBRIC. `tests/test_document_precision.py`
# pre-registers its rubric before measuring, precisely so a rubric cannot be
# chosen after seeing the data. The pinned document-precision figure stays
# measured under v1 and is not re-scored here — that number has exactly one home,
# and it is not this file. v2 governs labelling done from now on.
#
# WHAT THE PROBE FOUND. An independent blind pass over 24 rows using v1's written
# text agreed with the stored labels 21/24 (kappa 0.753). All three disagreements
# ran one way — the independent pass said 1, stored said 0 — and each stored
# reason invoked a criterion v1 never states. The stored labels were applying a
# stricter rule than the one written down. v2 writes that rule down.
#
# The direction matters and is recorded: because the applied rule was STRICTER
# than the published one, the v1 figure is conservative, not inflated.

RUBRIC_V2_LABEL_1 = (
    "a standing, actionable rule/policy/decision about how the team does "
    "engineering work (a convention worth certifying into a skill), AND the span "
    "states it self-containedly"
)

#: The criteria the stored labels were already applying, now stated. Each is
#: keyed by the probe row that exposed it, so the rule can be re-checked against
#: the case that motivated it rather than argued from memory.
RUBRIC_V2_EXCLUSIONS = {
    "unresolved-referent": (
        "The span's subject or object is a pronoun or deictic ('them', 'this "
        "policy') whose referent is not in the span. The rule may be real, but "
        "the span does not carry it — a skill certified from it would be "
        "un-actionable. Probe rows 0 and 5."
    ),
    "example-not-rule": (
        "The span illustrates a rule rather than stating it ('For example, "
        "when creating a PersistentVolumeClaim...'). The instance is not the "
        "convention. Probe row 15."
    ),
}

#: Held-out check rows for v2: id -> expected label under v2. These are the three
#: shapes that produced disagreement under v1. A labeller (human or agent) whose
#: pass disagrees here has not internalized v2 and their batch is suspect.
RUBRIC_V2_CALIBRATION = {0: 0, 5: 0, 15: 0}


def rubric_v2_disagreement_shapes() -> Dict[str, str]:
    """The exclusions, for embedding in a labelling brief."""
    return dict(RUBRIC_V2_EXCLUSIONS)
