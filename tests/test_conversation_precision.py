"""S1 precision eval — the holdout that gauges the LLM judge's keep/drop quality.

The deterministic tier (conversation.py) has good recall but poor precision: on an
unbiased 24-span sample of the 342 ruff candidates, only 3 are real conventions
(before-precision = 0.125). S1 repoints the Gemini backup to *judge* these
candidates. This eval measures precision BEFORE (deterministic emits all) and,
when a GEMINI_API_KEY is present, AFTER the judge.

Two splits in evals/conversation_precision_holdout.json:
  split="sample"  the unbiased stride sample (24) — measures the true base rate,
                  so PRECISION is computed here only. Mixing hand-picked positives
                  in would inflate the base rate and weaken the precision gate.
  split="recall"  6 extra hand-picked real conventions (after a strict re-audit
                  dropped 6 earlier picks that were feature-requests / one-off
                  decisions, not standing conventions) — enrich the positive class
                  so RECALL (over all 9 label==1 spans) is stable. Recall is
                  base-rate-insensitive, so enrichment is the right tool for it.

Rubric for the labels:
  label=1  a standing, actionable rule/policy/decision about how the team does
           engineering work (a convention worth certifying into a skill).
  label=0  discussion-shaped noise: opinion, speculation, one-off status, CI
           diagnostic output, quoted code, or generic tooling how-to.

Faithfulness (ADR-0001) still holds for every span by construction; asserted here
against the real ruff turns, not fixtures.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from praxis.compiler.providers.conversation import ConversationCompiler, _extract_spans
from praxis.connectors.github_threads import ingest

WS = "ws"
REPO = "astral-sh/ruff"
RUFF_CACHE = Path(__file__).parent.parent / "data" / "cache" / "ruff"
FLASK_CACHE = Path(__file__).parent.parent / "data" / "cache" / "flask"
HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_holdout.json"
FLASK_HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_flask_holdout.json"

BEFORE_PRECISION_BASELINE = 0.125  # 3 real / 24 candidates — regression guard


def _load_holdout():
    return json.loads(HOLDOUT.read_text(encoding="utf-8"))


def _turns_by_url(chunks):
    by_url = {}
    for ch in chunks:
        by_url.setdefault(ch.metadata.get("url", ""), []).append(ch)
    return by_url


def _match_turn(entry, by_url):
    """The chunk whose permalink + text contains this span. None if not found."""
    for ch in by_url.get(entry["url"], []):
        if entry["span"] in ch.text:
            return ch
    return None


def test_holdout_is_well_formed():
    holdout = _load_holdout()
    assert all(e["label"] in (0, 1) for e in holdout)
    assert all(e["split"] in ("sample", "recall") for e in holdout)
    sample = [e for e in holdout if e["split"] == "sample"]
    recall = [e for e in holdout if e["split"] == "recall"]
    assert len(sample) >= 20, "precision sample: gate asks for ~20 labeled spans"
    assert {e["label"] for e in sample} == {0, 1}, "sample needs both classes for precision"
    assert recall and all(e["label"] == 1 for e in recall), "recall split is positives-only"


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_holdout_spans_are_verbatim_and_positives_survive():
    """Every holdout span is a verbatim substring of its cited turn (faithfulness),
    and every REAL convention (label==1) is still a deterministic candidate — the
    deterministic precision filter must never drop a true positive (recall 1.0)."""
    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    by_url = _turns_by_url(chunks)
    for e in _load_holdout():
        ch = _match_turn(e, by_url)
        assert ch is not None, f"no turn contains span for {e['url']}"
        assert e["span"] in ch.text, "faithfulness: span not verbatim in turn"
        if e["label"] == 1:
            assert e["span"] in _extract_spans(ch.text), \
                f"deterministic filter dropped a REAL convention: {e['span'][:60]!r}"


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_base_rate_pinned():
    """The unbiased sample's label base rate (real / total) — the noisy input the
    deterministic filter lifts precision up FROM. Pinned so a change is a visible,
    intentional re-label, not silent eval drift."""
    sample = [e for e in _load_holdout() if e["split"] == "sample"]
    base_rate = sum(e["label"] for e in sample) / len(sample)
    assert abs(base_rate - BEFORE_PRECISION_BASELINE) < 1e-9, (
        f"base rate moved to {base_rate:.3f}; re-baseline intentionally")


# ── THE model-free precision gate: rules, not a model, lift precision ─────────
DET_PRECISION_FLOOR = 0.70   # 0.750 achieved (kept 4/24, 3 real) after personal-intent reject + markdown-strip; pinned as a floor
DET_RECALL_FLOOR = 1.0       # the deterministic filter must not drop any true positive


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_deterministic_precision_gate():
    """The re-scoped S5 win (model-independent): the DETERMINISTIC extractor's own
    reject rules lift precision on the unbiased sample from the 0.125 base rate to
    >= 0.70 while keeping recall at 1.0 over all 9 real conventions. Runs in CI with
    NO API key — this is the whole point: a precision gate that never depends on a
    model. (The LLM judge below can push precision higher still, but the product no
    longer NEEDS it to be usable.) In-sample on the ruff holdout; faithfulness on a
    second repo (flask) is the generalization check in test_conversation_faithfulness."""
    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    by_url = _turns_by_url(chunks)
    holdout = _load_holdout()

    def _kept(e):
        ch = _match_turn(e, by_url)
        assert ch is not None
        return e["span"] in _extract_spans(ch.text)

    sample_kept = [e for e in holdout if e["split"] == "sample" and _kept(e)]
    precision = sum(e["label"] for e in sample_kept) / len(sample_kept) if sample_kept else 0.0
    positives = [e for e in holdout if e["label"] == 1]
    recall = sum(_kept(e) for e in positives) / len(positives)

    assert precision >= DET_PRECISION_FLOOR, (
        f"deterministic precision {precision:.3f} < {DET_PRECISION_FLOOR} "
        f"(kept {len(sample_kept)}/24) — a reject rule regressed")
    assert recall >= DET_RECALL_FLOOR, (
        f"deterministic recall {recall:.3f} < {DET_RECALL_FLOOR} — filter dropped a real convention")


# ── A2: cross-repo generalization gate on flask (second, unlabeled-in-training repo) ──
# A1 measured the filter's flask precision at ~0.045 (2 real conventions among 44
# kept spans) vs ~0.75 on ruff — it OVERFITS ruff. A2 added general reject rules
# (narrative "requires X", wh-questions, "my view"/"I agree" opinion, "there's no
# policy") that cost ZERO recall. This gate is the honest regression guard: the two
# real flask conventions MUST survive (recall 1.0), and we PIN the achieved flask
# precision so a future rule change is a visible, intentional move — NOT a floor we
# tune up to. The residual FPs are linguistically identical to real conventions
# (same markers: should/always/we/you/need-to); lexical rules cannot separate them.
# Lifting flask precision to a useful bar needs A3's correlation-aware LabelModel,
# recorded under Blocked. Do NOT tune rules to this holdout.
FLASK_PRECISION_PIN = 0.058  # 2 real / 34 kept ≈ 0.059 post-A2 (pre-A2: 2/44 ≈ 0.045).
#   A2's 4 clean reject rules killed 10 FPs but precision moved only 0.045→0.059 —
#   the honest ceiling: 34 kept, still only 2 real. Re-pin intentionally if it moves.


@pytest.mark.skipif(not FLASK_CACHE.exists(), reason="flask cache not fetched")
def test_flask_generalization_recall_and_precision_pin():
    from praxis.connectors.github_threads import ingest as _ingest
    _, chunks = _ingest(FLASK_CACHE, WS, "pallets/flask")
    by_url = _turns_by_url(chunks)
    holdout = json.loads(FLASK_HOLDOUT.read_text(encoding="utf-8"))

    def _kept(e):
        for ch in by_url.get(e["url"], []):
            if e["span"] in ch.text:
                return e["span"] in _extract_spans(ch.text)
        return None

    resolved = [(e, _kept(e)) for e in holdout]
    assert all(k is not None for e, k in resolved), "a flask holdout span no longer matches its turn"

    positives = [e for e in holdout if e["label"] == 1]
    recall = sum(_kept(e) for e in positives) / len(positives)
    assert recall >= 1.0, (
        f"A2 reject rule dropped a real flask convention: recall {recall:.3f} < 1.0")

    kept = [e for e, k in resolved if k]
    precision = sum(e["label"] for e in kept) / len(kept) if kept else 0.0
    # Honest pin, not a floor: precision must not silently DROP below the recorded
    # baseline (would mean a positive was lost); it may rise as clean rules kill FPs.
    assert precision >= FLASK_PRECISION_PIN, (
        f"flask precision {precision:.3f} < pinned {FLASK_PRECISION_PIN} — a positive was lost")


# ── judge keep/drop logic — offline, no API key (fake judge via monkeypatch) ──

def test_judge_filters_and_stays_faithful(monkeypatch):
    """With the judge ON but the LLM stubbed, only judge-kept spans survive and
    each remains a verbatim substring of the turn (faithfulness by construction)."""
    import praxis.compiler.providers.conversation as conv
    import praxis.compiler.providers.llm_extract as llm

    turn = ("We always cut the release from main after CI is green. "
            "I think the parser is neat. We never merge with a red build.")
    monkeypatch.setattr(conv, "_LLM_JUDGE", True)
    # fake judge: keep only spans that mention 'release', drop the rest
    monkeypatch.setattr(
        llm, "judge_spans",
        lambda spans, t, **k: [s for s in spans if "release" in s.lower()],
    )
    from tests.test_conversation_faithfulness import _chunk
    _, claims, _ = conv.ConversationCompiler().compile_chunk(_chunk(turn), WS)

    assert claims, "judge kept the release convention"
    assert all("release" in c.object.lower() for c in claims), "dropped non-kept spans"
    assert all(c.object in turn for c in claims), "kept spans stay verbatim"
    assert all(c.metadata["extractor"] == "conversation-judged" for c in claims)


def test_judge_can_empty_a_turn_without_backup(monkeypatch):
    """If the judge drops everything, the turn yields no claims — the backup tier
    must NOT re-add what the judge deliberately dropped."""
    import praxis.compiler.providers.conversation as conv
    import praxis.compiler.providers.llm_extract as llm

    monkeypatch.setattr(conv, "_LLM_JUDGE", True)
    monkeypatch.setattr(conv, "_LLM_BACKUP", True)
    monkeypatch.setattr(llm, "judge_spans", lambda spans, t, **k: [])
    from tests.test_conversation_faithfulness import _chunk
    _, claims, _ = conv.ConversationCompiler().compile_chunk(
        _chunk("We always cut the release from main after CI is green."), WS)
    assert claims == []


def test_judge_spans_no_key_is_noop():
    """No key -> judge is a no-op (recall-safe); strict -> it raises instead."""
    from praxis.compiler.providers.llm_extract import judge_spans
    spans = ["We never merge with a red build."]
    assert judge_spans(spans, spans[0], api_key=None) == spans
    with pytest.raises(RuntimeError):
        judge_spans(spans, spans[0], api_key=None, strict=True)


# ── live after-precision gate — only with a real key ──────────────────────────

@pytest.mark.skipif(not os.environ.get("GEMINI_API_KEY"),
                    reason="S1 live gate: needs GEMINI_API_KEY (see SHARED_TASK_NOTES Blocked)")
@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_after_precision_gate():
    """THE S1 gate: the judge lifts precision (on the unbiased sample) to >= 0.8
    while recall (over all 9 real conventions) does not collapse. Each span is
    judged once with strict=True so an API error never counts as a keep. Runs only
    when a key is present; otherwise skipped.

    Accepted 2026-07-22 (gemini-flash-lite-latest): precision 1.000, recall 0.778
    (7/9). Precision is the hard gate (>=0.8). For recall, the SPRINTS gate says
    only "not collapsing"; the gate owner accepted 0.778 as satisfying that, so the
    RECALL_FLOOR here is a regression guard (0.6), NOT the target. The 0.8 recall
    target is deferred to S5 (a more capable judge — paid Gemini / local Ollama —
    plus a train/holdout split); the two remaining misses are lite dropping
    standing rules phrased as changelog/help text. See SHARED_TASK_NOTES + S5."""
    from praxis.compiler.providers.llm_extract import judge_spans

    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    by_url = _turns_by_url(chunks)
    holdout = _load_holdout()

    kept = {}  # (url, span) -> bool, judged once
    for e in holdout:
        ch = _match_turn(e, by_url)
        assert ch is not None
        kept[(e["url"], e["span"])] = bool(judge_spans([e["span"]], ch.text, strict=True))

    def _keep(e):
        return kept[(e["url"], e["span"])]

    # precision: on the unbiased sample only (true base rate)
    sample_kept = [e for e in holdout if e["split"] == "sample" and _keep(e)]
    precision = (sum(e["label"] for e in sample_kept) / len(sample_kept)
                 if sample_kept else 0.0)
    # recall: over every labeled real convention (both splits)
    positives = [e for e in holdout if e["label"] == 1]
    recall = sum(_keep(e) for e in positives) / len(positives)

    RECALL_FLOOR = 0.6  # not-collapsing guard; 0.8 target deferred to S5 (see docstring)
    assert precision >= 0.8, f"after-precision {precision:.3f} < 0.8 (kept {len(sample_kept)})"
    assert recall >= RECALL_FLOOR, (
        f"recall collapsed to {recall:.3f} < {RECALL_FLOOR} "
        f"({sum(_keep(e) for e in positives)}/{len(positives)})")
