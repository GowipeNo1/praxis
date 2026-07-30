"""S-IN1 gate: every technical claim in the patent disclosure traces to real code here.

The disclosure is an attorney-facing document, so its failure mode is a plausible
sentence with no mechanism behind it. This checks the mechanical part: every file it
cites exists, every test it names is collected by pytest, and nothing radioactive
(CLAUDE.md invariant 3) is referenced.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
DISCLOSURE = REPO / "docs" / "patent" / "PROVISIONAL_DISCLOSURE.md"

# CLAUDE.md invariant 3 — fabricated-benchmark artifacts left in the donor repos.
RADIOACTIVE = (
    "superiority_benchmark",
    "comparative_runner",
    "benchmark_methodology",
    "jitter(",
)

_PATH_CITE = re.compile(r"`((?:src|tests|docs)/[\w./-]+?\.(?:py|md|toml))`")
_TEST_CITE = re.compile(r"`(test_[\w]+)`")


@pytest.fixture(scope="module")
def text() -> str:
    if not DISCLOSURE.exists():
        pytest.fail(f"disclosure missing: {DISCLOSURE.relative_to(REPO)}")
    return DISCLOSURE.read_text(encoding="utf-8")


def test_cites_files_and_they_all_exist(text: str) -> None:
    cited = sorted(set(_PATH_CITE.findall(text)))
    assert len(cited) >= 10, f"too few file citations to be traceable: {cited}"
    missing = [p for p in cited if not (REPO / p).exists()]
    assert not missing, f"disclosure cites files that do not exist: {missing}"


def test_named_tests_are_real(text: str) -> None:
    names = sorted(set(_TEST_CITE.findall(text)))
    assert len(names) >= 5, f"too few test citations to be traceable: {names}"
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=REPO,
        capture_output=True,
        text=True,
    ).stdout
    missing = [n for n in names if n not in collected]
    assert not missing, f"disclosure names tests pytest does not collect: {missing}"


def test_no_radioactive_references(text: str) -> None:
    hits = [marker for marker in RADIOACTIVE if marker in text]
    assert not hits, f"disclosure references fabricated-benchmark artifacts: {hits}"


def test_unbuilt_work_is_not_disclosed_as_shipped(text: str) -> None:
    """Tier 2 (ADR-0015..0018) has no shipped mechanism — it may only appear as future work."""
    body, _, future = text.partition("## 9. Work not disclosed here")
    assert future, "disclosure must carry the explicit not-disclosed-here section"
    for term in ("zkVM", "FIDO2", "zero-knowledge", "SS-ZKR", "DORA"):
        assert term not in body, f"unbuilt mechanism {term!r} appears in the disclosed body"
