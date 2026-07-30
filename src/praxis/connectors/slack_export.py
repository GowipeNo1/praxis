"""Slack connector — a workspace into the pipeline, exported or live (S7, S-K4).

Two responsibilities, the split every connector here uses:

  fetch_workspace(...)  network, one-time: the Slack Web API -> an export-layout ZIP.
  ingest(...)           pure, offline, deterministic: that ZIP -> Documents + Chunks.

S-K4's gate is byte-for-byte parity between a live workspace and a manual export
on the same channel, so **there is one ingest path, not two**: the live fetch
writes the documented export layout and `ingest` — unchanged since S7 — compiles
it. Parity is therefore structural rather than maintained by hand, and a second
copy of the redaction rule never comes into existence.

Chunks are one per authored message, language="conversation", so the
ConversationCompiler claims rule-spans with faithfulness + permalinks for free.

PRIVACY (S7 gate): every message is run through `redact()` BEFORE a chunk is
constructed, and the chunk checksum is over the REDACTED text — raw PII is never
persisted. Note the boundary honestly: the *fetch cache* is raw API JSON, exactly
as `praxis fetch` and `praxis confluence fetch` cache theirs; redaction is the
gate on what enters the brain, on the user's own machine either way.

Stdlib only (zipfile + json + urllib); no `slack_sdk` — the four read methods
below are three URL builds and a cursor loop (reuse ladder rung 3).

Slack export layout:
  channels.json                 [{id, name}, ...]
  users.json                    [{id, name, profile:{real_name, display_name}}, ...]
  <channel-name>/<YYYY-MM-DD>.json   [{type:"message", user, text, ts}, ...]

Permalinks: export ZIPs contain none; an archive URL is constructed only when a
`team_domain` is supplied (else the chunk carries no url — honest, not faked). A
live fetch records the domain `auth.test` itself reports (`read_team_domain`), so
it is never a user-typed guess at someone else's workspace.

Stays inside ADR-0006: fetch, cache, and compile all happen on the user's
machine, and this module imports nothing from `praxis.cloud`.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract
from praxis.connectors.redact import redact

LANGUAGE = "conversation"
SLACK_API = "https://slack.com/api"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
PAGE_LIMIT = 200
_NS = uuid.NAMESPACE_URL
# Written by a live fetch, ignored by `load_export` (a real export carries extra
# top-level files too). Holds only what the workspace told us about itself.
_FETCH_META = "praxis_fetch.json"


class SlackError(Exception):
    """A refused token, a workspace that answered `ok: false`, a hostile payload."""


def _doc_id(workspace: str, channel: str) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/slack/{channel}"))


def _chunk_id(workspace: str, channel: str, index: int) -> str:
    return str(uuid.uuid5(_NS, f"{workspace}/slack/{channel}/{index}"))


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _permalink(team_domain: Optional[str], channel_id: str, ts: str) -> str:
    """Slack archive URL, constructed only when the team domain is known."""
    if not team_domain or not channel_id or not ts:
        return ""
    return f"https://{team_domain}.slack.com/archives/{channel_id}/p{ts.replace('.', '')}"


def load_export(zip_path: Path) -> Dict[str, Any]:
    """Read channels.json, users.json, and every per-day message file from the ZIP.
    Returns {channels, users, messages: {channel_name: [msg, ...]}}. Deterministic."""
    zip_path = Path(zip_path)
    channels: List[Dict] = []
    users: List[Dict] = []
    messages: Dict[str, List[Dict]] = {}
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        if "channels.json" in names:
            channels = json.loads(zf.read("channels.json"))
        if "users.json" in names:
            users = json.loads(zf.read("users.json"))
        channel_names = {c.get("name", "") for c in channels}
        for name in sorted(names):
            parts = name.split("/")
            if len(parts) == 2 and parts[1].endswith(".json") and parts[0] in channel_names:
                day = json.loads(zf.read(name))
                if isinstance(day, list):
                    messages.setdefault(parts[0], []).extend(day)
    return {"channels": channels, "users": users, "messages": messages}


# Slack's own system notices. They arrive as `type: "message"` with a subtype —
# the `type != "message"` check below only catches the *old* export format, which
# is why "N has joined the channel" was reaching the corpus. Deliberately a
# denylist, not an allowlist: subtypes that carry real authored text
# (`bot_message`, `thread_broadcast`, `me_message`, `file_share`) must keep
# compiling, and a new subtype Slack invents should default to being kept and
# noticed rather than silently dropped.
# ponytail: the common noise only; extend when a real workspace shows another.
_SYSTEM_SUBTYPES = {
    "channel_join", "channel_leave", "channel_topic", "channel_purpose",
    "channel_name", "channel_archive", "channel_unarchive",
    "group_join", "group_leave", "group_topic", "group_purpose",
    "group_name", "group_archive", "group_unarchive",
    "pinned_item", "unpinned_item", "bot_add", "bot_remove", "tombstone",
}


def _is_authored(message: Dict[str, Any]) -> bool:
    """Did a human write this, or did Slack?

    One predicate, used by both the document and the chunk builder — they had a
    copy each, and a corpus whose document text and chunk set disagree about what
    counts as a message is a faithfulness problem waiting to happen.
    """
    if message.get("type", "message") != "message":
        return False
    if message.get("subtype") in _SYSTEM_SUBTYPES:
        return False
    return bool((message.get("text") or "").strip())


def _user_display(users_by_id: Dict[str, Dict], user_id: str) -> str:
    u = users_by_id.get(user_id, {})
    profile = u.get("profile", {}) or {}
    return profile.get("display_name") or profile.get("real_name") or u.get("name") or user_id or ""


def channel_to_document(channel: Dict, export: Dict, workspace: str) -> DocumentContract:
    name = channel.get("name", "")
    msgs = export["messages"].get(name, [])
    users_by_id = {u["id"]: u for u in export["users"] if "id" in u}
    full_text, _ = redact("\n\n".join(
        f"{_user_display(users_by_id, m.get('user', ''))}: {m.get('text', '')}"
        for m in msgs if _is_authored(m)
    ))
    return DocumentContract(
        id=_doc_id(workspace, name), workspace=workspace, repository=f"slack/{name}",
        path=f"slack/{name}", language=LANGUAGE, mime_type="text/markdown",
        parser="slack_export", encoding="utf-8", checksum=_checksum(full_text),
        size=len(full_text.encode("utf-8")), modified_at="",
        text=full_text, metadata={"kind": "slack_channel", "channel": name},
    )


def channel_to_chunks(channel: Dict, export: Dict, workspace: str,
                      team_domain: Optional[str] = None) -> List[ChunkContract]:
    """One chunk per authored message, redacted before construction."""
    name = channel.get("name", "")
    channel_id = channel.get("id", "")
    doc_id = _doc_id(workspace, name)
    users_by_id = {u["id"]: u for u in export["users"] if "id" in u}

    chunks: List[ChunkContract] = []
    index = 0
    for m in export["messages"].get(name, []):
        if not _is_authored(m):
            continue
        raw = m.get("text") or ""
        text, _ = redact(raw)  # redact BEFORE persisting; checksum is over redacted text
        author = _user_display(users_by_id, m.get("user", ""))
        chunks.append(ChunkContract(
            id=_chunk_id(workspace, name, index), document_id=doc_id, workspace=workspace,
            repository=f"slack/{name}", path=f"slack/{name}", language=LANGUAGE, index=index,
            start_line=1, end_line=max(1, text.count("\n") + 1), checksum=_checksum(text),
            text=text,
            metadata={
                "kind": "slack_message", "author": author, "channel": name,
                "url": _permalink(team_domain, channel_id, m.get("ts", "")),
                "created_at": m.get("ts", ""), "thread_title": f"#{name}",
            },
        ))
        index += 1
    return chunks


def ingest(zip_path: Path, workspace: str, team_domain: Optional[str] = None
           ) -> Tuple[List[DocumentContract], List[ChunkContract]]:
    """Slack export ZIP -> (documents, chunks). Pure, offline, deterministic, redacted."""
    export = load_export(zip_path)
    documents: List[DocumentContract] = []
    chunks: List[ChunkContract] = []
    for channel in export["channels"]:
        documents.append(channel_to_document(channel, export, workspace))
        chunks.extend(channel_to_chunks(channel, export, workspace, team_domain))
    return documents, chunks


def read_fetch_meta(zip_path: Path) -> Dict[str, Any]:
    """What a live fetch recorded about itself — {} for a manual export ZIP."""
    with zipfile.ZipFile(Path(zip_path)) as zf:
        if _FETCH_META not in zf.namelist():
            return {}
        return json.loads(zf.read(_FETCH_META))


def read_team_domain(zip_path: Path) -> str:
    """The workspace domain a live fetch recorded, or "" for a manual export.

    Feed it to `ingest(team_domain=...)` to get archive permalinks without the
    user typing a domain — a typed one can name a workspace the token never had.
    """
    return read_fetch_meta(zip_path).get("team_domain", "")


# ── fetch (network) ─────────────────────────────────────────────────────────────


def _safe_channel_name(channel: Dict[str, Any]) -> str:
    """A channel name fit to be a directory inside the archive.

    The name arrives in an API response and becomes a ZIP entry prefix. `zipfile`
    writes whatever path it is given, so a name of `../../evil` from a hostile or
    MITM'd response would produce an archive that escapes its own extraction dir.
    Slack channel names are lowercase alphanumerics plus `-` and `_`; anything
    else is refused rather than sanitized, because a silently-renamed channel
    would break parity with the export it is supposed to match.
    """
    name = str(channel.get("name", ""))
    if not name or not all(c.isalnum() or c in "-_" for c in name):
        raise SlackError(f"refusing a channel name that is not a plain slug: {name!r}")
    return name


def _http_get(url: str, token: str) -> Any:
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "User-Agent": "praxis-connector",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            # Bounded read: `timeout` caps latency, not payload size, and a
            # compromised or mis-resolved endpoint could otherwise stream until
            # memory ran out.
            raw = resp.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise SlackError(f"response from {url} exceeds {MAX_RESPONSE_BYTES} bytes")
        return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise SlackError(f"Slack API {exc.code} for {url}") from None
    except urllib.error.URLError as exc:
        raise SlackError(f"could not reach {url}: {exc.reason}") from None


def _api_get(url: str, token: str, _get: Optional[Callable[[str, str], Any]] = None) -> Dict[str, Any]:
    """One Slack call, with the `ok` flag enforced.

    Slack answers **200** with `{"ok": false, "error": ...}` for a refused token,
    a missing scope, or a channel the app was never invited to. Read as success,
    that yields an empty workspace and a silently empty brain — the worst failure
    a compiler has, so it is an exception here rather than a falsy return.
    """
    # Resolved at call time, not bound as a default: a default would freeze the
    # transport at import and quietly ignore anything that replaces it.
    payload = (_get or _http_get)(url, token)
    if not isinstance(payload, dict) or not payload.get("ok"):
        error = (payload or {}).get("error", "unknown_error") if isinstance(payload, dict) else "non_json"
        raise SlackError(f"Slack refused {url.rsplit('/', 1)[-1]}: {error}")
    return payload


def _paged(url: str, token: str, key: str, *, max_items: int) -> List[Dict[str, Any]]:
    """Follow Slack's `response_metadata.cursor` paging until the list ends."""
    items: List[Dict[str, Any]] = []
    cursor = ""
    while len(items) < max_items:
        query = {"limit": min(PAGE_LIMIT, max_items - len(items))}
        if cursor:
            query["cursor"] = cursor
        payload = _api_get(f"{url}{'&' if '?' in url else '?'}{urllib.parse.urlencode(query)}", token)
        items.extend(payload.get(key) or [])
        cursor = ((payload.get("response_metadata") or {}).get("next_cursor") or "").strip()
        if not cursor:
            break
    return items[:max_items]


