"""S-R12 follow-up: a rule hard-wrapped across lines must survive extraction whole.

Found by the S-R12 document holdout. `_extract_spans` iterated `text.splitlines()`, so
a sentence wrapped across two source lines could only ever be seen as two fragments —
the leading clause was silently dropped and the trailing fragment was emitted as a
claim. On `kubernetes/community` this produced spans like

    "should be used for distinguishing sub-categories within objects or subobjects."

whose subject ("The term \"type\"") sat on the previous line. Those were labelled 0 in
`evals/document_precision_k8s_holdout.json` because the rule is unrecoverable from the
span alone, so the defect is already absorbed into the measured 0.3583.

It is a *medium* bug, not a document bug: prose in markdown files is conventionally
hard-wrapped at ~80 columns, while GitHub comments are not, which is exactly why three
thread corpora never surfaced it.

THE CONSTRAINT (ADR-0001, frozen): a claim's object must be a verbatim substring of its
evidence chunk. So the fix may NOT join wrapped lines into a new string — the joined
text would not occur in the chunk. It must slice the original text, newline included.
Every test here asserts that property alongside the behaviour.
"""

from __future__ import annotations

from praxis.compiler.providers.conversation import _extract_spans

# Verbatim from kubernetes/community contributors/devel/sig-architecture/
# api-conventions.md#L212-L213, the row-10 case in the S-R12 holdout.
HARD_WRAPPED = (
    'The term "kind" is reserved for these "top-level" API types. The term "type"\n'
    "should be used for distinguishing sub-categories within objects or subobjects."
)


def _faithful(spans: list[str], text: str) -> None:
    for s in spans:
        assert s in text, f"ADR-0001 violated: span is not a substring of its chunk: {s!r}"


def test_the_wrapped_rule_keeps_its_subject() -> None:
    spans = _extract_spans(HARD_WRAPPED)
    _faithful(spans, HARD_WRAPPED)
    assert spans, "no span extracted at all from a chunk holding a real convention"
    assert any('The term "type"' in s for s in spans), (
        f"the rule's subject was dropped at the line break; got {spans!r}"
    )


def test_the_truncated_fragment_is_no_longer_emitted_on_its_own() -> None:
    """The precise regression: the bare trailing fragment must not survive as a claim."""
    spans = _extract_spans(HARD_WRAPPED)
    assert "should be used for distinguishing sub-categories within objects or subobjects." not in spans, (
        "the subject-less fragment is still emitted as a standalone claim"
    )


def test_a_sentence_boundary_inside_a_line_still_splits() -> None:
    """Joining wrapped lines must not also glue two real sentences together."""
    spans = _extract_spans(HARD_WRAPPED)
    _faithful(spans, HARD_WRAPPED)
    assert not any(
        'reserved for these "top-level" API types. The term "type"' in s for s in spans
    ), "two distinct sentences were merged into one span"


def test_a_blank_line_still_separates_paragraphs() -> None:
    """A blank line is a real boundary; only a *wrap* should be joined."""
    text = (
        "All new dependency licenses should be reviewed by the approvers\n"
        "before merge.\n"
        "\n"
        "Test jobs must not automatically retry on test failures.\n"
    )
    spans = _extract_spans(text)
    _faithful(spans, text)
    assert not any("before merge." in s and "Test jobs must not" in s for s in spans), (
        "a blank line was treated as a wrap and two paragraphs were merged"
    )


def test_skipped_line_kinds_still_break_a_block() -> None:
    """Headings, quotes, fences and tables are not prose and must not be joined across."""
    text = (
        "Patches should be merged only after review\n"
        "## A heading\n"
        "by an approver of the owning SIG.\n"
    )
    spans = _extract_spans(text)
    _faithful(spans, text)
    assert not any("## A heading" in s for s in spans), "a heading was absorbed into a span"
    assert not any(
        "after review" in s and "by an approver" in s for s in spans
    ), "prose was joined across a heading"
