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
HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_holdout.json"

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
def test_holdout_spans_are_real_faithful_candidates():
    """Every holdout span is (a) a genuine deterministic candidate and (b) a
    verbatim substring of its cited turn. If this breaks, the extractor drifted
    from the labeled data and the precision numbers below are meaningless."""
    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    by_url = _turns_by_url(chunks)
    for e in _load_holdout():
        ch = _match_turn(e, by_url)
        assert ch is not None, f"no turn contains span for {e['url']}"
        assert e["span"] in ch.text, "faithfulness: span not verbatim in turn"
        assert e["span"] in _extract_spans(ch.text), \
            f"holdout span is not a deterministic candidate anymore: {e['span'][:60]!r}"


@pytest.mark.skipif(not RUFF_CACHE.exists(), reason="ruff cache not fetched")
def test_before_precision_baseline():
    """Deterministic tier emits ALL candidates -> precision = real / total, on the
    unbiased sample split only (the recall split would inflate the base rate).
    Pinned so a change in extractor precision is a visible, intentional delta."""
    sample = [e for e in _load_holdout() if e["split"] == "sample"]
    before = sum(e["label"] for e in sample) / len(sample)
    assert abs(before - BEFORE_PRECISION_BASELINE) < 1e-9, (
        f"before-precision moved to {before:.3f}; re-baseline intentionally")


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
