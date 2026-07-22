"""PreToolUse gate: donor repos are read-only; radioactive files are untouchable.

eldrion-os and eldrion-cli are DONORS (copy/read only — gate rule 7 / auto-mode
guardrails). The fabricated-benchmark artifacts must never be read, imported, or
cited (kernel invariant 3). This hook makes both rules mechanical so they hold in
bypass-permissions/auto mode, where no human reviews individual tool calls.
"""
import json
import re
import sys

# Full donor paths, not bare names — a commit message that merely *mentions*
# "eldrion-cli" must not trip the guard.
DONOR_PATH = re.compile(r"[a-z]:[\\/]+desktop[\\/]+eldrion-(os|cli)\b", re.IGNORECASE)
RADIOACTIVE = {
    "superiority_benchmark.py",
    "superiority_report.md",
    "superiority_results.json",
    "comparative_runner.ts",
    "benchmark_methodology.md",
}
# Destructive/write verbs that must never point at a donor path. Plain copy verbs
# (cp/copy/xcopy/robocopy) are deliberately absent — S-A copies FROM the donor;
# robocopy is only destructive to its source with /MOV (and to dest with /MIR|/PURGE,
# guarded anyway). `rd`/`md` aliases omitted: \bmd\b matches ".md" filenames.
WRITE_VERB = re.compile(
    r"\b(rm|del|erase|rmdir|mv|move|remove-item|move-item|rename-item|"
    r"set-content|out-file|add-content|new-item|mkdir|touch|tee|sed\s+-i|"
    r"git\s+(commit|push|reset|checkout|clean|rebase|merge|apply|stash))\b",
    re.IGNORECASE,
)
ROBOCOPY_DESTRUCTIVE = re.compile(r"\brobocopy\b.*(/mov\b|/mir\b|/purge\b)", re.IGNORECASE)
REDIRECT_INTO_DONOR = re.compile(r">>?\s*\"?[^\"&|;>]*eldrion-(os|cli)", re.IGNORECASE)
# ponytail: shell heuristics assume cwd is praxis/praxis-cli (relative-path writes
# into a donor cwd aren't caught); tighten to full arg parsing if that ever changes.


def _block(reason: str) -> int:
    sys.stderr.write(f"donor guard: BLOCKED — {reason}\n")
    return 2  # exit 2 = block the tool call


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # unparseable hook input: never block unrelated tool calls
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {})

    if tool in ("Edit", "Write", "NotebookEdit", "Read"):
        path = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        name = path.replace("/", "\\").lower().rsplit("\\", 1)[-1]
        if name in RADIOACTIVE:
            return _block(
                f"{name} is a fabricated-benchmark artifact (kernel invariant 3) — "
                "never read, import, or cite it."
            )
        if tool != "Read" and DONOR_PATH.search(path):
            return _block(
                "eldrion-os / eldrion-cli are read-only donors — "
                "all changes land in praxis or praxis-cli."
            )
        return 0

    if tool in ("Bash", "PowerShell"):
        command = tool_input.get("command", "")
        low = command.lower()
        if any(n in low for n in RADIOACTIVE):
            return _block(
                "command references a fabricated-benchmark artifact (kernel invariant 3)."
            )
        if DONOR_PATH.search(command) and (
            WRITE_VERB.search(command)
            or ROBOCOPY_DESTRUCTIVE.search(command)
            or REDIRECT_INTO_DONOR.search(command)
        ):
            return _block(
                "write/delete targeting a donor path — eldrion-os / eldrion-cli are read-only."
            )
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