def _day(ts: str) -> str:
    """The export's per-day filename for a message timestamp.

    UTC, where a real Slack export uses the workspace's own timezone — so a live
    fetch's *filenames* can differ from an export's by a day at the boundary.
    Ingest is unaffected: `load_export` concatenates a channel's day files in
    sorted order, and any monotone grouping of ascending timestamps yields the
    same message order. Stated here so it is a known difference, not a surprise.
    """
    try:
        return _dt.datetime.fromtimestamp(float(ts), _dt.timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return "0000-00-00"


def fetch_workspace(
    out_zip: Path,
    *,
    token: Optional[str] = None,
    api_base: Optional[str] = None,
    channels: Optional[List[str]] = None,
    max_channels: int = 200,
    max_users: int = 10000,
    max_messages: int = 5000,
) -> Path:
    """Live workspace -> an export-layout ZIP at `out_zip`. Returns `out_zip`.

    Reads exactly what the export path reads (`conversations.list`, `users.list`,
    `conversations.history`) and writes it in the export layout, so `ingest` is
    the same code on both. `channels` restricts the fetch by name; the default is
    every channel the token can list.
    """
    # Resolved at call time, never bound as a default and never a CLI flag: this
    # is where the bot token is sent, so it is not something a pasted command
    # line can redirect. Tests substitute a local fake by patching SLACK_API.
    api_base = api_base or SLACK_API
    if token is None:
        token = os.environ.get("SLACK_TOKEN", "")
    if not token:
        raise SlackError(
            "no Slack token — set SLACK_TOKEN (see docs/connectors/slack-app.md)")

    identity = _api_get(f"{api_base}/auth.test", token)
    team_domain = urllib.parse.urlsplit(identity.get("url") or "").hostname or ""
    team_domain = team_domain.split(".")[0]

    listed = _paged(f"{api_base}/conversations.list?types=public_channel", token,
                    "channels", max_items=max_channels)
    wanted = set(channels or [])
    kept = [c for c in listed if not wanted or c.get("name") in wanted]
    names = [_safe_channel_name(c) for c in kept]  # refuse before writing anything

    users = _paged(f"{api_base}/users.list", token, "members", max_items=max_users)

    out_zip = Path(out_zip)
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    # Written to a temp path and moved into place only on success. A fetch that
    # dies mid-loop used to leave a ZIP holding channels.json and users.json and
    # no messages — which `build` then compiled into a perfectly valid, empty
    # brain and called success. Same atomic-write pattern as `oauth_core.
    # save_tokens` and `cloud/store.py`; a failed fetch now leaves nothing.
    tmp_zip = out_zip.with_suffix(out_zip.suffix + ".part")
    tmp_zip.unlink(missing_ok=True)
    skipped: List[str] = []
    with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("channels.json", json.dumps(kept, indent=2, sort_keys=True))
        zf.writestr("users.json", json.dumps(users, indent=2, sort_keys=True))
        for channel, name in zip(kept, names):
            try:
                history = _paged(
                    f"{api_base}/conversations.history?channel={urllib.parse.quote(channel['id'])}",
                    token, "messages", max_items=max_messages)
            except SlackError as exc:
                # A workspace has public channels the bot was never invited to,
                # and that is the normal state, not a failure of the fetch —
                # failing the whole run on the first one would mean inviting the
                # bot to every channel in the org. Skipped channels are RECORDED
                # and reported, never silently dropped (gate rule 3). Any other
                # Slack refusal — bad token, missing scope — still aborts.
                if "not_in_channel" in str(exc) or "channel_not_found" in str(exc):
                    skipped.append(name)
                    continue
                raise
            # `conversations.history` returns NEWEST first; an export is oldest
            # first, and chunk index (hence claim id) follows message order.
            history.sort(key=lambda m: float(m.get("ts") or 0))
            by_day: Dict[str, List[Dict[str, Any]]] = {}
            for message in history:
                by_day.setdefault(_day(message.get("ts", "")), []).append(message)
            for day, messages in sorted(by_day.items()):
                zf.writestr(f"{name}/{day}.json", json.dumps(messages, indent=2, sort_keys=True))
        # Written last, so it can record what the fetch actually got — including
        # the channels it could not read. A cache that does not say what is
        # missing from it is how a partial corpus passes for a whole one.
        zf.writestr(_FETCH_META, json.dumps(
            {"provider": "slack", "team_domain": team_domain,
             "team_id": identity.get("team_id", ""),
             "channel_count": len(kept) - len(skipped),
             "skipped_not_in_channel": sorted(skipped)},
            indent=2, sort_keys=True))
    if skipped and len(skipped) == len(kept):
        tmp_zip.unlink(missing_ok=True)
        raise SlackError(
            "the bot is not a member of any listed channel "
            f"({', '.join(skipped)}) — /invite it, then re-run")
    os.replace(tmp_zip, out_zip)
    return out_zip
