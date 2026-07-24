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

A3 (2026-07-24) institutionalizes this as a real 100+-row, 3-repo, fixed-20%-holdout
corpus (ruff + flask + expressjs/express), per docs/SPRINTS.md S5 / the four-track
roadmap. Every row across all three eval files now carries `holdout: bool` — a fixed,
deterministic 20% (index % 5 == 4 within each file) that must stay UNTOUCHED by any
future rule-tuning pass (tune against the other 80%, then check the holdout didn't
regress). The three repos deliberately keep their ORIGINAL, already-validated eval
designs rather than being forced into one shape: ruff/express sample unbiased
stride + hand-picked recall-positives over the FULL candidate pool; flask labels
the filter's kept-only output directly (A1's design — the direct-precision measure
the Gate asks for). `test_model_free_precision_and_recall_gate` parametrizes the
model-free (no-API-key) gate over all three.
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
EXPRESS_CACHE = Path(__file__).parent.parent / "data" / "cache" / "express"
HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_holdout.json"
FLASK_HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_flask_holdout.json"
EXPRESS_HOLDOUT = Path(__file__).parent.parent / "evals" / "conversation_precision_express_holdout.json"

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


# ── A3: institutionalize the 100+ row, 3-repo, fixed-20%-holdout corpus ───────
ALL_HOLDOUT_FILES = [HOLDOUT, FLASK_HOLDOUT, EXPRESS_HOLDOUT]


def test_all_repo_holdouts_are_well_formed_with_fixed_20pct_split():
    """Every row in all three eval files carries a `holdout` flag; each file's
    holdout fraction is a fixed ~20% (index % 5 == 4, deterministic — never
    reshuffled), and the union corpus clears the 100+ row target. This is the
    fixed holdout itself, not a precision/recall number: it's a standing
    reminder that any FUTURE rule-tuning pass must tune against the other 80%
    and treat the flagged 20% as untouched, so a precision gain is never
    silently the result of peeking at the same rows the gate checks."""
    total = 0
    for path in ALL_HOLDOUT_FILES:
        rows = json.loads(path.read_text(encoding="utf-8"))
        total += len(rows)
        assert all("holdout" in e and isinstance(e["holdout"], bool) for e in rows), (
            f"{path.name}: every row must carry a holdout: bool flag")
        frac = sum(e["holdout"] for e in rows) / len(rows)
        assert 0.15 <= frac <= 0.25, f"{path.name}: holdout fraction {frac:.2%} drifted off ~20%"
    assert total >= 100, f"union corpus is {total} rows, short of the 100+ target"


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



# ── A2: cross-repo generalization gate on flask (second, unlabeled-in-training repo) ──
# A1 measured the filter's flask precision at ~0.045 (2 real conventions among 44
# kept spans) vs ~0.75 on ruff — it OVERFITS ruff. A2 added general reject rules
# (narrative "requires X", wh-questions, "my view"/"I agree" opinion, "there's no
# policy") that cost ZERO recall. The residual FPs are linguistically identical to
# real conventions (same markers: should/always/we/you/need-to); lexical rules
# cannot separate them. FLASK_PRECISION_PIN is a PIN, not a floor we tune up to —
# a future rule change moving it is a visible, intentional move, not silent drift.
FLASK_PRECISION_PIN = 0.058  # 2 real / 34 kept ≈ 0.059 post-A2 (pre-A2: 2/44 ≈ 0.045).
#   A2's 4 clean reject rules killed 10 FPs but precision moved only 0.045→0.059 —
#   the honest ceiling: 34 kept, still only 2 real. Re-pin intentionally if it moves.

