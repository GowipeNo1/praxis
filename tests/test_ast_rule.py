"""ADR-0017 — one structural rule class, measured in-sample and held-out.

The rule: a def added to library code carries type annotations on every parameter
(excluding a leading self/cls) and on its return. Not an ADR-0001 claim — there is
no verbatim string to cite; it is a property of code shape.

Floors below are the measured values, pinned as regression floors. Whether they
clear ADR-0017's bar (comparable to the extraction judge's precision 1.000 /
recall 0.778) is recorded in docs/SPRINTS.md, not decided here.
"""

import json
from pathlib import Path

import pytest

from praxis.compiler.ast_rule import check_definition

EVAL = Path(__file__).resolve().parents[1] / "evals" / "ast_typehint_convention.json"

# measured 2026-07-31, pinned as floors. Held-out precision 0.700 does NOT clear
# ADR-0017's bar (extraction judge: precision 1.000) — the probe's result is that
# the approach does not generalize, and these floors pin that result honestly
# rather than hiding it.
FLOORS = {
    "in_sample": {"precision": 1.000, "recall": 1.000},
    "held_out": {"precision": 0.700, "recall": 0.875},
}


@pytest.fixture(scope="module")
def evalset():
    return json.loads(EVAL.read_text(encoding="utf-8"))


def _score(items, threshold=None):
    tp = fp = tn = fn = 0
    for item in items:
        kwargs = {} if threshold is None else {"threshold": threshold}
        flagged = check_definition(
            item["source"],
            nested=item["nested"],
            file_defs_total=item["file_defs_total"],
            file_defs_fully_annotated=item["file_defs_fully_annotated"],
            **kwargs,
        )
        truth = item["label_violates"]
        if flagged and truth:
            tp += 1
        elif flagged and not truth:
            fp += 1
        elif not flagged and truth:
            fn += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "precision": precision, "recall": recall}


def test_the_labeled_sample_is_the_shape_the_gate_requires(evalset):
    """Clause 1: real diffs, both classes present, both splits, every label reasoned."""
    items = evalset["items"]
    assert len(items) == 100
    for split in ("in_sample", "held_out"):
        rows = [i for i in items if i["split"] == split]
        assert len(rows) == 50
        assert any(i["label_violates"] for i in rows)
        assert any(not i["label_violates"] for i in rows)
        assert all(i["label_reason"] in evalset["label_rationales"] for i in rows)
        assert all(i["commit"] and i["path"] and i["source"] for i in rows)


@pytest.mark.parametrize("split", ["in_sample", "held_out"])
def test_precision_and_recall_hold_their_floors(evalset, split):
    """Clause 2: measured on both splits; the held-out repo was never tuned against."""
    rows = [i for i in evalset["items"] if i["split"] == split]
    got = _score(rows)
    assert got["precision"] >= FLOORS[split]["precision"], (split, got)
    assert got["recall"] >= FLOORS[split]["recall"], (split, got)


def test_no_threshold_satisfies_both_repos_at_the_judge_tier_bar(evalset):
    """The negative result itself, pinned.

    The checker's one free parameter is the adherence at which a file is taken to
    have the convention. There is no value of it that reaches the extraction
    judge's precision 1.000 / recall 0.778 on BOTH splits: raising it to buy
    held-out precision costs in-sample recall, because praxis holds a
    low-adherence file (a gateway full of stdlib overrides) to the convention
    while flask does not hold a similarly low-adherence file (cli.py, mid
    type-hint migration) to it.
    """
    rows = {s: [i for i in evalset["items"] if i["split"] == s]
            for s in ("in_sample", "held_out")}
    best = None
    for step in range(0, 101, 5):
        threshold = step / 100
        scored = {s: _score(r, threshold) for s, r in rows.items()}
        if all(v["precision"] >= 1.0 and v["recall"] >= 0.778 for v in scored.values()):
            best = (threshold, scored)
    assert best is None, f"a threshold now clears both splits: {best}"


def test_a_convention_that_does_not_exist_in_the_file_is_not_enforced():
    """The convention is inferred from the corpus, not hardcoded: an untyped file
    (flask before it adopted type hints, or any test module) yields no finding."""
    src = "def find_best_app(module):\n    return None\n"
    assert check_definition(src, nested=False, file_defs_total=34,
                            file_defs_fully_annotated=3) is False
    assert check_definition(src, nested=False, file_defs_total=34,
                            file_defs_fully_annotated=33) is True


def test_a_fully_annotated_definition_is_never_flagged():
    src = "def f(a: int, *, b: str = 'x') -> bool:\n    return True\n"
    assert check_definition(src, nested=False, file_defs_total=10,
                            file_defs_fully_annotated=10) is False
