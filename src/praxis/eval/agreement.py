"""Agreement-based accuracy/precision estimation on UNLABELED data.

The generalization gap: the deterministic conversation filter scores 0.60 precision
on the 24-span ruff holdout, but that's the set it was tuned on. Hand-labeling a
second repo (flask) to check it is the honest-but-expensive path. This module is
the cheap path from the literature.

Method of moments for 3 conditionally-independent binary classifiers
(Platanios et al., UAI'14 / ICML'16; Jaffe et al., AISTATS'15). Map each detector's
prediction to ±1. Under (a) conditional independence given the true label and
(b) symmetric per-detector error (TPR==TNR), the pairwise "agreement moment"
    G_ij = 2*P(agree_ij) - 1 = psi_i * psi_j,  where psi_i = 2*acc_i - 1
factorizes, so from three detectors:
    psi_i = sqrt(G_ij * G_ik / G_jk)      (sign: assume better-than-random)
    acc_i = (1 + psi_i) / 2
and the class prior p falls out of each detector's observed positive rate r_i:
    r_i = (1 - acc_i) + p*(2*acc_i - 1)  =>  p = (r_i - (1 - acc_i)) / (2*acc_i - 1)
Precision of a detector then follows from acc_i and p (symmetric-error form):
    precision_i = p*acc_i / (p*acc_i + (1 - p)*(1 - acc_i))

So the filter's precision on flask is estimable with ZERO flask labels — provided
the three detectors' errors are roughly independent. That assumption is the whole
ballgame; `probe_repo` validates the estimate against the real ruff gold sample,
where truth IS known, so we learn whether to trust the flask number.

ponytail: symmetric-error + independence assumptions; if the ruff validation gap is
large the detectors are correlated. The correlation-aware successor is
`praxis.eval.label_model` (triplet method, decorrelated helpers, bootstrap CI) —
but its empirical finding is that NO agreement estimator (this one or that one)
recovers precision on a low-base-rate repo like flask: both wildly over-estimate
(0.45 / 0.92 vs direct 0.058) because rare positives make surface LFs mutually
agree on topic, not on truth. So the agreement estimate is validated (leave-one-
repo-out) as trustworthy only where the positive base rate is healthy (ruff), and
must never be cited as a precision number on a new messy repo — that needs labels
or a model-backed judge. See label_model.py's module docstring for the full result.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from praxis.compiler.providers.conversation import (
    ACCEPT_SCORE, MAX_LEN, MIN_LEN, _SENT_SPLIT, _score,
)

# ── the candidate universe: every structurally-valid sentence, pre-score-gate ──
# Mirrors conversation._extract_spans' structural filter (the loop minus the score
# cut) so all three detectors judge the exact same span set.


def candidate_sentences(text: str) -> List[str]:
    out: List[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((">", "```", "#", "|")):
            continue
        if line.startswith("    "):
            continue
        for sent in _SENT_SPLIT.split(stripped):
            sent = sent.strip()
            if MIN_LEN <= len(sent) <= MAX_LEN and "?" not in sent:
                out.append(sent)
    return out


# ── three detectors with deliberately different feature bases (for independence) ──
# d_lexical  : THE filter under test — normative markers + process/subject scoring.
# d_referential: names a concrete engineering artifact (file, flag, config, backtick).
# d_subject  : a team/social subject ("we/our/policy") — social, not lexical-normative.
_REFERENTIAL = re.compile(
    r"(\b\w+\.(?:py|toml|cfg|ini|md|ya?ml|json|rs|txt|lock)\b|--[a-z][\w-]+|"
    r"\bpyproject\b|\bchangelog\b|`[^`]+`)",
    re.IGNORECASE,
)
_TEAM_SUBJECT = re.compile(
    r"\b(we|our|us|you|your|everyone|team|maintainers?|the rule|policy|convention)\b",
    re.IGNORECASE,
)


def d_lexical(sent: str) -> int:
    return 1 if _score(sent) >= ACCEPT_SCORE else -1


def d_referential(sent: str) -> int:
    return 1 if _REFERENTIAL.search(sent) else -1


def d_subject(sent: str) -> int:
    return 1 if _TEAM_SUBJECT.search(sent) else -1


DETECTORS: List[Tuple[str, Callable[[str], int]]] = [
    ("lexical", d_lexical),          # index 0 — the one we care about
    ("referential", d_referential),
    ("subject", d_subject),
]


# ── the estimator ─────────────────────────────────────────────────────────────
def _agreement_moment(a: Sequence[int], b: Sequence[int]) -> float:
    """G = 2*P(agree) - 1 = E[a*b] for ±1 vectors."""
    return sum(x * y for x, y in zip(a, b)) / len(a)


def estimate(preds: Sequence[Sequence[int]]) -> Optional[Dict]:
    """preds[i] = ±1 predictions of detector i over the same unlabeled pool.

    Returns per-detector accuracy + precision estimates and the class prior, or
    None when the moments are degenerate (radicand <= 0 => detectors too weak or
    anti-correlated to identify — an honest 'can't estimate', not a silent 0)."""
    n = len(preds)
    if n != 3:
        raise ValueError("method of moments here is the 3-detector closed form")
    g = {(i, j): _agreement_moment(preds[i], preds[j])
         for i in range(3) for j in range(3) if i < j}
    g[(1, 0)] = g[(0, 1)]; g[(2, 0)] = g[(0, 2)]; g[(2, 1)] = g[(1, 2)]

    out: Dict[str, Dict] = {}
    psi: List[float] = []
    for i in range(3):
        j, k = [x for x in range(3) if x != i]
        denom = g[(j, k)]
        if denom == 0:
            return None
        radicand = g[(i, j)] * g[(i, k)] / denom
        if radicand <= 0:
            return None
        psi.append(math.sqrt(radicand))

    priors: List[float] = []
    for i in range(3):
        acc = (1 + psi[i]) / 2
        r = (sum(1 for v in preds[i] if v == 1)) / len(preds[i])  # observed pos rate
        span = 2 * acc - 1
        if span > 1e-9:
            priors.append(max(0.0, min(1.0, (r - (1 - acc)) / span)))
    p = sum(priors) / len(priors) if priors else float("nan")

    for i, (name, _) in enumerate(DETECTORS):
        acc = (1 + psi[i]) / 2
        num = p * acc
        den = p * acc + (1 - p) * (1 - acc)
        out[name] = {
            "accuracy": round(acc, 3),
            "precision": round(num / den, 3) if den > 0 else float("nan"),
        }
    return {"class_prior": round(p, 3), "detectors": out}


# ── real-data probe + ruff ground-truth validation ────────────────────────────
_ROOT = Path(__file__).resolve().parents[3]
_HOLDOUT = _ROOT / "evals" / "conversation_precision_holdout.json"


def _pool_preds(chunks) -> List[List[int]]:
    sents = [s for ch in chunks for s in candidate_sentences(ch.text)]
    return [[fn(s) for s in sents] for _, fn in DETECTORS], sents  # type: ignore[return-value]


def _ruff_truth() -> Optional[Dict[str, float]]:
    """True filter precision/accuracy on the UNBIASED 24-span sample split — the
    ground truth the unlabeled estimate is checked against."""
    if not _HOLDOUT.exists():
        return None
    rows = [r for r in json.loads(_HOLDOUT.read_text(encoding="utf-8"))
            if r.get("split") == "sample"]
    if not rows:
        return None
    kept = [(r["label"], d_lexical(r["span"]) == 1) for r in rows]
    keeps = [lab for lab, k in kept if k]
    prec = sum(keeps) / len(keeps) if keeps else float("nan")
    acc = sum(1 for lab, k in kept if k == (lab == 1)) / len(kept)
    return {"precision": round(prec, 3), "accuracy": round(acc, 3), "n": len(rows)}


def probe_repo(cache_dir: Path, repo: str, workspace: str = "ws") -> Dict:
    """Estimate the filter's precision on a repo from agreement alone (no labels)."""
    from praxis.connectors.github_threads import ingest
    _, chunks = ingest(cache_dir, workspace, repo)
    preds, sents = _pool_preds(chunks)
    est = estimate(preds)
    return {"repo": repo, "pool_size": len(sents), "estimate": est}


def probe() -> Dict:
    """Run the estimator on ruff (validate vs gold) and flask (the real unlabeled
    target). Prints a comparison table. Returns the structured result."""
    ruff_cache = _ROOT / "data" / "cache" / "ruff"
    flask_cache = _ROOT / "data" / "cache" / "flask"
    result: Dict = {"ruff_gold": _ruff_truth()}
    if ruff_cache.exists():
        result["ruff_estimate"] = probe_repo(ruff_cache, "astral-sh/ruff")
    if flask_cache.exists():
        result["flask_estimate"] = probe_repo(flask_cache, "pallets/flask")

    print("\n=== agreement-based precision estimate (no labels) ===")
    gold = result.get("ruff_gold")
    if gold:
        print(f"ruff filter TRUTH (24-span gold): precision={gold['precision']} accuracy={gold['accuracy']}")
    for key, repo in (("ruff_estimate", "ruff"), ("flask_estimate", "flask")):
        r = result.get(key)
        if not r:
            continue
        est = r["estimate"]
        if est is None:
            print(f"{repo}: estimate DEGENERATE (detectors too correlated/weak) — pool={r['pool_size']}")
            continue
        lex = est["detectors"]["lexical"]
        print(f"{repo}: pool={r['pool_size']} prior={est['class_prior']} "
              f"filter est precision={lex['precision']} accuracy={lex['accuracy']}")
    return result


if __name__ == "__main__":
    probe()