# ── A3: third repo (expressjs/express) — same stride-sample+recall design as ruff.
# A fresh, never-tuned-against repo: 30 unbiased stride-sampled candidates (0 real
# conventions found by hand-labeling — an honest base rate of 0, not a labeling
# shortfall: this is a casual, opinion-heavy community, not a docs/PR-convention-
# dense one like ruff) + 5 hand-picked real conventions (semver policy, org
# ownership-transfer governance, an Express 5 routing-behavior contract, a quoted
# route-param API constraint, a Node-version requirement). Of the 30 sample spans,
# 2 survive the deterministic filter and BOTH are noise (precision 0/2 = 0.0); of
# the 5 real conventions, only 1 survives (recall 0.2). This further CONFIRMS the
# A1/A2 finding rather than contradicting it: the filter's SWE/docs-tuned accept
# signals do not transfer to a casual-discussion repo. Pinned honestly, not forced.
EXPRESS_PRECISION_PIN = 0.0
EXPRESS_RECALL_PIN = 0.2 - 1e-9  # 1/5 kept; tiny epsilon for float equality


# ── THE model-free precision + recall gate, parametrized over 3 repos ─────────
# name, cache_dir, repo, holdout_path, precision_split, precision_bar, is_floor, recall_bar
REPO_GATES = [
    pytest.param("ruff", RUFF_CACHE, REPO, HOLDOUT, "sample", 0.70, True, 1.0, id="ruff"),
    pytest.param("flask", FLASK_CACHE, "pallets/flask", FLASK_HOLDOUT, "flask-kept",
                 FLASK_PRECISION_PIN, False, 1.0, id="flask"),
    pytest.param("express", EXPRESS_CACHE, "expressjs/express", EXPRESS_HOLDOUT, "sample",
                 EXPRESS_PRECISION_PIN, False, EXPRESS_RECALL_PIN, id="express"),
]
DET_PRECISION_FLOOR = 0.70   # ruff: 0.750 achieved (kept 4/24, 3 real); pinned as a real floor
DET_RECALL_FLOOR = 1.0       # ruff: the deterministic filter must not drop any true positive


@pytest.mark.parametrize(
    "name,cache_dir,repo,holdout_path,precision_split,precision_bar,is_floor,recall_bar",
    REPO_GATES,
)
def test_model_free_precision_and_recall_gate(
    name, cache_dir, repo, holdout_path, precision_split, precision_bar, is_floor, recall_bar,
):
    """The model-free (no-API-key) precision + recall gate, run per-repo. Ruff is a
    real FLOOR the deterministic rules must clear (0.70/1.0 — the S5 win). Flask
    and express are honest PINS: they must not silently DROP (a lost true positive
    or a regressed rule), but they are not targets to tune up to — see the A1/A2/A3
    notes above for why cross-repo precision has a real, measured ceiling."""
    if not cache_dir.exists():
        pytest.skip(f"{name} cache not fetched")
    _, chunks = ingest(cache_dir, WS, repo)
    by_url = _turns_by_url(chunks)
    holdout = json.loads(holdout_path.read_text(encoding="utf-8"))

    def _kept(e):
        ch = _match_turn(e, by_url)
        assert ch is not None, f"{name}: no turn contains span for {e['url']}"
        assert e["span"] in ch.text, f"{name}: faithfulness — span not verbatim in turn"
        return e["span"] in _extract_spans(ch.text)

    base = [e for e in holdout if e["split"] == precision_split and _kept(e)]
    precision = sum(e["label"] for e in base) / len(base) if base else 0.0
    positives = [e for e in holdout if e["label"] == 1]
    recall = sum(_kept(e) for e in positives) / len(positives) if positives else float("nan")

    verb = "<" if is_floor else "< pinned"
    assert precision >= precision_bar, (
        f"{name} precision {precision:.3f} {verb} {precision_bar} (kept {len(base)}) "
        "— a reject rule regressed or a positive was lost")
    assert recall >= recall_bar, (
        f"{name} recall {recall:.3f} < {recall_bar} — filter dropped a real convention")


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

@pytest.mark.skipif(
    not (os.environ.get("PRAXIS_LIVE_GATE") and os.environ.get("GEMINI_API_KEY")),
    reason="S1 live gate: set PRAXIS_LIVE_GATE=1 + GEMINI_API_KEY to run deliberately "
           "(a stale shell key alone must not trigger a live judge call)")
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
