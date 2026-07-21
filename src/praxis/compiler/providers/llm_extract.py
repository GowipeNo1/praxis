"""Gemini backup extractor — escalation for ambiguous turns only.

The deterministic scorer in conversation.py handles the confident majority for
free. This is the *backup*: when enabled (PRAXIS_LLM_BACKUP=1 + GEMINI_API_KEY),
turns the scorer left empty but that still look like a convention are sent to
Gemini, which must return **verbatim** decision spans it SELECTED from the text —
never invented prose. Every returned span is re-checked against the source by the
caller (ADR-0001, fail closed), so a hallucinating model degrades to zero claims,
never to a false citation.

stdlib urllib only — mirrors connectors/github_threads._get. No new dep.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import List, Optional

_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_DEFAULT_MODEL = "gemini-flash-latest"

_INSTRUCTION = (
    "You extract engineering-team conventions from a single discussion turn.\n"
    "Return ONLY statements that assert how the team does its work — a rule, "
    "policy, decision, or convention about the engineering process (releasing, "
    "merging, testing, reviewing, versioning, etc.).\n"
    "Each returned string MUST be an EXACT, VERBATIM substring of the turn — copy "
    "it character-for-character, do not paraphrase, summarize, or fix typos.\n"
    "Exclude questions, opinions ('I think...'), jokes, and casual chatter.\n"
    'Respond as JSON: {"spans": ["...", "..."]}. Empty list if none.\n\n'
    "TURN:\n"
)


def gemini_select_spans(
    text: str,
    *,
    api_key: Optional[str] = None,
    model: str = _DEFAULT_MODEL,
    timeout: int = 30,
) -> List[str]:
    """Ask Gemini to SELECT verbatim convention spans. Returns [] on any failure
    or if no key — the caller still re-checks each span is a substring of `text`."""
    api_key = api_key or os.environ.get("GEMINI_API_KEY")
    if not api_key or not text.strip():
        return []

    payload = {
        "contents": [{"parts": [{"text": _INSTRUCTION + text}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.0,
            "maxOutputTokens": 1024,
        },
    }
    req = urllib.request.Request(
        _ENDPOINT.format(model=model),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
        return []

    try:
        raw = body["candidates"][0]["content"]["parts"][0]["text"]
        spans = json.loads(raw).get("spans", [])
    except (KeyError, IndexError, json.JSONDecodeError, TypeError):
        return []

    # Fail closed: keep only genuine verbatim substrings.
    return [s for s in spans if isinstance(s, str) and s and s in text]


if __name__ == "__main__":  # pragma: no cover — live check, needs GEMINI_API_KEY
    sample = (
        "Thanks for the PR. Just a note on process: we always cut the release "
        "from main after CI is green, and we never merge with a red build. "
        "By the way, nice work on the parser!"
    )
    out = gemini_select_spans(sample)
    print(f"selected {len(out)} span(s):")
    for s in out:
        assert s in sample, "faithfulness violation"
        print(" -", s)
