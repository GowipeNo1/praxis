"""Correlation-aware precision estimate for the conversation filter (triplet method).

The naive 3-detector estimator in `agreement.py` over-estimates flask precision
~0.45 vs the direct-labeled 0.058 (asserted in test_agreement.py). Root cause,
confirmed by reading the code: its two "helper" detectors are NOT independent of
the filter it grades. `d_subject` matches `_TEAM_SUBJECT`, which overlaps `_SUBJECT`
— a term that lives *inside* `_score`. So the filter and its helper share errors,
the conditional-independence assumption the moment math rests on fails, and the
estimate inflates.

This module keeps the same closed-form triplet math (it IS the direct
generalization — Fu et al. 2020, FlyingSquid; and agreement.estimate is reused
verbatim), but fixes the correlation two ways:

  1. Grouping. The correlated signals (marker / process / subject) are already
     collapsed *into* the filter (`_score`), so we never use them as separate
     helpers. Every helper is drawn from OUTSIDE `_score` — a distinct feature
     basis — so each triplet actually satisfies independence:
       - lf_referential : names a file / flag / backtick artifact (agreement._REFERENTIAL)
       - lf_issue_ref   : cites an issue / PR / review number (governance signal)
       - lf_length      : sentence sits in the typical-convention length band (structural)
     Precision of the filter = median over all independent helper PAIRS, so one
     weak/degenerate helper can't swing the estimate.

  2. Bootstrap CI, not a point estimate. Resample the candidate pool (seeded,
     deterministic) and report {estimate, ci_low, ci_high}. When the helpers are
     weak the interval goes WIDE and honest instead of confidently wrong.

Correctness is not asserted by fiat: `leave_one_repo_out` checks the CI against
the real direct-labeled precision on a held-out repo (109 labeled rows exist —
we are not truly unsupervised), and the synthetic test proves the grouping fix
recovers a known accuracy where a correlated helper biases it.

  ══ EMPIRICAL RESULT (the honest finding this module institutionalizes) ══
  The synthetic math is sound and LORO covers the truth on ruff (est ~0.84,
  CI ~[0.74,0.90], direct 0.75). But on the LOW-BASE-RATE repos the triplet
  estimator is confidently, tightly WRONG — flask est ~0.92 CI ~[0.87,0.94]
  (direct 0.058); express est ~0.88 (direct 0.0) — WORSE than the naive
  moment estimator's already-bad flask 0.45. Root cause, and it is fundamental
  to the whole agreement/weak-supervision family (not a helper-tuning miss):
  when real positives are ~5% or fewer, every surface LF fires on the same
  "engineering-flavoured" spans regardless of whether they are standing
  conventions, so their mutual AGREEMENT is high while their agreement with
  the true (rare) label is near zero. The moment math reads that shared
  topic-homogeneity as shared CORRECTNESS and inflates. This is A2's finding
  ("residual FPs are linguistically identical to real conventions") proven at
  the estimator level, now with TWO independent estimators giving wildly
  different wrong answers (moment 0.45, triplet 0.92, truth 0.058) — which is
  the real lesson: the agreement estimate is not even a stable upper bound off
  a healthy-base-rate repo, so it must never be cited as a precision number on
  a new messy repo. Precision estimation there genuinely needs labels or a
  model-backed judge; the unlabeled agreement path is a dead end for it.
  The estimator CANNOT self-detect the collapsed-base-rate regime from
  unlabeled data (the CI does not widen on flask/express) — a labeled probe of
  a new repo is the only honest signal, which LORO here provides.

Reuse ladder: pure stdlib (math/random via agreement.estimate) — the triplet
method is scalar arithmetic over triplets, so no numpy/scipy/snorkel. snorkel was
rejected anyway (drags torch; its released LabelModel assumes conditional
independence by default, and — per the result above — would hit the same
base-rate wall regardless of correlation modelling).

ponytail: helpers are hand-picked weak LFs, deliberately NOT tuned to flask/
express (tuning to the holdout is banned); the negative result stands as the
finding rather than being fitted away.
"""
from __future__ import annotations

import random
import re
from itertools import combinations
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

from praxis.eval import agreement
from praxis.eval.agreement import _REFERENTIAL, candidate_sentences, d_lexical

# ── helper labeling functions, all with a feature basis OUTSIDE _score ─────────
_ISSUE_REF = re.compile(r"#\d+|/(?:pull|issues|commit)/|\bPR\s*#?\d|\bissue\b", re.IGNORECASE)
_LEN_LO, _LEN_HI = 40, 180  # typical standing-convention sentence band


def lf_referential(sent: str) -> int:
    return 1 if _REFERENTIAL.search(sent) else -1


def lf_issue_ref(sent: str) -> int:
    return 1 if _ISSUE_REF.search(sent) else -1


def lf_length(sent: str) -> int:
    return 1 if _LEN_LO <= len(sent) <= _LEN_HI else -1


HELPERS: List[Callable[[str], int]] = [lf_referential, lf_issue_ref, lf_length]


# ── the estimator ──────────────────────────────────────────────────────────────
def precision_from_preds(preds3: Sequence[Sequence[int]]) -> Optional[float]:
    """Triplet precision of detector 0 from three ±1 pred vectors. Reuses the
    verbatim moment math in agreement.estimate; None when degenerate (honest)."""
    est = agreement.estimate(preds3)
    if est is None:
        return None
    prec = est["detectors"]["lexical"]["precision"]
    return prec if prec == prec else None  # drop NaN


