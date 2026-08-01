"""S-ICP1 — the onboarding corpus-shape pre-check (ADR-0025 §3).

PRE-REGISTRATION. Everything below the horizontal rule was written and committed
to before the candidate signal was computed on any corpus even once. The standing
anti-eval-gaming rule says a mechanism must be justifiable without reference to the
three labeled corpora; selecting a winner from several candidates *after* seeing
three data points would be tuning by selection, so exactly one signal is
pre-registered and whatever it measures is the result.

────────────────────────────────────────────────────────────────────────────────

THE CANDIDATE SIGNAL: normative-rationale density.

    The fraction of authored turns in a corpus that contain at least one sentence
    carrying BOTH a deontic marker AND a rationale connective.

Justification, from the definition of the register and not from the corpora.
ADR-0025 fixed the ICP as corpora whose governance knowledge is written as
*structured normative rationale* — the ADR/RFC shape: context, decision,
consequence. That shape is a standing rule joined to the reason for it. A rule
with no reason is a bare assertion; a reason with no rule is narration. Both
ingredients occur separately and abundantly in casual discussion, which is
precisely why span-level lexical rules cannot separate the two registers (S-R11,
A2: the residual false positives are linguistically identical to real
conventions). The *conjunction*, within a single sentence, is a different axis
from anything the extractor scores: `providers/conversation.py` scores marker
words, process verbs and team subjects, and imposes no rationale requirement
anywhere. So this is a new measurement, not the failed filter re-run at corpus
scale.

Observable before extraction runs: yes. It reads ingested chunk text only — no
claims, no judge, no LLM, no network.

Already-falsified alternative, not re-proposed: "does the repo have a `docs/`
directory" passes all three corpora and predicts nothing (ADR-0025).

THE GATE THIS FILE ENFORCES (docs/SPRINTS.md S-ICP1):
  1. the signal is specified, justified corpus-independently, baselined RED  — this docstring + RED run
  2. it ranks ruff above flask and express                                   — test_ranks_*
  3. onboarding warns, it does not refuse                                    — test_warns_*
  4. no separation figure is quoted as an accuracy; three points is a
     hypothesis, not a proven predictor                                      — test_material_*

VALIDATION SET, stated in full so nothing is a silent cap: the three cached
corpora in `data/cache/` — every thread of each, nothing sampled and nothing
dropped. ruff 40 threads, express 40, flask 8. The flask cache is a fifth the
size of the other two; that asymmetry is a real limit on this evidence and is
recorded rather than smoothed over.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from praxis.connectors import github_threads
from praxis.eval.corpus_shape import assess, render

_CACHE = Path(__file__).parent.parent / "data" / "cache"
_REPOS = {
    "ruff": "astral-sh/ruff",
    "flask": "pallets/flask",
    "express": "expressjs/express",
}


def _score(name: str) -> float:
    """Density over every cached thread of one corpus. No sampling."""
    cache = _CACHE / name
    if not (cache / "threads").exists():
        pytest.skip(f"corpus cache {cache} not present")
    _, chunks = github_threads.ingest(cache, "ws", _REPOS[name])
    return assess(chunks).density


# ── Gate clause 2 — the ranking, which is the whole probe ─────────────────────

def test_ranks_ruff_above_flask() -> None:
    ruff, flask = _score("ruff"), _score("flask")
    assert ruff > flask, f"ruff {ruff:.4f} !> flask {flask:.4f}"


def test_ranks_ruff_above_express() -> None:
    ruff, express = _score("ruff"), _score("express")
    assert ruff > express, f"ruff {ruff:.4f} !> express {express:.4f}"


# ── The coupling rule itself: rule AND reason, not either alone ───────────────

def test_rule_with_reason_counts() -> None:
    assert assess(["We always squash before merging, because the history stays bisectable."]).coupled == 1


def test_rule_without_reason_does_not_count() -> None:
    assert assess(["We always squash before merging."]).coupled == 0


def test_reason_without_rule_does_not_count() -> None:
    assert assess(["The build broke because the lockfile was stale."]).coupled == 0


def test_rule_and_reason_in_different_sentences_do_not_count() -> None:
    """Sentence-scoped on purpose: adjacency is not justification."""
    text = "We always squash before merging. The release broke because CI was red."
    assert assess([text]).coupled == 0


# ── The limit that came with the result, pinned so it cannot be overclaimed ───

def test_signal_does_not_order_the_out_of_region_corpora_by_precision() -> None:
    """express measured 0.0 extraction precision and flask 0.058, yet express
    scores HIGHER on this signal. The gate asks for in-ICP above out-of-ICP, which
    holds; it does not ask for — and this does not deliver — a ranking that tracks
    precision. Density is not a proxy for precision. If this ever flips, read this
    docstring before claiming the signal got better."""
    assert _score("express") > _score("flask")


# ── Gate clause 3 — warn, never refuse (ADR-0025 §4) ──────────────────────────

def test_assessment_of_an_out_of_region_corpus_warns() -> None:
    a = assess(["The build broke because the lockfile was stale."] * 10)
    assert not a.in_measured_good_region
    assert "warn" in render(a).lower()


def test_precheck_exits_zero_on_an_out_of_region_corpus(tmp_path: Path) -> None:
    """A partner may knowingly proceed. A non-zero exit would be a refusal."""
    from praxis.app import app

    cache = tmp_path / "threads"
    cache.mkdir(parents=True)
    (tmp_path / "threads" / "1.json").write_text(
        '{"issue": {"number": 1, "title": "t", "html_url": "https://x/1",'
        ' "user": {"login": "u"}, "created_at": "", "state": "open",'
        ' "body": "The build broke because the lockfile was stale."}, "comments": []}',
        encoding="utf-8",
    )
    result = CliRunner().invoke(app, ["precheck", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "warn" in result.output.lower()


# ── Wired into `build` — the residual S-ICP1 left open, closed on founder ask ─
#
# A pre-check nobody runs warns nobody. `precheck` is the full report; `build` is
# where a partner actually is when the corpus gets compiled, so the warning has to
# reach them there too. Same rule as everywhere else: warn, never refuse — the
# brain must still build and the exit code must still be 0.

def _thread_cache(root: Path, bodies: list[str]) -> Path:
    """A minimal github_threads cache, one authored turn per body."""
    (root / "threads").mkdir(parents=True, exist_ok=True)
    for i, body in enumerate(bodies):
        (root / "threads" / f"{i}.json").write_text(
            json.dumps({
                "issue": {
                    "number": i, "title": "t", "html_url": f"https://x/{i}",
                    "user": {"login": "u"}, "created_at": "", "state": "open",
                    "body": body,
                },
                "comments": [],
            }),
            encoding="utf-8",
        )
    return root


_CASUAL = ["The build broke because the lockfile was stale."] * 10
_NORMATIVE = ["We always squash before merging, because history stays bisectable."] * 10


def _build(tmp_path: Path, monkeypatch, bodies: list[str], name: str):
    from praxis.app import app

    cache = _thread_cache(tmp_path / name, bodies)
    brain = tmp_path / f"brain-{name}"
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(brain))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / f"skills-{name}"))
    result = CliRunner().invoke(app, ["build", "--cache", str(cache), "--repo", "acme/eng"])
    return result, brain


def test_build_warns_on_a_casual_corpus_and_still_builds(tmp_path, monkeypatch) -> None:
    result, brain = _build(tmp_path, monkeypatch, _CASUAL, "casual")
    assert result.exit_code == 0, result.output
    assert (brain / "manifest.json").exists(), "a warning must not stop the build"
    assert "corpus shape" in result.stderr.lower()


def test_build_does_not_warn_on_an_in_region_corpus(tmp_path, monkeypatch) -> None:
    result, _ = _build(tmp_path, monkeypatch, _NORMATIVE, "normative")
    assert result.exit_code == 0, result.output
    assert "corpus shape" not in result.stderr.lower(), (
        f"in-region corpus warned anyway:\n{result.stderr}")


def test_build_warning_states_the_hypothesis_and_quotes_no_accuracy(tmp_path, monkeypatch) -> None:
    """Gate clause 4 reaches every surface describing the pre-check, not just
    `precheck`'s own full report."""
    result, _ = _build(tmp_path, monkeypatch, _CASUAL, "caveat")
    assert "hypothesis" in result.stderr.lower()
    for banned in ("accuracy", "accurate", "predicts correctly"):
        assert banned not in result.stderr.lower(), f"build warning claims {banned!r}"


