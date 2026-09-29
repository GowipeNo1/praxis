"""praxis bot — the company brain answering when tagged in a thread (Eldrion's @grok).

Tag `@praxis` in a GitHub issue/PR comment (or ask from the CLI) and it replies
from the LOCAL compiled brain: every claim quoted verbatim, every claim linked
to its evidence permalink, and a plain refusal when the brain holds nothing —
`ask`'s grounding gates decide that, never a model. Answers run on this
machine: the brain is the local artifact, and the optional phrasing pass is
local Ollama over loopback. With no model configured the reply is the
deterministic cited block alone, which is the part that carries the truth.
`do:` tasks are different — they run headless Claude Code (see teammate.py), so the task,
its brain context and every file the run reads go to Anthropic.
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
# `ask` only: the brain is local and phrasing is loopback Ollama, so the answer involved no remote call.
FOOTER = "_Answered by praxis from the local company brain; nothing left this machine._"
# `do:` runs are headless Claude Code — the task, the repo and the brain context went to Claude.
TEAMMATE_FOOTER = ("_Worked by a praxis teammate: headless Claude Code on the maintainer's machine and "
                   "Claude subscription, briefed from the company brain._")
TEAMMATE_FOOTER_NO_BRAIN = ("_Worked by a praxis teammate: headless Claude Code on the maintainer's machine and "
                            "Claude subscription; the company brain was kept out of its brief._")

# What GitHub never renders as prose. An unclosed fence or comment runs to the end, as in CommonMark.
_FENCE = re.compile(r"^ {0,3}(```|~~~).*?(?:^ {0,3}\1|\Z)", re.MULTILINE | re.DOTALL)
_HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
# May wrap lines, not paragraphs. Whole backtick runs only: a run never re-splits, so a stranger's
# 64 KB comment of odd-length runs costs one scan per distinct length, not a backtracking storm.
_CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)*?(?<!`)\1(?!`)", re.DOTALL)
# GitHub pings @login unless a word character (an email) or '/' (a URL path, e.g. packages/@scope) precedes it.
_MENTION = re.compile(r"(?<![\w/])@(?=[A-Za-z0-9])")


def _hide_code(text: str) -> str:
    """`text` with code, fences and HTML comments blanked to NULs: same length and newlines, so offsets hold."""
    for pattern in (_FENCE, _HTML_COMMENT, _CODE_SPAN):
        text = pattern.sub(lambda m: re.sub(r"[^\n]", "\0", m.group()), text)
    return text


def extract_question(body: str, handle: str = DEFAULT_HANDLE) -> Optional[str]:
    """Text after the mention, or None when the comment does not tag the bot.

    The handle counts only where it starts a line: never inside a '>' quote, a code
    block or span, an HTML comment, an email address or mid-sentence. So a quote-reply,
    or a report that shows the syntax, does not re-issue an old task. The question is
    read from the original text, so code the author wrote in it stays.
    """
    body = body or ""
    match = re.search(r"^ {0,3}" + re.escape(handle) + r"(?![\w.-])", _hide_code(body),
                      re.IGNORECASE | re.MULTILINE)
    if not match:
        return None
    question = body[match.end():].strip().strip(":,").strip()
    return question or None


def quiet_mentions(body: str) -> str:
    """Break every @mention GitHub would render with a zero-width space.

    A posted reply then pings nobody named in the evidence, and never reads back as a task,
    even when its id never reached `seen` (GitHub saved it, the response was lost). Code is
    left as written (GitHub never pings there, and a copied command must stay clean); the
    same `_hide_code` decides what extract_question reads, so nothing left unbroken here
    can ever count as a mention there.
    """
    hidden, out, last = _hide_code(body), [], 0
    for match in _MENTION.finditer(hidden):
        out += [body[last:match.end()], "​"]
        last = match.end()
    return "".join(out) + body[last:]


_DO_PREFIX = re.compile(r"^do\s*:\s*", re.IGNORECASE)


def classify(text: str) -> tuple:
    """`do: <task>` is work for a teammate (ADR-0030); anything else is a question."""
    match = _DO_PREFIX.match(text)
    if match and text[match.end():].strip():
        return "do", text[match.end():].strip()
    return "ask", text


def find_mentions(comments: Iterable[Dict[str, Any]], handle: str, seen: Iterable[int], *,
                  allowed_authors: Optional[Iterable[str]] = None) -> List[Dict]:
    """New comments that tag the bot, oldest first. Bots never trigger.

    Each mention carries the author's login and GitHub `author_association` (OWNER,
    MEMBER, COLLABORATOR, CONTRIBUTOR, NONE, ...): who may ask and who may start work
    is the caller's policy. `allowed_authors`, when given, keeps only those logins.
    `edited` is True once the text changed after posting, or when the dates to prove otherwise are
    missing: anyone with write access can edit anyone's comment, and GitHub still reports the
    original author, not the editor. A comment repeated in `comments` is returned once.
    """
    seen_ids = set(seen)
    allowed = None if allowed_authors is None else {a.lower() for a in allowed_authors}
    found = []
    for comment in comments:
        user = comment.get("user") or {}
        login = user.get("login", "")
        question = extract_question(comment.get("body") or "", handle)
        if comment.get("id") in seen_ids or question is None or user.get("type") == "Bot":
            continue
        if allowed is not None and login.lower() not in allowed:
            continue
        kind, text = classify(question)
        seen_ids.add(comment.get("id"))
        found.append({
            "id": comment.get("id"),
            "kind": kind,
            "question": text,
            "author": login,
            "association": (comment.get("author_association") or "NONE").upper(),
            "edited": not comment.get("created_at") or comment.get("updated_at") != comment.get("created_at"),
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
    """POST a reply on a GitHub issue/PR, its @mentions quieted. Caller decides whether to call this at all."""
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues/{number}/comments",
        data=json.dumps({"body": quiet_mentions(body)}).encode(),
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
