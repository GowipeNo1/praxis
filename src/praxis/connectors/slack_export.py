"""Slack export-ZIP connector — ingest a workspace export into the pipeline (S7).

Mirrors `github_threads.ingest` (the pure/offline half): a user-provided Slack
export ZIP -> Documents + Chunks, one chunk per authored message,
language="conversation" so the ConversationCompiler claims rule-spans with
faithfulness + permalinks for free. The network fetch half (a Slack API app +
consent/DPA flow) is deferred — the export ZIP is the v0 input.

PRIVACY (S7 gate): every message is run through `redact()` BEFORE a chunk is
constructed, and the chunk checksum is over the REDACTED text — raw PII is never
persisted. Stdlib only (zipfile + json); no third-party Slack SDK for the export
path, and no better parser exists for the documented export layout.

Slack export layout:
  channels.json                 [{id, name}, ...]
  users.json                    [{id, name, profile:{real_name, display_name}}, ...]
  <channel-name>/<YYYY-MM-DD>.json   [{type:"message", user, text, ts}, ...]

Permalinks: export ZIPs contain none; an archive URL is constructed only when a
`team_domain` is supplied (else the chunk carries no url — honest, not faked).
"""
from __future__ import annotations

import hashlib
import json
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from praxis.contracts.chunk_contract import ChunkContract
from praxis.contracts.document_contract import DocumentContract
from praxis.connectors.redact import redact

LANGUAGE = "conversation"
_NS = uuid.NAMESPACE_URL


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
        for m in msgs if m.get("type", "message") == "message" and (m.get("text") or "").strip()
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
        if m.get("type", "message") != "message":
            continue
        raw = m.get("text") or ""
        if not raw.strip():
            continue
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
