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
import time
import urllib.error
import urllib.request
from typing import List, Optional

_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# flash-lite-latest is non-"thinking": it doesn't spend the output-token budget on
# internal reasoning (unlike gemini-flash-latest, which returns no `parts` unless
# given ~2k tokens of headroom), so responses are predictable and free-tier quota
# is generous — both matter for a 36-call eval run. Free-tier only: 2.x-flash
# pins 429 (no quota) and gemini-2.5-flash* is 404 for new keys.
_DEFAULT_MODEL = "gemini-flash-lite-latest"

_UNSET = object()  # distinguishes "api_key not passed" (-> read env) from explicit api_key=None (-> no key)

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
    api_key: Optional[str] = _UNSET,
    model: str = _DEFAULT_MODEL,
    timeout: int = 30,
) -> List[str]:
    """Ask Gemini to SELECT verbatim convention spans. Returns [] on any failure
    or if no key — the caller still re-checks each span is a substring of `text`."""
    if api_key is _UNSET:
        api_key = os.environ.get("GEMINI_API_KEY")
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


# ── S1: precision judge ──────────────────────────────────────────────────────
# The deterministic scorer has good recall but ~0.13 precision on real ruff
# threads (evals/conversation_precision_holdout.json). Rather than escalate on
# empty turns (a recall probe found ~nothing there), Gemini JUDGES the candidates
# the scorer already lifted: keep the real conventions, drop discussion noise.
# It returns only indices — it never authors or edits text — so faithfulness is
# preserved by construction (kept spans are a subset of already-verbatim spans).

_JUDGE_INSTRUCTION = (
    "You are a strict reviewer selecting which candidate statements from an "
    "engineering discussion are REAL TEAM CONVENTIONS worth certifying — a "
    "STANDING, REUSABLE rule, policy, requirement, or established practice about "
    "how the team does its work (releasing, merging, reviewing, testing, "
    "versioning, code structure, tooling, or how a component must behave).\n"
    "KEEP a candidate if it asserts such a standing rule — WHETHER phrased as an "
    "imperative ('always X', 'never Y'), a requirement ('we need to / it is "
    "necessary to X'), or a description of ESTABLISHED behavior ('X now always "
    "overrides Y', \"that's what we generally do\", 'you'll have to X every time').\n"
    "DROP: opinions and speculation; questions; one-off status ('ready for "
    "review', 'I'll merge tomorrow'); feature requests and wishes ('we want to "
    "add...', 'it would be nice if...'); descriptions of a single PR's change or a "
    "debugging observation; CI/error output; and quoted code.\n"
    "Judge each candidate exactly as given; do not rewrite.\n"
    'Respond as JSON: {"keep": [<indices to keep>]}. Empty list if none qualify.\n\n'
)

_MIN_INTERVAL = float(os.environ.get("PRAXIS_LLM_MIN_INTERVAL", "0") or 0)
_BACKOFF = 3.0        # seconds, ×attempt, on transient errors
_RETRIES = 3          # extra attempts on 429/5xx/network before giving up
_last_call = [0.0]    # module-level throttle state


def _post(payload: dict, api_key: str, model: str, timeout: int) -> Optional[dict]:
    """One generateContent POST, retrying transient errors (429/5xx/network).
    None on permanent failure (4xx other than 429) or after retries exhausted."""
    req = urllib.request.Request(
        _ENDPOINT.format(model=model),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-goog-api-key": api_key},
        method="POST",
    )
    for attempt in range(_RETRIES + 1):
        if _MIN_INTERVAL:  # rate-limit (Gemini free tier ~15 RPM)
            wait = _MIN_INTERVAL - (time.monotonic() - _last_call[0])
            if wait > 0:
                time.sleep(wait)
            _last_call[0] = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < _RETRIES:
                time.sleep(_BACKOFF * (attempt + 1))
                continue
            return None  # permanent (400/403/404) or retries exhausted
        except (urllib.error.URLError, json.JSONDecodeError, TimeoutError, OSError):
            if attempt < _RETRIES:
                time.sleep(_BACKOFF * (attempt + 1))
                continue
            return None
    return None


def judge_spans(
    spans: List[str],
    turn: str,
    *,
    api_key: Optional[str] = _UNSET,
    model: str = _DEFAULT_MODEL,
    timeout: int = 30,
    strict: bool = False,
) -> List[str]:
    """Keep only the candidate spans that state a real convention/decision.

    Returns a subset of `spans`, always verbatim in `turn`. When the judge is
    unavailable (no key) or a call fails, it is a NO-OP (returns spans unchanged)
    so a blip never silently drops real claims — unless `strict`, which raises so
    an eval never miscounts an API error as a keep.
    """
    if api_key is _UNSET:
        api_key = os.environ.get("GEMINI_API_KEY")
    if not spans:
        return []
    if not api_key:
        if strict:
            raise RuntimeError("judge_spans(strict): no GEMINI_API_KEY")
        return list(spans)

    numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(spans))
    payload = {
        "contents": [{"parts": [{"text": _JUDGE_INSTRUCTION
                                 + "TURN:\n" + turn + "\n\nCANDIDATES:\n" + numbered}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.0,
            "maxOutputTokens": 512,
        },
    }
    body = _post(payload, api_key, model, timeout)
    if body is None:
        if strict:
            raise RuntimeError("judge_spans(strict): API call failed")
        return list(spans)
    try:
        raw = body["candidates"][0]["content"]["parts"][0]["text"]
        keep = json.loads(raw).get("keep", [])
    except (KeyError, IndexError, json.JSONDecodeError, TypeError):
        if strict:
            raise RuntimeError("judge_spans(strict): unparseable response")
        return list(spans)

    idx = {i for i in keep if isinstance(i, int) and 0 <= i < len(spans)}
    # Fail closed: kept spans must still be verbatim substrings of the turn.
    return [s for i, s in enumerate(spans) if i in idx and s in turn]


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
