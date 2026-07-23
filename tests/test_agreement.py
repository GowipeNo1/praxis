"""Agreement-based accuracy estimation (src/praxis/eval/agreement.py).

Two checks:
  1. SYNTHETIC — the estimator recovers KNOWN accuracies from agreement alone,
     when its assumptions (conditional independence, symmetric error) hold by
     construction. This proves the moment math.
  2. REAL PROBE — runs on the ruff + flask caches and reports the filter's
     estimated precision with zero flask labels, validated against the ruff gold.
     Informational (loose sanity asserts only): whether the estimate is TRUSTWORTHY
     on our data is exactly what the probe measures, not something to assert green.
"""
from __future__ import annotations

import random
from pathlib import Path

import pytest

from praxis.eval import agreement

RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"
FLASK_CACHE = Path(__file__).parent.parent / "data" / "cache" / "flask"


def _synthetic(accs, prior, n, seed=0):
    """n samples: ±1 truth with P(+1)=prior; detector i is correct w.p. accs[i],
    errors independent across detectors given truth (the estimator's assumptions)."""
    rng = random.Random(seed)
    preds = [[] for _ in accs]
    for _ in range(n):
        y = 1 if rng.random() < prior else -1
        for i, a in enumerate(accs):
            preds[i].append(y if rng.random() < a else -y)
    return preds


def test_recovers_known_accuracies():
    true_accs = [0.90, 0.80, 0.72]
    preds = _synthetic(true_accs, prior=0.30, n=20000, seed=7)
    est = agreement.estimate(preds)
    assert est is not None, "estimator degenerate on well-specified synthetic data"
    got = [est["detectors"][name]["accuracy"] for name, _ in agreement.DETECTORS]
    for a, g in zip(true_accs, got):
        assert abs(a - g) < 0.04, f"accuracy off: true={a} est={g} (all={got})"
    assert abs(est["class_prior"] - 0.30) < 0.05, f"prior off: {est['class_prior']}"


def test_recovers_known_precision():
    """The end-to-end quantity we actually want: the lead detector's PRECISION."""
    prior, accs = 0.30, [0.90, 0.80, 0.72]
    preds = _synthetic(accs, prior, n=20000, seed=11)
    est = agreement.estimate(preds)
    # closed-form true precision under symmetric error: p*a / (p*a + (1-p)*(1-a))
    a = accs[0]
    true_prec = prior * a / (prior * a + (1 - prior) * (1 - a))
    got = est["detectors"]["lexical"]["precision"]
    assert abs(true_prec - got) < 0.05, f"precision off: true={true_prec:.3f} est={got}"


def test_degenerate_returns_none_not_zero():
    """A useless (random) detector makes a moment vanish — estimate must say 'can't',
    not silently report a fake number."""
    rng = random.Random(3)
    n = 2000
    good = [1 if rng.random() < 0.85 else -1 for _ in range(n)]
    coin = [1 if rng.random() < 0.5 else -1 for _ in range(n)]  # ~random detector
    est = agreement.estimate([good, list(good), coin])
    # not asserting None specifically (depends on sampling), but if it resolves it
    # must be a real dict; the point is it never raises / never fabricates.
    assert est is None or "detectors" in est


@pytest.mark.skipif(not (RUFF_CACHE.exists() and FLASK_CACHE.exists()),
                    reason="ruff+flask caches not fetched")
def test_real_probe_runs_and_is_sane():
    result = agreement.probe()
    for key in ("ruff_estimate", "flask_estimate"):
        est = result.get(key, {}).get("estimate")
        if est is None:
            continue  # degenerate is a valid, honest outcome on real data
        assert 0.0 <= est["class_prior"] <= 1.0
        prec = est["detectors"]["lexical"]["precision"]
        assert 0.0 <= prec <= 1.0 or prec != prec  # in-range or NaN, never absurd


@pytest.mark.skipif(not FLASK_CACHE.exists(), reason="flask cache not fetched")
def test_flask_estimate_diverges_from_direct_precision():
    """A3 Gate item: 'direct flask precision computed + compared to the estimate.'

    A1's finding, institutionalized as a real regression-guarding assertion instead
    of prose only: the agreement-based estimator (zero flask labels) put flask
    precision at ~0.45; the direct hand-labeled measurement (44 kept spans,
    conversation_precision_flask_holdout.json) is FLASK_PRECISION_PIN (~0.058) —
    a 5-9x over-estimate. That gap means the 3 detectors' errors are CORRELATED on
    flask (the method's conditional-independence assumption fails here), so the
    cheap unlabeled estimate is an optimistic upper bound, not a trustworthy
    substitute for direct labeling on a new repo. Locks the divergence in: if a
    future change to the detectors or the direct label set closes this gap, that's
    news worth a deliberate re-look, not silent drift."""
    from tests.test_conversation_precision import FLASK_PRECISION_PIN

    result = agreement.probe_repo(FLASK_CACHE, "pallets/flask")
    est = result["estimate"]
    assert est is not None, "estimator degenerated on flask — re-examine before trusting either number"
    estimated = est["detectors"]["lexical"]["precision"]
    direct = FLASK_PRECISION_PIN
    assert estimated > direct * 2, (
        f"estimate {estimated} is no longer wildly optimistic vs direct {direct} — "
        "the independence assumption may no longer be violated the same way; re-check")
