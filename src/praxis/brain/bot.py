"""praxis bot — the company brain answering when tagged in a thread (Eldrion's @grok).

Tag `@praxis` in a GitHub issue/PR comment (or ask from the CLI) and it replies
from the LOCAL compiled brain: every claim quoted verbatim, every claim linked
to its evidence permalink, and a plain refusal when the brain holds nothing —
`ask`'s grounding gates decide that, never a model. Everything runs on this
machine: the brain is the local artifact, and the optional phrasing pass is
local Ollama over loopback. With no model configured the reply is the
deterministic cited block alone, which is the part that carries the truth.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from typing import Any, Dict, Iterable, List, Optional

DEFAULT_HANDLE = "@praxis"
REFUSAL = "I have no evidence for that in the compiled brain, so I won't guess."
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"  # loopback only — never remote
FOOTER = "_Answered by praxis from the local company brain; nothing left this machine._"


def extract_question(body: str, handle: str = DEFAULT_HANDLE) -> Optional[str]:
    """Text after the mention, or None when the comment does not tag the bot."""
    match = re.search(re.escape(handle) + r"\b(.*)", body or "", re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    question = match.group(1).strip().strip(":,").strip()
    return question or None


_DO_PREFIX = re.compile(r"^do\s*:\s*", re.IGNORECASE)


def classify(text: str) -> tuple:
    """`do: <task>` is work for a teammate (ADR-0030); anything else is a question."""
    match = _DO_PREFIX.match(text)
    if match and text[match.end():].strip():
        return "do", text[match.end():].strip()
    return "ask", text


def find_mentions(comments: Iterable[Dict[str, Any]], handle: str, seen: Iterable[int]) -> List[Dict]:
    """New comments that tag the bot, oldest first. Bots (including us) never trigger."""
    seen_ids = set(seen)
    found = []
    for comment in comments:
        user = comment.get("user") or {}
        question = extract_question(comment.get("body") or "", handle)
        if comment.get("id") in seen_ids or question is None or user.get("type") == "Bot":
            continue
        kind, text = classify(question)
        found.append({
            "id": comment.get("id"),
            "kind": kind,
            "question": text,
            "author": user.get("login", ""),
            "issue_url": comment.get("issue_url", ""),
        })
    return found


def render(question: str, result: Dict[str, Any], model: Optional[str] = None) -> str:
    """Markdown reply. Fail-closed: no evidence → refusal, no prose, no model call."""
    evidence = result.get("evidence") or []
    if not evidence:
        return REFUSAL
    lines: List[str] = []
    prose = _phrase(question, evidence, model) if model else None
    if prose:
        lines += [prose, "", "_(summary by a local model — the evidence below is authoritative)_", ""]
    lines.append("**Evidence, verbatim from the compiled brain:**")
    for i, claim in enumerate(evidence, 1):
        statement = claim.get("statement", "")
        obj = claim.get("object", "")
        if obj and obj not in statement:  # the verbatim object is always visible
            statement = f'{statement} — "{obj}"'
        url = claim.get("evidence_url") or ""
        lines.append(f"{i}. {statement} " + (f"([evidence]({url}))" if url else "(no permalink)"))
    lines += ["", FOOTER]
    return "\n".join(lines)


def _phrase(question: str, evidence: List[Dict], model: str) -> Optional[str]:
    """Ask local Ollama to phrase the served claims. Any failure → None (deterministic reply)."""
    facts = "\n".join(f"- {c.get('statement', '')}" for c in evidence)
    prompt = (
        "Answer the question in at most three sentences using ONLY the facts below. "
        "Do not add anything the facts do not say. If they do not answer it, say so.\n\n"
        f"Facts:\n{facts}\n\nQuestion: {question}\nAnswer:"
    )
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            return (json.loads(resp.read()).get("response") or "").strip() or None
    except Exception as exc:  # noqa: BLE001 — phrasing is optional, the cited block is not
        sys.stderr.write(f"[praxis-bot] ollama unavailable ({exc}); replying without prose\n")
        return None


def phrase_stream(question: str, evidence: List[Dict], model: str):
    """`_phrase`, token by token (Ollama NDJSON) — for the UI's live typing. Failure → yields nothing."""
    facts = "\n".join(f"- {c.get('statement', '')}" for c in evidence)
    prompt = (
        "Answer the question in at most three sentences using ONLY the facts below. "
        "Do not add anything the facts do not say. If they do not answer it, say so.\n\n"
        f"Facts:\n{facts}\n\nQuestion: {question}\nAnswer:"
    )
    payload = json.dumps({"model": model, "prompt": prompt, "stream": True}).encode()
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            for line in resp:
                chunk = json.loads(line)
                if chunk.get("response"):
                    yield chunk["response"]
                if chunk.get("done"):
                    return
    except Exception as exc:  # noqa: BLE001 — phrasing is optional, the cited block is not
        sys.stderr.write(f"[praxis-bot] ollama unavailable ({exc}); no prose streamed\n")


def post_comment(repo: str, number: int, body: str, token: str) -> Dict[str, Any]:
    """POST a reply on a GitHub issue/PR. Caller decides whether to call this at all."""
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues/{number}/comments",
        data=json.dumps({"body": body}).encode(),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "praxis-bot",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))