def _precision_from_vote_rows(rows: Sequence[Sequence[int]]) -> Optional[float]:
    """rows[k] = [filter_vote, referential_vote, issue_vote, length_vote] for span k.
    Filter precision = median over every INDEPENDENT (filter, helper_a, helper_b)
    triplet. One bad triplet can't dominate. None if every triplet degenerates."""
    if not rows:
        return None
    filt = [r[0] for r in rows]
    vals: List[float] = []
    for a, b in combinations(range(1, 1 + len(HELPERS)), 2):
        p = precision_from_preds([filt, [r[a] for r in rows], [r[b] for r in rows]])
        if p is not None:
            vals.append(p)
    if not vals:
        return None
    vals.sort()
    m = len(vals) // 2
    return vals[m] if len(vals) % 2 else (vals[m - 1] + vals[m]) / 2


def _vote_rows(sents: Sequence[str]) -> List[List[int]]:
    """Precompute every LF vote per span ONCE (LFs are deterministic), so bootstrap
    resamples indices instead of re-running regexes over thousands of strings."""
    return [[d_lexical(s), *[h(s) for h in HELPERS]] for s in sents]


def precision_over_sents(sents: Sequence[str]) -> Optional[float]:
    return _precision_from_vote_rows(_vote_rows(sents))


def estimate_precision(
    sents: Sequence[str], *, n_boot: int = 200, seed: int = 0, ci: float = 0.90
) -> Dict:
    """Point estimate + bootstrap CI of the filter's precision over a candidate pool.
    Deterministic given (sents, n_boot, seed)."""
    rows = _vote_rows(sents)
    point = _precision_from_vote_rows(rows)
    rng = random.Random(seed)
    n = len(rows)
    boots: List[float] = []
    for _ in range(n_boot):
        sample = [rows[rng.randrange(n)] for _ in range(n)] if n else []
        v = _precision_from_vote_rows(sample)
        if v is not None:
            boots.append(v)
    lo = hi = None
    if boots:
        boots.sort()
        tail = (1 - ci) / 2
        lo = boots[min(len(boots) - 1, int(tail * len(boots)))]
        hi = boots[min(len(boots) - 1, int((1 - tail) * len(boots)))]
    return {
        "estimate": round(point, 3) if point is not None else None,
        "ci_low": round(lo, 3) if lo is not None else None,
        "ci_high": round(hi, 3) if hi is not None else None,
        "pool_size": n,
        "n_boot": len(boots),
    }


# ── real-repo probe + leave-one-repo-out validation on the 109 labeled rows ─────
_ROOT = Path(__file__).resolve().parents[3]
_CACHE = _ROOT / "data" / "cache"
_EVALS = _ROOT / "evals"
# repo key -> (cache subdir, ingest repo arg, holdout file, direct-precision pin)
REPOS = {
    "ruff": ("ruff", "astral-sh/ruff", "conversation_precision_holdout.json", 0.75),
    "flask": ("flask", "pallets/flask", "conversation_precision_flask_holdout.json", 0.058),
    "express": ("express", "expressjs/express", "conversation_precision_express_holdout.json", 0.0),
}


def _pool_for(repo_key: str, workspace: str = "ws") -> Optional[List[str]]:
    sub, repo, _, _ = REPOS[repo_key]
    cache = _CACHE / sub
    if not cache.exists():
        return None
    from praxis.connectors.github_threads import ingest

    _, chunks = ingest(cache, workspace, repo)
    return [s for ch in chunks for s in candidate_sentences(ch.text)]


def estimate_precision_for_repo(repo_key: str, *, seed: int = 0) -> Optional[Dict]:
    sents = _pool_for(repo_key)
    if sents is None:
        return None
    out = estimate_precision(sents, seed=seed)
    out["repo"] = repo_key
    out["direct_pin"] = REPOS[repo_key][3]
    return out


def leave_one_repo_out(*, seed: int = 0) -> List[Dict]:
    """For each repo with a cache present, report whether the estimator's CI covers
    that repo's DIRECT-labeled precision. The estimator sees no labels; the pins are
    the held-out ground truth. `covers` True is the honest hit."""
    results: List[Dict] = []
    for key in REPOS:
        r = estimate_precision_for_repo(key, seed=seed)
        if r is None:
            continue
        pin = r["direct_pin"]
        lo, hi = r["ci_low"], r["ci_high"]
        r["covers"] = lo is not None and hi is not None and lo - 1e-9 <= pin <= hi + 1e-9
        results.append(r)
    return results


def probe(*, seed: int = 0) -> List[Dict]:
    rows = leave_one_repo_out(seed=seed)
    print("\n=== correlation-aware filter-precision estimate (triplet + bootstrap CI) ===")
    print(f"{'repo':8} {'pool':>6} {'est':>6} {'ci_low':>7} {'ci_high':>8} {'direct':>7} covers")
    for r in rows:
        print(f"{r['repo']:8} {r['pool_size']:>6} {str(r['estimate']):>6} "
              f"{str(r['ci_low']):>7} {str(r['ci_high']):>8} {r['direct_pin']:>7} {r['covers']}")
    return rows


if __name__ == "__main__":
    probe()
