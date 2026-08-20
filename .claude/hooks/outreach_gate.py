#!/usr/bin/env python
"""PreToolUse gate: writing docs is not free until the week's outreach floor is met.

Blocks, on `git commit`:
  1. docs:/style(deck)/fix(deck) commits when SCOREBOARD row 1 (messages sent this
     week) is under OUTREACH_FLOOR.
  2. any new file under docs/ that is not an ADR or a *-schema.md.

Never blocks feat:/fix:/test:/chore:. Building was never the problem.

Rationale: five strategy documents each diagnosed doc-avoidance correctly and none
changed behaviour. Prose has failed; this is the same idiom as faithcheck_gate.py.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

OUTREACH_FLOOR = 5
SCOREBOARD = Path(__file__).resolve().parents[2] / "docs" / "SCOREBOARD.md"
DOC_COMMIT = re.compile(r"^\s*(docs|style|polish)\b|\(deck\)", re.I)
# PLAN.md and SCOREBOARD.md are the two sanctioned files the plan itself lives in.
ALLOWED_NEW_DOC = re.compile(r"^docs/(adr/|archive/|PLAN\.md$|SCOREBOARD\.md$|.*-schema\.md$)")


def messages_sent_this_week() -> int:
    """Row 1 of the scoreboard table: | 1 | Outreach messages sent... | N | ... |"""
    try:
        for line in SCOREBOARD.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.split("|")]
            if len(cells) > 3 and cells[1] == "1":
                return int(re.sub(r"[^0-9]", "", cells[3]) or 0)
    except (OSError, ValueError):
        pass
    return 0  # unreadable scoreboard fails closed — same posture as faithcheck


def new_docs_files() -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=A"],
        capture_output=True, text=True,
    ).stdout
    return [
        f for f in out.splitlines()
        if f.startswith("docs/") and not ALLOWED_NEW_DOC.match(f)
    ]


def deny(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def main() -> None:
    try:
        cmd = json.load(sys.stdin).get("tool_input", {}).get("command", "")
    except (json.JSONDecodeError, AttributeError):
        return
    if not re.search(r"\bgit\s+commit\b", cmd):
        return

    blocked = new_docs_files()
    if blocked:
        deny(
            f"docs/PLAN.md §5: no new strategy documents. Blocked: {', '.join(blocked)}. "
            "Corrections go in docs/PLAN.md or docs/SCOREBOARD.md. "
            "ADRs, schemas and docs/archive/ are exempt."
        )

    msg = re.search(r'-m\s+["\']([^"\']+)', cmd)
    if msg and DOC_COMMIT.search(msg.group(1)):
        sent = messages_sent_this_week()
        if sent < OUTREACH_FLOOR:
            deny(
                f"docs/PLAN.md §0: {sent}/{OUTREACH_FLOOR} outreach messages sent this week. "
                "Documentation commits unlock once the floor is met. "
                "Send the messages, update docs/SCOREBOARD.md row 1, then commit."
            )


if __name__ == "__main__":
    main()