def test_build_warning_points_at_the_full_report(tmp_path, monkeypatch) -> None:
    result, _ = _build(tmp_path, monkeypatch, _CASUAL, "pointer")
    assert "praxis precheck" in result.stderr


# ── The per-connector re-baseline attempt, and why it produced a NEGATIVE result ─
#
# Asked to re-baseline the reference densities per connector, the attempt found
# there is nothing to anchor them to — no connector other than `cache` (GitHub
# threads) has a corpus with *measured* extraction precision, and a reference point
# without a measured anchor is an invention. Probing anyway, on the one corpus that
# is in-ICP a priori rather than by measurement, produced the finding below.

_ADR_DIR = Path(__file__).parent.parent / "docs" / "adr"


def _docs_density(root: Path) -> float:
    from praxis.connectors.sources import SOURCES

    _, chunks = SOURCES["docs"].ingest(root, "ws", "praxis")
    assert chunks, f"no chunks ingested from {root}"
    return assess(chunks).density


def test_the_signal_inverts_on_document_structured_normative_prose() -> None:
    """THE NEGATIVE RESULT, pinned so nobody re-derives it or overclaims past it.

    `docs/adr` is the most canonically in-ICP corpus that exists — ADRs are the
    literal shape ADR-0025 names — and it scores BELOW every casual-discussion
    thread corpus, flask and express included. The signal does not merely shift
    scale across connectors; it INVERTS.

    Why, and this is the part worth carrying: the signal measures rule-and-reason
    coupling *within one sentence*. An ADR structurally separates the two — the
    rule lives under `## Decision`, the reason under `## Context` / `##
    Consequences` — and the `--docs` connector chunks by section, so the document
    format that best embodies rule-plus-reason is exactly the one that destroys the
    coupling. A GitHub comment writes "we should X because Y" in one breath.

    So within-sentence coupling is a property of CONVERSATIONAL normative prose,
    not of normative prose as such. The check is valid on the connector it was
    baselined on and has no validity off it. This is not fixed by re-normalising
    the denominator — the ADR corpus is not coarser-chunked, it is 217 median
    chars against ruff's 361.

    If this ever flips, read this docstring before claiming the signal improved:
    the fix is a separately pre-registered document-register signal, not a tweak
    to this one.
    """
    adr = _docs_density(_ADR_DIR)
    assert adr < _score("flask"), f"ADR corpus {adr:.4f} no longer below flask"
    assert adr < _score("express"), f"ADR corpus {adr:.4f} no longer below express"
    assert adr < _score("ruff")


