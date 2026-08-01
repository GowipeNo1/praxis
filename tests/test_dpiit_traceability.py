"""S-IN2 gate: every claim in the DPIIT application draft traces to this repo.

The draft is a government-form document, so its failure mode is a sentence that reads
well to a reviewer and has nothing behind it — and, worse, a status claimed before the
authority granted it (`CLAUDE.md` invariant 3, ADR-0019). This checks the mechanical
part: cited files exist, named tests are collected, every measured figure the draft
quotes literally occurs in the file that pins it, each of the four notified deep-tech
attributes gets an explicit verdict, and no unheld status is asserted anywhere.

Pre-registered before the draft was written. The four attributes are quoted from
DPIIT Gazette Notification G.S.R. 108(E) dated 4 February 2026, para 1(n) — the
notification that superseded G.S.R. 127(E) of 19 February 2019 and defined a
'Deep Tech Startup' for the first time.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DRAFT = REPO / "docs" / "itnt" / "dpiit_application.md"

# CLAUDE.md invariant 3 — fabricated-benchmark artifacts left in the donor repos.
RADIOACTIVE = ("superiority_benchmark", "comparative_runner", "benchmark_methodology", "jitter(")

_PATH_CITE = re.compile(r"`((?:src|tests|docs|evals|tools)/[\w./-]+?\.(?:py|md|json|toml|sh|rs))`")
_TEST_CITE = re.compile(r"`(test_[\w]+)`")

# G.S.R. 108(E) para 1(n). Each limb gets its own section and an explicit verdict —
# a draft that answers three of four and stays quiet on the fourth is the failure this
# catches, because the quiet one (iv) is the limb a software product fits worst.
ATTRIBUTE_HEADINGS = (
    "### Attribute (i)",
    "### Attribute (ii)",
    "### Attribute (iii)",
    "### Attribute (iv)",
)
VERDICTS = ("**Holds**", "**Partially holds**", "**Does not hold**")

# Every measured figure the draft may quote, and the file that pins it. A number that
# is not in this table may not appear in the draft as a measurement; a number here must
# occur verbatim in its own source. Commas are stripped from both sides before matching.
FIGURE_SOURCES = {
    "0.786": "tests/test_mcp_policy_filter.py",
    "0.733": "tests/test_mcp_policy_filter.py",
    "0.700": "tests/test_ast_rule.py",
    "0.875": "tests/test_ast_rule.py",
    "0.058": "tests/test_conversation_precision.py",
    "0.778": "tests/test_conversation_precision.py",
    "190505": "evals/mcp_policy_base_rate.json",
    "0.8664": "evals/mcp_policy_base_rate.json",
    "565.95": "evals/zkvm_probe_result.json",
    "3178496": "evals/zkvm_probe_result.json",
    "1106640": "evals/zkvm_probe_result.json",
}

# Status the draft applies for and does not hold. ADR-0019's honesty gate is that no
# recognition is stated as fact before the authority grants it.
UNHELD_STATUS = (
    "is a DPIIT Recognised Startup",
    "is a DPIIT-recognised startup",
    "is a Deep Tech Startup",
    "has been recognised",
    "we are recognised",
    "our DPIIT recognition",
)


@pytest.fixture(scope="module")
def text() -> str:
    if not DRAFT.exists():
        pytest.fail(f"DPIIT application draft missing: {DRAFT.relative_to(REPO)}")
    return DRAFT.read_text(encoding="utf-8")


def _denumber(s: str) -> str:
    return s.replace(",", "")


def test_names_the_notification_it_is_written_against(text: str) -> None:
    """A form drafted against the 2019 rules would answer the wrong criteria."""
    for token in ("G.S.R. 108(E)", "4 February 2026", "G.S.R. 127(E)"):
        assert token in text, f"draft never names {token!r} — the rule set it is written to"


def test_each_deep_tech_attribute_gets_an_explicit_verdict(text: str) -> None:
    """All four limbs of para 1(n), each answered Holds / Partially / Does not."""
    positions = []
    for heading in ATTRIBUTE_HEADINGS:
        idx = text.find(heading)
        assert idx != -1, f"draft omits {heading} — a notified attribute is unanswered"
        positions.append(idx)
    assert positions == sorted(positions), "attribute sections are out of notification order"

    bounds = positions[1:] + [len(text)]
    for heading, start, end in zip(ATTRIBUTE_HEADINGS, positions, bounds):
        section = text[start:end]
        assert any(v in section for v in VERDICTS), (
            f"{heading} states no verdict — every limb must say plainly whether it holds"
        )


def test_the_weakest_attribute_is_stated_not_glossed(text: str) -> None:
    """(iv) asks for high capital and infrastructure requirements. A solo-founder
    software project does not have them, and the draft must say so in its own words
    rather than let a reviewer discover it."""
    idx = text.find("### Attribute (iv)")
    assert idx != -1
    section = text[idx : idx + 4000]
    assert "**Does not hold**" in section or "**Partially holds**" in section, (
        "attribute (iv) claims to hold in full — capital and infrastructure "
        "requirements are the limb this product genuinely lacks"
    )
    assert "capital" in section.lower(), "(iv)'s answer never addresses the capital limb"


def test_cites_files_and_they_all_exist(text: str) -> None:
    cited = sorted(set(_PATH_CITE.findall(text)))
    assert len(cited) >= 10, f"too few file citations to be traceable: {cited}"
    missing = [p for p in cited if not (REPO / p).exists()]
    assert not missing, f"draft cites files that do not exist: {missing}"


def test_named_tests_are_real(text: str) -> None:
    names = sorted(set(_TEST_CITE.findall(text)))
    assert len(names) >= 4, f"too few test citations to be traceable: {names}"
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=REPO,
        capture_output=True,
        text=True,
    ).stdout
    missing = [n for n in names if n not in collected]
    assert not missing, f"draft names tests pytest does not collect: {missing}"


def test_every_quoted_figure_occurs_in_the_file_that_pins_it(text: str) -> None:
    """The Gate's actual demand: sourced to this repo or a probe result."""
    flat = _denumber(text)
    unsourced = []
    for figure, source in FIGURE_SOURCES.items():
        if figure not in flat:
            continue  # the draft need not quote every figure, only source the ones it does
        pinned = _denumber((REPO / source).read_text(encoding="utf-8"))
        if figure not in pinned:
            unsourced.append(f"{figure} claimed against {source}")
    assert not unsourced, f"figures the cited source does not pin: {unsourced}"


def test_quotes_at_least_the_probe_evidence_the_sprint_is_built_on(text: str) -> None:
    """S-IN2's work item is the probe results as evidence. A draft citing none of
    them has not done the sprint."""
    flat = _denumber(text)
    quoted = [f for f in FIGURE_SOURCES if f in flat]
    assert len(quoted) >= 6, f"draft rests on too little measured evidence: {quoted}"


def test_no_status_is_claimed_before_it_is_granted(text: str) -> None:
    lowered = text.lower()
    hits = [phrase for phrase in UNHELD_STATUS if phrase.lower() in lowered]
    assert not hits, f"draft asserts a status no authority has granted: {hits}"
    assert "not been granted" in lowered, (
        "draft never states plainly that recognition has not been granted"
    )


def test_no_radioactive_references(text: str) -> None:
    hits = [marker for marker in RADIOACTIVE if marker in text]
    assert not hits, f"draft references fabricated-benchmark artifacts: {hits}"
