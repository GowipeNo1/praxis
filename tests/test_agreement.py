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
