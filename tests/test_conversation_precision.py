"""S1 precision eval — the holdout that gauges the LLM judge's keep/drop quality.

The deterministic tier (conversation.py) has good recall but poor precision: on an
unbiased 24-span sample of the 342 ruff candidates, only 3 are real conventions
(before-precision = 0.125). S1 repoints the Gemini backup to *judge* these
candidates. This eval measures precision BEFORE (deterministic emits all) and,
when a GEMINI_API_KEY is present, AFTER the judge.

Rubric for the labels in evals/conversation_precision_holdout.json:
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
    assert len(holdout) >= 20, "gate asks for ~20 labeled spans"
    assert all(e["label"] in (0, 1) for e in holdout)
    assert {e["label"] for e in holdout} == {0, 1}, "need both classes to measure precision"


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
    """Deterministic tier emits ALL candidates -> precision = real / total.
    Pinned so a change in extractor precision is a visible, intentional delta."""
    holdout = _load_holdout()
    real = sum(e["label"] for e in holdout)
    before = real / len(holdout)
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
    """THE S1 gate: the judge lifts holdout precision to >= 0.8 without collapsing
    recall on the real conventions. strict=True so an API error never counts as a
    keep. Runs only when a key is present; otherwise skipped and recorded Blocked."""
    from praxis.compiler.providers.llm_extract import judge_spans

    _, chunks = ingest(RUFF_CACHE, WS, REPO)
    by_url = _turns_by_url(chunks)
    holdout = _load_holdout()

    kept_real = kept_total = total_real = 0
    for e in holdout:
        ch = _match_turn(e, by_url)
        assert ch is not None
        total_real += e["label"]
        kept = judge_spans([e["span"]], ch.text, strict=True)
        if kept:
            kept_total += 1
            kept_real += e["label"]

    precision = kept_real / kept_total if kept_total else 0.0
    recall = kept_real / total_real if total_real else 0.0
    assert precision >= 0.8, f"after-precision {precision:.3f} < 0.8 (kept {kept_total})"
    assert recall >= 0.66, f"recall collapsed to {recall:.3f} (kept {kept_real}/{total_real})"
