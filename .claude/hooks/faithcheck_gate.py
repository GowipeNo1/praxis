"""PreToolUse gate: `git commit` cannot run while the faithfulness suite is red (ADR-0001)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # unparseable hook input: never block unrelated tool calls
    command = payload.get("tool_input", {}).get("command", "")
    if "git commit" not in command:
        return 0
    result = subprocess.run(
        [str(ROOT / ".venv" / "Scripts" / "python.exe"), "-m", "pytest",
         "tests/test_conversation_faithfulness.py", "-q"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if result.returncode != 0:
        sys.stderr.write("faithcheck gate RED — commit blocked (ADR-0001). Fix the root cause; never bypass.\n")
        sys.stderr.write(result.stdout[-2000:])
        return 2  # exit 2 = block the tool call
    return 0


if __name__ == "__main__":
    sys.exit(main())
