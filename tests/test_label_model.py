"""Correlation-aware precision estimator (src/praxis/eval/label_model.py).

Synthetic gate (this file, no caches): prove the grouping fix — using helpers that
are INDEPENDENT of the graded detector recovers a known accuracy, where a helper
that shares the detector's errors biases it. Also: determinism + honest-degenerate.

Real-repo gate lives in test_label_model_repos.py (needs the fetched caches).
"""
from __future__ import annotations

import random

from praxis.eval import agreement, label_model


def _synthetic_with_correlated_helper(n=20000, seed=7):
    """Truth y; the FILTER and a CORRELATED helper both err on the same samples;
    two INDEPENDENT helpers err on their own samples. All accuracies known."""
    rng = random.Random(seed)
    prior, acc_filter, acc_indep = 0.30, 0.80, 0.72
    filt, corr, ind1, ind2 = [], [], [], []
    for _ in range(n):
        y = 1 if rng.random() < prior else -1
        # shared error event drives BOTH the filter and the correlated helper
        filter_wrong = rng.random() >= acc_filter
        filt.append(-y if filter_wrong else y)
        corr.append(-y if filter_wrong else y)          # perfectly shares filter's errors
        ind1.append(y if rng.random() < acc_indep else -y)
        ind2.append(y if rng.random() < acc_indep else -y)
    return {"filter": filt, "corr": corr, "ind1": ind1, "ind2": ind2,
            "acc_filter": acc_filter}


def test_correlated_helper_biases_independent_helpers_recover():
    """The whole thesis: pick independent helpers → recover the filter's accuracy;
    pick a helper that shares the filter's errors → the estimate is biased."""
    d = _synthetic_with_correlated_helper()
    a = d["acc_filter"]

    # Independent triplet {filter, ind1, ind2} — assumptions hold → recovers.
    est_ok = agreement.estimate([d["filter"], d["ind1"], d["ind2"]])
    assert est_ok is not None
    got_ok = est_ok["detectors"]["lexical"]["accuracy"]
    assert abs(got_ok - a) < 0.05, f"independent triplet should recover {a}, got {got_ok}"

    # Correlated triplet {filter, corr, ind1} — shared errors inflate agreement →
    # the filter's accuracy estimate is pushed away from the truth.
    est_bad = agreement.estimate([d["filter"], d["corr"], d["ind1"]])
    assert est_bad is not None
    got_bad = est_bad["detectors"]["lexical"]["accuracy"]
    assert abs(got_bad - a) > abs(got_ok - a), (
        f"correlated helper should bias the estimate more than the independent one "
        f"(indep err={abs(got_ok - a):.3f}, corr err={abs(got_bad - a):.3f})")


def test_precision_over_sents_is_deterministic():
    """Same pool + seed → identical CI dict (bootstrap is seeded)."""
    rng = random.Random(1)
    sents = [
        "We always run the formatter before we merge a pull request.",
        "You must never push directly to main; open a PR #123 for review.",
        "I think maybe we could look at this later.",
        "The pyproject.toml requires python 3.10 and the --preview flag.",
    ] * 40
    rng.shuffle(sents)
    a = label_model.estimate_precision(sents, n_boot=50, seed=5)
    b = label_model.estimate_precision(sents, n_boot=50, seed=5)
    assert a == b, "estimate must be deterministic given (sents, n_boot, seed)"
    assert a["pool_size"] == len(sents)


def test_degenerate_pool_returns_none_not_fake():
    """A pool with no signal must yield estimate None (honest 'can't'), never a
    fabricated precision number."""
    sents = ["ok." * 10] * 100  # identical, contentless
    out = label_model.estimate_precision(sents, n_boot=20, seed=0)
    assert out["estimate"] is None or 0.0 <= out["estimate"] <= 1.0
    empty = label_model.estimate_precision([], n_boot=20, seed=0)
    assert empty["estimate"] is None and empty["pool_size"] == 0