def test_build_does_not_warn_on_a_source_the_check_is_not_calibrated_for(
    tmp_path, monkeypatch
) -> None:
    """A false warning on a partner's perfect ADR corpus is worse than no warning:
    it teaches them the warning means nothing."""
    from praxis.app import app

    repo = tmp_path / "handbook"
    repo.mkdir()
    (repo / "CONTRIBUTING.md").write_text(
        "# Rules\n\n## Decision\n\nWe always squash before merging.\n\n"
        "## Context\n\nHistory stays bisectable.\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PRAXIS_BRAIN_DIR", str(tmp_path / "brain"))
    monkeypatch.setenv("PRAXIS_SKILLS_DIR", str(tmp_path / "skills"))
    result = CliRunner().invoke(app, ["build", "--docs", str(repo)])
    assert result.exit_code == 0, result.output
    assert "below the" not in result.stderr, (
        f"warned on an uncalibrated source:\n{result.stderr}")
    assert "not calibrated" in result.stderr.lower(), (
        "silence on an uncalibrated source reads as a pass — say so instead:\n"
        f"{result.stderr}")


# ── ADR-0025 must not assert what the code contradicts (S-IN1b genre) ─────────

def test_adr_0025_does_not_claim_connector_independence_the_code_denies() -> None:
    """ADR-0025 originally read "irrespective of which connector it arrives
    through". `CALIBRATED_SOURCES` is now a proper subset of `SOURCES`, i.e. the
    code says detection IS connector-dependent. A governance doc asserting the
    opposite of its own implementation is the exact defect S-IN1b existed to catch,
    so it is pinned here rather than left to be noticed by a reader who trusts it.
    """
    from praxis.connectors.sources import SOURCES
    from praxis.eval.corpus_shape import CALIBRATED_SOURCES

    assert CALIBRATED_SOURCES < set(SOURCES), "detection is no longer source-scoped"
    adr = (Path(__file__).parent.parent / "docs" / "adr"
           / "ADR-0025-icp-structured-governance-prose.md").read_text(encoding="utf-8")
    assert "irrespective of which connector" not in adr, (
        "ADR-0025 still claims connector-independence while the code scopes "
        "detection to one connector")
    assert "medium" in adr.lower(), "the amendment naming medium is missing"


# ── Gate clause 4 — a hypothesis, never an accuracy ───────────────────────────

def test_material_states_hypothesis_and_quotes_no_accuracy() -> None:
    text = render(assess(["We always squash before merging, because history stays bisectable."]))
    assert "hypothesis" in text.lower()
    for banned in ("accuracy", "accurate", "% accurate", "predicts correctly"):
        assert banned not in text.lower(), f"pre-check output claims {banned!r}"
