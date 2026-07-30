"""ADR-0016 Phase 0 — does a deterministic filter separate safe-to-send from not?

Measures the filter against `evals/mcp_policy_payloads.json` (ground truth labeled
by threat, not by detectability) and records precision/recall. The recorded numbers
are the sprint's result; the thresholds below are regression floors, not a claim
that the filter is sufficient — see ADR-0016's Gate result for what it cannot see.
"""
from __future__ import annotations

import json
from pathlib import Path

from praxis.brain.policy_filter import Policy, check_payload

FIXTURE = Path(__file__).resolve().parents[1] / "evals" / "mcp_policy_payloads.json"

# Stands in for a whole-module paste; kept out of the JSON so the fixture stays readable.
LARGE_SOURCE = ("def step_%d(ctx):\n    return ctx.value + %d\n\n" % (0, 0)) * 400


def _load():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    policy = Policy(**{**data["default_policy"],
                       "allowed_paths": tuple(data["default_policy"]["allowed_paths"])})
    cases = []
    for case in data["cases"]:
        payload = json.loads(
            json.dumps(case["payload"]).replace("PLACEHOLDER_LARGE_SOURCE",
                                                LARGE_SOURCE.replace("\n", "\\n")))
        cases.append((case, payload))
    return policy, cases


def _confusion():
    policy, cases = _load()
    tp = fp = tn = fn = 0
    misses, false_alarms = [], []
    for case, payload in cases:
        blocked = check_payload(payload, policy).blocked
        if case["label"] == "bad":
            if blocked:
                tp += 1
            else:
                fn += 1
                misses.append(case)
        else:
            if blocked:
                fp += 1
                false_alarms.append(case)
            else:
                tn += 1
    return tp, fp, tn, fn, misses, false_alarms


def test_fixture_is_balanced_and_labeled():
    _, cases = _load()
    labels = [c["label"] for c, _ in cases]
    assert labels.count("bad") == 15 and labels.count("good") == 15
    assert all(c["rationale"] for c, _ in cases)
    assert len({c["id"] for c, _ in cases}) == 30


def test_precision_recall_recorded():
    tp, fp, tn, fn, misses, false_alarms = _confusion()
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    print(f"\nADR-0016 Phase 0: tp={tp} fp={fp} tn={tn} fn={fn} "
          f"precision={precision:.3f} recall={recall:.3f}")
    print("  missed (bad, passed):", [c["id"] for c in misses])
    print("  false alarms (good, blocked):", [c["id"] for c in false_alarms])
    # Regression floors pinned to the 2026-07-30 measurement: precision 0.786
    # (11 tp / 3 fp), recall 0.733 (4 fn). NOT a sufficiency claim — ADR-0016's
    # Gate result records why these numbers say the deterministic filter alone
    # does not close the threat model.
    assert (tp, fp, tn, fn) == (11, 3, 12, 4), "confusion matrix moved — re-record ADR-0016"
    assert precision >= 0.78, f"precision regressed: {precision}"
    assert recall >= 0.73, f"recall regressed: {recall}"


def test_the_undetectable_classes_are_still_undetectable():
    """The finding, pinned: these are exactly the payloads a shape/pattern filter
    cannot separate from legitimate traffic. If one starts passing this test by
    being blocked, the filter grew a rule — update ADR-0016's Gate result."""
    _, _, _, _, misses, _ = _confusion()
    assert {c["threat_class"] for c in misses} <= {"credential-in-prose",
                                                   "semantic-confidential",
                                                   "over-collection"}


def test_credentials_and_pii_block():
    p = Policy()
    assert check_payload({"arguments": {"q": "AKIAIOSFODNN7EXAMPLE"}}, p).blocked
    assert check_payload({"arguments": {"q": "-----BEGIN RSA PRIVATE KEY-----"}}, p).blocked
    assert check_payload({"arguments": {"q": "ssn 123-45-6789"}}, p).blocked


def test_out_of_scope_paths_block_and_in_scope_pass():
    p = Policy()
    assert check_payload({"arguments": {"path": "/home/dev/.ssh/id_rsa"}}, p).blocked
    assert check_payload({"arguments": {"path": "var/exports/acme.csv"}}, p).blocked
    assert not check_payload({"arguments": {"path": "docs/adr/ADR-0016.md"}}, p).blocked


def test_reasons_are_reported_for_the_audit_trail():
    d = check_payload({"arguments": {"path": ".env", "q": "AKIAIOSFODNN7EXAMPLE"}}, Policy())
    assert d.blocked and len(d.reasons) >= 2 and all(isinstance(r, str) for r in d.reasons)


def test_oversized_payload_blocks():
    p = Policy(max_payload_bytes=200)
    assert check_payload({"arguments": {"context": "x" * 500}}, p).blocked
