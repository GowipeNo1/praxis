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

# S-IN1b. Every Tier-2 probe ran after the disclosure was drafted, and four of the five
# left code behind. §9's blanket "no implementation in either repository" was true on
# 2026-07-30 and false by 2026-07-31 — an attorney-facing falsehood with a 24-hour fuse.
# Each entry: the probe's implementation paths, and a measured figure from its recorded
# outcome that §9 must carry so a failure cannot be glossed into a pending result.
TIER2_PROBES = {
    "ADR-0015 zkVM": (("tools/zkvm_batch.py", "tools/zkvm_probe"), "5.7"),
    "ADR-0016 policy gate": (("src/praxis/brain/policy_filter.py",), "0.786"),
    "ADR-0017 AST rule": (("src/praxis/compiler/ast_rule.py",), "0.700"),
    "ADR-0018 hardware key": (("src/praxis/brain/hardware_signing.py",), None),
    # S-ICP1, same fuse as the four above: it shipped code and produced a measured
    # negative result on the same day the ICP it enforces was amended. The figure is
    # our own ADR corpus scoring below every casual-discussion corpus — the evidence
    # that the shape detector is single-medium, which is what an attorney assessing
    # the scope of a corpus-shape claim needs to see stated rather than inferred.
    "S-ICP1 corpus shape": (
        ("src/praxis/eval/corpus_shape.py", "src/praxis/commands/precheck.py"),
        "0.0119",
    ),
}

_DENIES_IMPLEMENTATION = re.compile(r"no implementation in either repository", re.I)

# Filing-bound documents. `tests/test_conversation_precision.py:157` pins flask at 0.058;
# 0.091 is the superseded `docs/yc/metrics.md` figure S-IN1 deliberately refused to carry.
# A number no longer true of the code must never reach an attorney or a government form.
FILING_DOCS = ("docs/patent", "docs/itnt", "docs/yc")
# Not the literal "0.091": positioning.md rounded the same superseded figure to "0.09" and
# slipped past an exact-match guard while the paragraph's own answer said 0.058. Any 0.09x
# is the stale number — no measurement in this repo produces one.
STALE_FLASK_PRECISION = re.compile(r"0\.09\d*")


# 2026-08-02: Athithya joined as CBO and co-founder, holding equity, part-time. Ten
# statements across the filing and YC docs asserted the opposite — positioning.md went
# as far as "There is no cofounder and no CBO". That is the S-IN1b defect class exactly:
# a document denying something that is true of the company today. These phrasings are
# unambiguous about founders; "solo user"/"solo developer" (about customers) are not
# matched and must not be.
SOLO_FOUNDER_CLAIMS = re.compile(
    r"solo[- ](?:technical[- ])?founder|single[- ]founder|one[- ]person company"
    r"|no cofounder|no co-founder|team size.{0,8}\*?\*?1\b",
    re.I,
)


def _filing_files(root: Path):
    """Filing-bound documents are not only markdown. The pitch deck ships as HTML and is
    the most outward-facing artifact we produce — a stale figure or a solo-founder claim
    in it reaches a government panel, not a teammate."""
    for suffix in ("*.md", "*.html"):
        yield from root.rglob(suffix)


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


def test_section_9_does_not_deny_code_that_exists(text: str) -> None:
    """§9 may say a probe is unclaimed. It may not say a shipped file does not exist."""
    _, _, future = text.partition("## 9. Work not disclosed here")
    shipped = {
        probe: [p for p in paths if (REPO / p).exists()]
        for probe, (paths, _) in TIER2_PROBES.items()
    }
    landed = {probe: paths for probe, paths in shipped.items() if paths}
    if not landed:
        pytest.skip("no Tier-2 probe has landed code yet")

    denial = _DENIES_IMPLEMENTATION.search(future)
    assert not denial, (
        "§9 claims 'no implementation in either repository' while these probes have "
        f"shipped code: {landed}"
    )
    for probe, paths in landed.items():
        assert any(p in future for p in paths), (
            f"§9 describes {probe} without citing the code it left behind: {paths}"
        )


def test_section_9_carries_the_measured_outcome(text: str) -> None:
    """A probe that ran and failed must say so with its number, not read as pending."""
    _, _, future = text.partition("## 9. Work not disclosed here")
    missing = [
        probe
        for probe, (paths, figure) in TIER2_PROBES.items()
        if figure and any((REPO / p).exists() for p in paths) and figure not in future
    ]
    assert not missing, f"§9 omits the measured outcome for probes that ran: {missing}"


def test_section_3k_argument_is_made_explicitly(text: str) -> None:
    """Effect language is not the argument. §3(k) excludes a program *per se*, so the
    disclosure must name the technical problem and say why the claim is not a program."""
    assert "Section 3(k)" in text, "disclosure never names the exclusion it must clear"
    body, _, _ = text.partition("## 9. Work not disclosed here")
    assert "per se" in body, (
        "no Section 3(k) argument in the disclosed body — the attorney needs the "
        "technical-problem/technical-solution framing, not only measured effects"
    )


def test_no_stale_flask_precision_in_filing_documents() -> None:
    """0.058 is what the code pins; any 0.09x is the superseded figure (see FILING_DOCS)."""
    offenders = []
    for folder in FILING_DOCS:
        root = REPO / folder
        if not root.exists():
            continue
        for path in _filing_files(root):
            hit = STALE_FLASK_PRECISION.search(path.read_text(encoding="utf-8"))
            if hit:
                offenders.append(f"{path.relative_to(REPO)} ({hit.group()})")
    assert not offenders, (
        "filing-bound docs cite a superseded flask precision where the code pins "
        f"0.058: {sorted(offenders)}"
    )


def test_no_filing_document_still_claims_a_solo_founder() -> None:
    """The team is two co-founders as of 2026-08-02. A government form or an investor
    doc that still says otherwise is a false statement, not merely a stale one."""
    offenders = []
    for folder in FILING_DOCS:
        root = REPO / folder
        if not root.exists():
            continue
        for path in _filing_files(root):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if SOLO_FOUNDER_CLAIMS.search(line):
                    offenders.append(f"{path.relative_to(REPO)}:{n}")
    assert not offenders, (
        "filing-bound docs still assert a solo founder / one-person company / team "
        f"size 1: {sorted(offenders)}"
    )
