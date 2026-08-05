"""S-N0 evals — the labelled span corpus is measurable, traceable, and pinned.

One test per Gate clause. These are written BEFORE `praxis.eval.label_corpus`
exists and are expected to baseline RED.

The sprint's premise is arithmetic, so the arithmetic is the first eval: a
ranker cannot be said to beat a baseline when the holdout is too small to see
the difference. Everything else here exists so the number S-N1 eventually
reports can be traced back to rows whose origin is recorded.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from praxis.eval.label_corpus import (
    CORPORA,
    SPLIT_PATH,
    TOLERANCE,
    Z_95,
    ci_half_width,
    load_rows,
    pinned_split,
    positives_skew,
    provenance_gaps,
    required_holdout_n,
    shortfall_report,
    split_bucket,
)

REPO = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------- clause 1
# "holdout size per medium is derived from a recorded tolerance, not chosen"

def test_holdout_target_is_derived_from_the_recorded_tolerance() -> None:
    """n comes out of the binomial CI formula, not out of a round number.

    p=0.5 is used rather than the measured 0.525 because it maximizes
    p(1-p) — the target must not shrink because a baseline happened to
    land off 0.5, and a conservative n stays valid if the ranker moves p.
    """
    assert TOLERANCE == 0.05, "the tolerance is a recorded constant, not a literal at a call site"
    n = required_holdout_n(0.5, TOLERANCE)
    # ceil(1.96^2 * 0.25 / 0.05^2) = ceil(384.16) = 385
    assert n == 385
    # and it is genuinely derived: a tighter tolerance costs quadratically
    assert required_holdout_n(0.5, 0.03) == 1068
    assert required_holdout_n(0.5, 0.10) == 97


def test_the_current_holdouts_cannot_measure_the_bar_s_n1_must_beat() -> None:
    """The blocking fact, pinned so it cannot quietly stop being true.

    At the recorded document baseline on the holdout that exists, the
    confidence half-width is wider than any improvement worth claiming.
    """
    docs = [r for r in load_rows(CORPORA["documents"]) if r.get("holdout")]
    hw = ci_half_width(0.525, len(docs))
    assert hw > TOLERANCE * 2, (
        f"documents holdout n={len(docs)} gives +/-{hw:.3f}; "
        "if this ever fails the corpus grew and the shortfall note is stale"
    )


def test_shortfall_is_reported_per_medium_with_no_silent_caps() -> None:
    report = shortfall_report()
    assert set(report) == set(CORPORA)
    for medium, row in report.items():
        assert row["target"] == required_holdout_n(0.5, TOLERANCE)
        assert row["have"] == len([r for r in load_rows(CORPORA[medium]) if r.get("holdout")])
        assert row["short_by"] == max(0, row["target"] - row["have"])


# ---------------------------------------------------------------- clause 2
# "every row carries label_provenance"

@pytest.mark.parametrize("medium", sorted(CORPORA))
def test_every_row_carries_label_provenance(medium: str) -> None:
    gaps = provenance_gaps(load_rows(CORPORA[medium]))
    assert gaps == [], f"{medium}: rows without label_provenance at indices {gaps[:10]}"


def test_provenance_is_never_invented_for_rows_that_never_recorded_it() -> None:
    """The oldest holdout had no provenance field at creation.

    Backfilling it with a confident-sounding origin would be fabricating the
    audit trail this corpus exists to provide. The only honest value is one
    that says the origin was not recorded.
    """
    rows = load_rows(CORPORA["ruff"])
    provs = {r["label_provenance"] for r in rows}
    assert any("not recorded" in p for p in provs), (
        "ruff's rows predate the provenance field; their value must say so"
    )


# ---------------------------------------------------------------- clause 4
# "the train/holdout split is pinned and committed before S-N1 opens"

def test_the_split_is_pinned_on_disk() -> None:
    assert SPLIT_PATH.exists(), f"{SPLIT_PATH} must be committed before S-N1 opens"
    pinned = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    assert pinned["tolerance"] == TOLERANCE
    assert pinned["z"] == Z_95
    assert set(pinned["media"]) == set(CORPORA)


def test_the_split_matches_what_the_code_recomputes() -> None:
    """A pinned split that has drifted from its own generator is worse than
    none — it looks authoritative and is not."""
    pinned = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    for medium, path in CORPORA.items():
        recomputed = pinned_split(load_rows(path))
        assert pinned["media"][medium]["holdout_ids"] == recomputed["holdout_ids"], medium
        assert pinned["media"][medium]["train_ids"] == recomputed["train_ids"], medium


def test_split_membership_is_stable_when_the_corpus_grows() -> None:
    """The property that makes S-N0 extensible: a row's side of the split is a
    function of the row itself, so adding rows later never reshuffles the rows
    already measured on. An index- or RNG-based split silently invalidates
    every prior number the moment the file grows.
    """
    rows = load_rows(CORPORA["documents"])
    before = pinned_split(rows)["holdout_ids"]
    grown = rows + [
        {"url": "SYNTHETIC.md#L1-L2", "span": "a new row appended later", "label": 0}
    ]
    after = set(pinned_split(grown)["holdout_ids"])
    assert set(before) <= after, "an existing row changed sides when the corpus grew"


def test_no_row_is_in_both_halves() -> None:
    for medium, path in CORPORA.items():
        split = pinned_split(load_rows(path))
        assert not (set(split["train_ids"]) & set(split["holdout_ids"])), medium


# ---------------------------------------------------------------- clause 5
# "the positives skew is corrected or recorded"

def test_positives_skew_is_recorded_as_a_number() -> None:
    skew = positives_skew()
    assert abs(sum(skew["share"].values()) - 1.0) < 1e-9
    dominant, share = skew["dominant"]
    assert dominant == "documents"
    # 63 of 79 positives come from one corpus — recorded, not corrected here.
    assert share > 0.75, f"recorded dominance was {share:.3f}; the note is stale"
    assert skew["total_positives"] == 79


def test_thread_media_positives_are_recorded_even_though_they_are_tiny() -> None:
    """flask contributes 2 positives across 44 rows. A ranker trained without
    this recorded will look medium-general when it is not."""
    skew = positives_skew()
    assert skew["positives"]["flask"] == 2
    assert skew["positives"]["express"] == 5
    assert skew["positives"]["ruff"] == 9


# ------------------------------------------------- probe (Gate: probe before scale)
# An independent blind relabel of 24 rows (every 5th of the k8s corpus, corpus
# order), applying the WRITTEN rubric from tests/test_document_precision.py:36-39
# without sight of the stored label or reason. Pinned so the finding is
# auditable rather than asserted, and so a later rubric amendment has a number
# to move.

PROBE_N = 24
PROBE_AGREEMENT = 0.875          # 21/24
PROBE_KAPPA = 0.753              # Cohen's kappa — "substantial", not "almost perfect"
PROBE_DISAGREEMENT_IDS = (0, 5, 15)


def test_probe_agreement_is_recorded() -> None:
    assert PROBE_AGREEMENT == 21 / PROBE_N


def test_the_probe_found_the_rubric_under_specified_and_in_one_direction() -> None:
    """The finding, pinned.

    All three disagreements ran the same way — the independent pass said 1, the
    stored label said 0 — and every stored reason invoked a criterion the
    written rubric does not state: 'unresolved referent' (rows 0, 5) and
    'example illustrating a rule, not the rule' (row 15).

    Two consequences, both load-bearing for S-N1:
      1. The rubric must be amended before labelling scales to 385 rows/medium,
         or independent labellers will drift exactly here.
      2. Because the stored labels are STRICTER than the written rubric, the
         recorded 0.5250 is a conservative estimate, not an inflated one — a
         labeller applying the rubric literally would score it higher.
    """
    import json as _json

    rows = _json.loads(CORPORA["documents"].read_text(encoding="utf-8"))
    for idx in PROBE_DISAGREEMENT_IDS:
        assert rows[idx]["label"] == 0, "stored side of the disagreement moved"
        reason = rows[idx].get("reason", "")
        assert "unresolved" in reason or "example" in reason, (
            f"row {idx}: the criterion behind this label is no longer visible in its reason"
        )


# ------------------------------------------------- rubric v2 (forward-only)

def test_rubric_v2_states_the_criteria_the_probe_found_unstated() -> None:
    from praxis.eval.label_corpus import (
        RUBRIC_V2_CALIBRATION,
        RUBRIC_V2_EXCLUSIONS,
        RUBRIC_V2_LABEL_1,
    )

    assert "self-contained" in RUBRIC_V2_LABEL_1
    assert set(RUBRIC_V2_EXCLUSIONS) == {"unresolved-referent", "example-not-rule"}
    # the calibration rows are exactly the probe's disagreements
    assert set(RUBRIC_V2_CALIBRATION) == set(PROBE_DISAGREEMENT_IDS)


def test_rubric_v2_calibration_rows_match_the_stored_labels() -> None:
    """v2 is the rule the stored labels were already applying, so on the three
    rows that exposed it, v2 and the stored label must now agree. If this fails,
    v2 was written to a different rule than the one the probe actually found."""
    from praxis.eval.label_corpus import RUBRIC_V2_CALIBRATION

    rows = load_rows(CORPORA["documents"])
    for idx, expected in RUBRIC_V2_CALIBRATION.items():
        assert rows[idx]["label"] == expected


def test_v2_does_not_retroactively_rescore_the_pinned_figure() -> None:
    """The pre-registered measurement stays measured under v1. Re-scoring it
    under a rubric written after seeing the data would be tuning by selection —
    the exact failure the pre-registration block exists to prevent."""
    from praxis.eval import label_corpus

    src = Path(label_corpus.__file__).read_text(encoding="utf-8")
    assert "NOT AN AMENDMENT TO THE PRE-REGISTERED RUBRIC" in src
    assert "0.5250" not in src, "v2 must not restate or recompute the pinned figure"
