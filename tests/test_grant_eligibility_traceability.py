"""S-IN4 gate: a verified eligibility checklist per target, sourced to the program.

The Gate names the failure mode itself — "not this session's report, which may be stale
or imprecise." So the check is not that the checklist reads well; it is that every
target carries a URL to the program's own published criteria with the date it was
checked, and an explicit verdict. A target whose criteria could not be located must say
so rather than inherit the report's numbers.

Pre-registered before `docs/itnt/grant_eligibility.md` was written.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
CHECKLIST = REPO / "docs" / "itnt" / "grant_eligibility.md"

_PATH_CITE = re.compile(r"`((?:src|tests|docs|evals|tools)/[\w./-]+?\.(?:py|md|json|toml))`")
_SOURCE_LINE = re.compile(r"\*\*Source:\*\*.*?(https?://\S+).*?checked 2026-08-01", re.S)

# Every target named in docs/SPRINTS.md's S-IN4 section, plus PATHFINDER — which the
# research established is not optional: the FOUNDATION Fund takes no separate
# application, so PATHFINDER/iAccelerate is the only route to it.
TARGETS = (
    "## iTNT FOUNDATION Fund",
    "## iTNT PATHFINDER",
    "## R2S Grant",
    "## StartupTN TANSEED",
    "## EDII-TN Innovation Voucher Programme",
    "## IIT Madras Incubation Cell",
)
VERDICTS = ("**Apply**", "**Blocked**", "**Does not fit**", "**Unverified**")

UNHELD_STATUS = (
    "we have been awarded",
    "we are incubated",
    "we have received",
    "is a DPIIT Recognised Startup",
    "has been recognised",
    "we were selected",
)


@pytest.fixture(scope="module")
def text() -> str:
    if not CHECKLIST.exists():
        pytest.fail(f"grant eligibility checklist missing: {CHECKLIST.relative_to(REPO)}")
    return CHECKLIST.read_text(encoding="utf-8")


def _sections(text: str) -> dict[str, str]:
    positions = {}
    for target in TARGETS:
        idx = text.find(target)
        assert idx != -1, f"checklist omits {target!r} — a named S-IN4 target is unassessed"
        positions[target] = idx
    ordered = sorted(positions.items(), key=lambda kv: kv[1])
    out = {}
    for i, (target, start) in enumerate(ordered):
        end = ordered[i + 1][1] if i + 1 < len(ordered) else len(text)
        out[target] = text[start:end]
    return out


def test_every_target_has_a_section(text: str) -> None:
    assert len(_sections(text)) == len(TARGETS)


def test_every_target_cites_the_programs_own_page_with_the_date_checked(text: str) -> None:
    """The Gate's words: sourced from each program's own current published criteria."""
    unsourced = [
        target
        for target, section in _sections(text).items()
        if not _SOURCE_LINE.search(section)
    ]
    assert not unsourced, (
        "targets with no '**Source:** <url> ... checked 2026-08-01' line — criteria "
        f"taken on trust rather than from the program: {unsourced}"
    )


def test_every_target_carries_an_explicit_verdict(text: str) -> None:
    missing = [
        target
        for target, section in _sections(text).items()
        if not any(v in section for v in VERDICTS)
    ]
    assert not missing, f"targets with no Apply/Blocked/Does not fit/Unverified call: {missing}"


def test_the_unlocatable_target_is_recorded_as_unverified(text: str) -> None:
    """S-IN4's own Gate warns the source report may be imprecise. A target whose
    criteria cannot be found must stay Unverified — never quietly carry the report's
    numbers forward as though they had been confirmed."""
    section = _sections(text)["## R2S Grant"]
    assert "**Unverified**" in section, (
        "R2S is recorded as something other than Unverified — no published criteria "
        "for it were locatable, so any other verdict is invented"
    )


def test_the_foundation_fund_is_not_described_as_non_dilutive(text: str) -> None:
    """docs/SPRINTS.md files every S-IN4 target under 'non-dilutive capital'. The
    FOUNDATION Fund's own page says CCPS or direct equity, so that framing is wrong
    and the checklist must not repeat it."""
    section = _sections(text)["## iTNT FOUNDATION Fund"]
    assert "equity" in section.lower(), "the equity instrument is not stated"
    assert "non-dilutive" not in section.lower(), (
        "checklist calls the FOUNDATION Fund non-dilutive; its own page says CCPS or "
        "direct equity"
    )


def test_the_voucher_amounts_are_the_programs_own_not_the_reports(text: str) -> None:
    """SPRINTS.md records the IVP as 'up to Rs 5L'. EDII-TN publishes Rs 3L (Voucher A)
    and Rs 7L (Voucher B). Neither is 5."""
    section = _sections(text)["## EDII-TN Innovation Voucher Programme"]
    for amount in ("3 lakh", "7 lakh"):
        assert amount in section, f"published voucher amount {amount!r} not carried"
    # Asserted positively rather than by forbidding the string "5 lakh": the doc must
    # name the superseded figure in order to correct it, and no regex separates quoting
    # a number from denying it. So require the correction to be *recorded against the
    # file it corrects* — that is the thing a future edit could silently lose.
    assert "docs/SPRINTS.md" in section, (
        "the voucher amounts differ from what docs/SPRINTS.md records, and the section "
        "does not say so — the correction would be lost on the next reader"
    )


def test_our_own_status_claims_trace_to_this_repo(text: str) -> None:
    cited = sorted(set(_PATH_CITE.findall(text)))
    assert len(cited) >= 5, f"too few in-repo citations for our own status: {cited}"
    missing = [p for p in cited if not (REPO / p).exists()]
    assert not missing, f"checklist cites files that do not exist: {missing}"


def test_no_status_is_claimed_before_it_is_granted(text: str) -> None:
    lowered = text.lower()
    hits = [phrase for phrase in UNHELD_STATUS if phrase.lower() in lowered]
    assert not hits, f"checklist asserts a status no program has granted: {hits}"
