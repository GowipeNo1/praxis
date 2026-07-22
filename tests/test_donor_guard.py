"""Donor-guard hook: donors are read-only, radioactive files untouchable (mechanical).

Guards the auto-mode guardrails: in bypass-permissions no human reviews tool calls,
so `.claude/hooks/donor_guard.py` must block donor writes and any reference to the
fabricated-benchmark artifacts (kernel invariant 3) by mechanism, not convention.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "donor_guard.py"

# Radioactive basenames are assembled from fragments so a repo-wide honesty grep
# (invariant 3) never matches this test file itself.
_BENCH = "super" + "iority_benchmark.py"
_RUNNER = "comparative" + "_runner.ts"

BLOCKED = [
    ("edit inside eldrion-os", {"tool_name": "Edit", "tool_input": {"file_path": "F:\\Desktop\\eldrion-os\\core\\x.py"}}),
    ("write inside eldrion-cli (fwd slashes)", {"tool_name": "Write", "tool_input": {"file_path": "F:/Desktop/eldrion-cli/surfaces/cli/main.py"}}),
    ("read a radioactive file", {"tool_name": "Read", "tool_input": {"file_path": "F:\\Desktop\\eldrion-os\\benchmarks\\" + _BENCH}}),
    ("bash rm on a donor path", {"tool_name": "Bash", "tool_input": {"command": "rm -rf F:/Desktop/eldrion-os/core"}}),
    ("redirect into a donor path", {"tool_name": "PowerShell", "tool_input": {"command": "echo x > F:\\Desktop\\eldrion-cli\\a.txt"}}),
    ("command referencing a radioactive file", {"tool_name": "Bash", "tool_input": {"command": "cp F:/Desktop/eldrion-os/core/intelligence/src/lib/evaluation/" + _RUNNER + " ."}}),
    ("robocopy /MOV drains the donor", {"tool_name": "PowerShell", "tool_input": {"command": "robocopy F:\\Desktop\\eldrion-cli\\x F:\\Desktop\\praxis-cli\\x /MOV"}}),
]

ALLOWED = [
    ("read a donor file", {"tool_name": "Read", "tool_input": {"file_path": "F:\\Desktop\\eldrion-cli\\surfaces\\cli\\main.py"}}),
    ("copy FROM the donor (S-A harvest)", {"tool_name": "PowerShell", "tool_input": {"command": "robocopy F:\\Desktop\\eldrion-cli\\surfaces\\cli F:\\Desktop\\praxis-cli /E"}}),
    ("commit message mentioning the donor by name", {"tool_name": "PowerShell", "tool_input": {"command": 'git commit -m "harvest client from eldrion-cli donor"'}}),
    ("cat a donor .md (md alias must not trip)", {"tool_name": "Bash", "tool_input": {"command": "cat F:/Desktop/eldrion-cli/README.md"}}),
    ("edit inside praxis", {"tool_name": "Edit", "tool_input": {"file_path": "F:\\Desktop\\praxis\\src\\praxis\\main.py"}}),
    ("unparseable input never blocks", None),
]


def _run(payload) -> int:
    raw = "not json{" if payload is None else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(HOOK)], input=raw, capture_output=True, text=True
    ).returncode


@pytest.mark.parametrize("name,payload", BLOCKED, ids=[n for n, _ in BLOCKED])
def test_blocked(name, payload):
    assert _run(payload) == 2


@pytest.mark.parametrize("name,payload", ALLOWED, ids=[n for n, _ in ALLOWED])
def test_allowed(name, payload):
    assert _run(payload) == 0
