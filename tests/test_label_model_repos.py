"""Real-repo gate for the correlation-aware precision estimator (label_model.py).

This is NOT a "we fixed the estimate" gate — it institutionalizes the honest
NEGATIVE result (see the label_model module docstring) as regression guards:

  1. The method WORKS where the positive base rate is healthy: on ruff, the
     estimator's bootstrap CI covers the direct-labeled precision (LORO hit).
  2. The method FAILS, confidently, on low-base-rate repos: flask/express
     estimates sit far above their direct pins and the CIs exclude them. Locked
     in so that if a future change makes the CI honestly cover, that's NEWS.
  3. Two independent agreement estimators (naive moment ~0.45, triplet ~0.92)
     give wildly different WRONG answers on flask (truth 0.058) — proving the
     agreement family is not even a stable upper bound off a healthy repo.

Any helper/LF change must be tuned on the 80% train rows only; these caches are
the unlabeled pools, and the direct pins come from the fixed labeled holdouts.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from praxis.eval import agreement, label_model

_CACHE = Path(__file__).parent.parent / "data" / "cache"
RUFF = _CACHE / "ruff"
FLASK = _CACHE / "flask"
EXPRESS = _CACHE / "express"


@pytest.mark.skipif(not RUFF.exists(), reason="ruff cache not fetched")
def test_ruff_loro_ci_covers_direct_precision():
    """Where the base rate is healthy the estimator is trustworthy: ruff's direct
    precision (~0.75) falls inside the bootstrap CI."""
    r = label_model.estimate_precision_for_repo("ruff", seed=0)
    assert r["estimate"] is not None
    assert r["ci_low"] <= 0.75 <= r["ci_high"], (
        f"ruff CI [{r['ci_low']}, {r['ci_high']}] should cover direct 0.75 — "
        "if it no longer does, the estimator or the pool changed materially")


@pytest.mark.skipif(not FLASK.exists(), reason="flask cache not fetched")
def test_flask_estimator_is_confidently_wrong_low_base_rate():
    """The documented failure: on flask the estimate is far above the direct 0.058
    and the CI excludes it — the agreement family cannot see the base-rate collapse.
    Regression guard, not a bar we tune toward."""
    r = label_model.estimate_precision_for_repo("flask", seed=0)
    assert r["estimate"] is not None and r["estimate"] > 0.3, (
        f"flask estimate {r['estimate']} unexpectedly near truth — re-examine the finding")
    assert not (r["ci_low"] <= 0.058 <= r["ci_high"]), (
        "flask CI now covers the direct 0.058 — that would be NEWS; re-check before trusting")


@pytest.mark.skipif(not EXPRESS.exists(), reason="express cache not fetched")
def test_express_estimator_is_confidently_wrong_zero_base_rate():
    r = label_model.estimate_precision_for_repo("express", seed=0)
    assert r["estimate"] is not None and r["estimate"] > 0.3
    assert not (r["ci_low"] <= 0.0 <= r["ci_high"]), (
        "express CI now covers the direct 0.0 — that would be NEWS; re-check before trusting")


@pytest.mark.skipif(not FLASK.exists(), reason="flask cache not fetched")
def test_both_agreement_estimators_wildly_overestimate_flask():
    """Naive moment estimator (~0.47) AND triplet estimator (~0.92) both sit many
    times above the direct-labeled 0.058 — two independent, principled agreement
    estimators, both wrong in the same optimistic direction. The family is not even
    a stable upper bound off a healthy-base-rate repo, so neither number may be
    cited as flask precision. Regression guard: if either drops near 0.058 that's
    NEWS worth a deliberate re-look."""
    naive = agreement.probe_repo(FLASK, "pallets/flask")["estimate"]["detectors"]["lexical"]["precision"]
    triplet = label_model.estimate_precision_for_repo("flask", seed=0)["estimate"]
    direct = 0.058
    assert naive > 3 * direct and triplet > 3 * direct, (
        f"an agreement estimator stopped wildly over-estimating flask "
        f"(naive={naive}, triplet={triplet}, direct={direct}) — re-check the finding")


@pytest.mark.skipif(not (RUFF.exists() and FLASK.exists() and EXPRESS.exists()),
                    reason="all three caches needed for the LORO summary")
def test_leave_one_repo_out_hits_only_where_base_rate_healthy():
    """LORO across all three: the CI covers the direct pin for ruff only. This is
    the honest self-report — the estimator is validated to be trustworthy exactly
    where a labeled probe would confirm a non-collapsed base rate."""
    rows = label_model.leave_one_repo_out(seed=0)
    covered = {r["repo"] for r in rows if r["covers"]}
    assert "ruff" in covered, "ruff LORO regressed — the estimator broke where it used to work"
    assert covered == {"ruff"}, (
        f"LORO coverage changed to {covered}; a low-base-rate repo now covering is NEWS")
